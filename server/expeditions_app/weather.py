import logging
import re
import time
from datetime import datetime, timezone as dt_timezone

import requests
from django.core.cache import cache

from .models import WeatherCondition

# Helper functions for the two Open-Meteo services the app uses: the geocoder (turns a city
# and state into coordinates and a timezone) and the forecast (turns coordinates and a time
# into a Pokémon GO weather condition). These functions know nothing about HTTP requests from
# our own users: they return plain values, or raise WeatherServiceError, and the views in
# views.py decide what to tell the user.

logger = logging.getLogger(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# How long to wait for Open-Meteo before giving up on one attempt, and how long to pause
# before the single retry.
REQUEST_TIMEOUT_SECONDS = 5
RETRY_PAUSE_SECONDS = 0.5

# Open-Meteo reports wind in km/h by default. At or above this speed the weather counts as
# Windy (about 17 mph, the closest match to how Pokémon GO decides it).
WINDY_THRESHOLD_KMH = 27.0

# How long answers are remembered in the cache (Redis). A city's coordinates and timezone never
# change, so they are kept for 30 days. A forecast is refreshed every 30 minutes.
GEOCODE_CACHE_SECONDS = 30 * 24 * 60 * 60
FORECAST_CACHE_SECONDS = 30 * 60

# The forecast gives one entry per hour. If the closest hourly entry is further than this from
# the planned time, we treat it as "no forecast data" rather than report a far-off hour.
MAX_FORECAST_GAP_SECONDS = 90 * 60

# The reasons a weather lookup can fail, each with a plain-language message that is safe to
# show to a trainer. The technical details (status codes and so on) are only written to the log.
WEATHER_ERROR_MESSAGES = {
    "timeout": (
        "We couldn't reach the weather service in time. "
        "Please try again in a moment."
    ),
    "network": (
        "We couldn't connect to the weather service. "
        "Please try again in a moment."
    ),
    "rate_limited": (
        "The weather service is busy right now. "
        "Please try again in a few minutes."
    ),
    "service_error": (
        "The weather service is having problems. "
        "Please try again later."
    ),
    "no_forecast_data": (
        "There's no forecast available yet for that time. "
        "Please try again closer to the date."
    ),
    "our_error": (
        "Something went wrong on our side while getting the weather. "
        "Please try again later."
    ),
}


# Raised when a weather lookup fails for any reason other than "that place doesn't exist".
# It carries a short reason code (a key of WEATHER_ERROR_MESSAGES) and the matching
# user-friendly message, so the views can pass both on to the front end.
class WeatherServiceError(Exception):
    def __init__(self, reason):
        self.reason = reason
        self.message = WEATHER_ERROR_MESSAGES[reason]
        super().__init__(f"{reason}: {self.message}")


# When Redis is down, every cache call has to wait for the connection to fail (the Redis client
# retries several times first, a few seconds in total). To avoid paying that on every call,
# the first failure switches the cache off for this many seconds ("a circuit breaker"), and
# requests go straight to Open-Meteo until the time is up. Each server process keeps its own
# timer.
CACHE_RETRY_AFTER_SECONDS = 30
_cache_unavailable_until = 0.0


# Reads one value from the cache, returning None if it isn't there. The cache is an
# optimization, not something the app depends on: if Redis is down or slow, this logs a warning,
# switches the cache off for CACHE_RETRY_AFTER_SECONDS, and returns None, so the caller treats
# it as a cache miss and asks Open-Meteo as usual.
def _cache_get(key):
    global _cache_unavailable_until
    if time.monotonic() < _cache_unavailable_until:
        return None
    try:
        return cache.get(key)
    except Exception as error:
        _cache_unavailable_until = time.monotonic() + CACHE_RETRY_AFTER_SECONDS
        logger.warning("Cache read failed for %s (%s); skipping the cache for %s seconds.",
                       key, error, CACHE_RETRY_AFTER_SECONDS)
        return None


# Saves one value in the cache for the given number of seconds. Like _cache_get, a cache
# problem is only logged (and switches the cache off briefly); it never stops the request.
def _cache_set(key, value, seconds):
    global _cache_unavailable_until
    if time.monotonic() < _cache_unavailable_until:
        return
    try:
        cache.set(key, value, seconds)
    except Exception as error:
        _cache_unavailable_until = time.monotonic() + CACHE_RETRY_AFTER_SECONDS
        logger.warning("Cache write failed for %s (%s); skipping the cache for %s seconds.",
                       key, error, CACHE_RETRY_AFTER_SECONDS)


# Makes one GET request to an Open-Meteo URL and returns the decoded JSON. Temporary problems
# (timeouts, connection errors, HTTP 429 and 5xx, unreadable JSON) are retried once after a
# short pause. Permanent problems (other 4xx codes, which mean our request was wrong) are not
# retried. If it still fails, it logs the details and raises WeatherServiceError with a reason.
# Both public functions below call this, so this is where caching can be added later.
def _fetch_json(url, params):
    reason = "our_error"
    for attempt in range(2):
        retryable = True
        try:
            response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        except requests.Timeout:
            reason = "timeout"
        except requests.ConnectionError:
            reason = "network"
        except requests.RequestException:
            reason = "our_error"
            retryable = False
        else:
            status = response.status_code
            if 200 <= status < 300:
                try:
                    return response.json()
                except ValueError:
                    reason = "service_error"
            elif status == 429:
                reason = "rate_limited"
            elif status >= 500:
                reason = "service_error"
            else:
                reason = "our_error"
                retryable = False

        logger.warning(
            "Open-Meteo request failed (%s), attempt %s of 2, reason: %s",
            url, attempt + 1, reason,
        )
        if not retryable:
            break
        if attempt == 0:
            time.sleep(RETRY_PAUSE_SECONDS)

    raise WeatherServiceError(reason)


# Looks up a US city and state with the Open-Meteo geocoder. Returns a dict with the city and
# state spelled the way the geocoder spells them, plus latitude, longitude and timezone_name,
# or None if no US place matches that city and state. If the geocoder itself can't be reached,
# it raises WeatherServiceError (so "no such place" and "service down" stay different things).
# The geocoder returns several places with the same name, so we ask for up to 10 and keep the
# first whose state (its "admin1" field) matches.
# Found places are remembered in the cache for 30 days, so a city we have seen before is
# answered instantly, even if the geocoder is down. "Not found" is never cached.
def geocode_location(city, state):
    city = (city or "").strip()
    state = (state or "").strip()
    if not city or not state:
        return None

    # The key ignores letter case and turns spaces into underscores,
    # e.g. "geocode:new_york|new_york" for New York, New York.
    cache_key = "geocode:" + re.sub(r"\s+", "_", f"{city}|{state}".casefold())
    cached_place = _cache_get(cache_key)
    if cached_place is not None:
        logger.info("Geocode cache hit: %s", cache_key)
        return cached_place
    logger.info("Geocode cache miss: %s", cache_key)

    data = _fetch_json(
        GEOCODING_URL,
        {"name": city, "count": 10, "language": "en", "format": "json", "countryCode": "US"},
    )
    for place in (data or {}).get("results") or []:
        admin1 = place.get("admin1") or ""
        if admin1.casefold() == state.casefold() and place.get("timezone"):
            found = {
                "city": place["name"],
                "state": admin1,
                "latitude": float(place["latitude"]),
                "longitude": float(place["longitude"]),
                "timezone_name": place["timezone"],
            }
            _cache_set(cache_key, found, GEOCODE_CACHE_SECONDS)
            return found
    return None


# Converts one Open-Meteo weather code (a WMO code) and a wind speed in km/h into one of our
# Pokémon GO weather conditions, using the priority order from the user stories:
# Snow, Rainy, Fog, Windy, Cloudy, Partly Cloudy, Clear. Returns None for a code we don't know.
def _map_wmo_to_condition(wmo_code, wind_speed_kmh):
    if wmo_code is None:
        return None
    if wmo_code in (71, 73, 75, 77, 85, 86):
        return WeatherCondition.SNOW
    if wmo_code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
        return WeatherCondition.RAINY
    if wmo_code in (45, 48):
        return WeatherCondition.FOG
    if wind_speed_kmh is not None and wind_speed_kmh >= WINDY_THRESHOLD_KMH:
        return WeatherCondition.WINDY
    if wmo_code == 0:
        return WeatherCondition.CLEAR
    if wmo_code in (1, 2):
        return WeatherCondition.PARTLY_CLOUDY
    if wmo_code == 3:
        return WeatherCondition.CLOUDY
    return None


# Fetches the hourly forecast for a place and returns the weather condition at the hour
# closest to planned_time. planned_time should be timezone-aware (the views pass UTC); a naive
# value is treated as UTC. The forecast covers 8 days from today, enough for the 7-day rule.
# Raises WeatherServiceError if the forecast can't be fetched or has no usable data for that time.
# The whole hourly forecast for a place is cached for 30 minutes (keyed by the coordinates
# rounded to 2 decimals, about 1 km), so other times at the same place reuse it.
def resolve_weather_condition(latitude, longitude, planned_time):
    if latitude is None or longitude is None or planned_time is None:
        raise ValueError("latitude, longitude and planned_time are all required.")

    cache_key = f"forecast:{round(latitude, 2)}:{round(longitude, 2)}"
    forecast = _cache_get(cache_key)
    from_cache = forecast is not None
    if from_cache:
        logger.info("Forecast cache hit: %s", cache_key)
    else:
        logger.info("Forecast cache miss: %s", cache_key)
        forecast = _fetch_json(
            FORECAST_URL,
            {
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "weather_code,wind_speed_10m",
                "timezone": "UTC",
                "forecast_days": 8,
            },
        )
    hourly = (forecast or {}).get("hourly") or {}
    times = hourly.get("time") or []
    codes = hourly.get("weather_code") or []
    winds = hourly.get("wind_speed_10m") or []

    if not times or not codes:
        logger.warning("Open-Meteo forecast response had no hourly data.")
        raise WeatherServiceError("no_forecast_data")

    # Only a fresh forecast that has real data is worth remembering.
    if not from_cache:
        _cache_set(cache_key, forecast, FORECAST_CACHE_SECONDS)

    if planned_time.tzinfo is None:
        target_utc = planned_time.replace(tzinfo=dt_timezone.utc)
    else:
        target_utc = planned_time.astimezone(dt_timezone.utc)

    best_idx = None
    best_delta = None
    for idx, ts_str in enumerate(times):
        try:
            slot_dt = datetime.fromisoformat(ts_str).replace(tzinfo=dt_timezone.utc)
        except ValueError:
            continue
        delta = abs((slot_dt - target_utc).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best_idx = idx

    if best_idx is None or best_delta > MAX_FORECAST_GAP_SECONDS or best_idx >= len(codes):
        raise WeatherServiceError("no_forecast_data")

    wmo_code = codes[best_idx]
    if wmo_code is None:
        raise WeatherServiceError("no_forecast_data")

    wind_speed = winds[best_idx] if best_idx < len(winds) else None
    condition = _map_wmo_to_condition(wmo_code, wind_speed)
    if condition is None:
        logger.error("Unmapped Open-Meteo weather code: %s", wmo_code)
        raise WeatherServiceError("our_error")
    return condition
