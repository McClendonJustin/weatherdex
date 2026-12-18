import logging

import requests
from django.core.cache import cache

# Helper for the one outside service the Pokémon pages call live: PokéAPI (https://pokeapi.co).
# It looks up a Pokémon's height and weight, and its evolution family, and remembers the answers in
# the cache (Redis). Like expeditions_app/weather.py, these functions know nothing about our own
# HTTP requests: they return plain values, or raise PokeApiError, and the views in views.py
# (PokemonStats and PokemonEvolutions) decide what to tell the user. Everything else about a Pokémon (name, types, genus, description) was
# copied into our own database once by the import_pokemon command, because the search, the
# roster and the recommender need it without a network call. Height and weight are the extras
# we fetch live instead of storing; so is the evolution family, which PokéAPI spreads over two
# requests (the species names its chain, the chain holds the whole family tree).

logger = logging.getLogger(__name__)

POKEAPI_POKEMON_URL = "https://pokeapi.co/api/v2/pokemon/{pokedex_id}/"
POKEAPI_SPECIES_URL = "https://pokeapi.co/api/v2/pokemon-species/{pokedex_id}/"
POKEAPI_CHAIN_URL = "https://pokeapi.co/api/v2/evolution-chain/{chain_id}/"

# How long to wait for PokéAPI before giving up.
REQUEST_TIMEOUT_SECONDS = 5

# PokéAPI asks everyone to cache what they fetch. A Pokémon's height and weight never change, so
# an answer is kept for a week; after that the next visitor refreshes it.
CACHE_SECONDS = 7 * 24 * 60 * 60

# Who evolves into whom almost never changes (a new game can add a few), so evolution answers
# are kept for 30 days.
EVOLUTION_CACHE_SECONDS = 30 * 24 * 60 * 60

# The reasons a lookup can fail, each with a plain-language message that is safe to show to a
# visitor. Technical details (status codes and so on) are only written to the log.
POKEAPI_ERROR_MESSAGES = {
    "timeout": "We couldn't reach PokéAPI in time. Please try again in a moment.",
    "network": "We couldn't connect to PokéAPI. Please try again in a moment.",
    "rate_limited": "PokéAPI is busy right now. Please try again in a few minutes.",
    "not_found": "PokéAPI doesn't have an entry for this Pokémon.",
    "service_error": "PokéAPI is having problems. Please try again later.",
    "our_error": "Something went wrong on our side while looking this up. Please try again later.",
}


# Raised when PokéAPI can't give us usable data. It carries a short reason code (a key of
# POKEAPI_ERROR_MESSAGES) and the matching message, so the view can pass both on to the front end.
class PokeApiError(Exception):
    def __init__(self, reason):
        self.reason = reason
        self.message = POKEAPI_ERROR_MESSAGES[reason]
        super().__init__(f"{reason}: {self.message}")


# Reads one value from the cache, returning None if it isn't there. The cache is an
# optimization, not something the app depends on: if Redis is down this logs a warning and
# returns None, so the caller treats it as a cache miss and asks PokéAPI. (Unlike weather.py
# there is no "stop trying Redis for 30 seconds" timer: this lookup is rare and optional, so
# the extra code isn't worth it.)
def _cache_get(key):
    try:
        return cache.get(key)
    except Exception as error:
        logger.warning("Cache read failed for %s (%s).", key, error)
        return None


# Saves one value in the cache. Like _cache_get, a cache problem is only logged; it never
# stops the request.
def _cache_set(key, value, seconds):
    try:
        cache.set(key, value, seconds)
    except Exception as error:
        logger.warning("Cache write failed for %s (%s).", key, error)


# Makes one GET request to a PokéAPI address and returns the decoded JSON. Any problem is
# logged and raised as PokeApiError with a reason. A failed lookup is not retried: the page
# shows "unavailable" (or leaves the section out) and the visitor can reload.
def _fetch_json(url):
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.Timeout:
        reason = "timeout"
    except requests.ConnectionError:
        reason = "network"
    except requests.RequestException:
        reason = "our_error"
    else:
        status = response.status_code
        if 200 <= status < 300:
            try:
                return response.json()
            except ValueError:
                reason = "service_error"
        elif status == 404:
            reason = "not_found"
        elif status == 429:
            reason = "rate_limited"
        elif status >= 500:
            reason = "service_error"
        else:
            reason = "our_error"

    logger.warning("PokéAPI request failed (%s), reason: %s", url, reason)
    raise PokeApiError(reason)


# True for a real number (not True/False, which Python also counts as numbers).
def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


# Returns {"height_m": 0.4, "weight_kg": 6.0} for a Pokédex number, from the cache if we have it
# and from PokéAPI if not. PokéAPI reports height in decimetres and weight in hectograms, so both
# are divided by 10 to give metres and kilograms. Only these two numbers are cached (the full
# PokéAPI answer is large). Failures are never cached, so the next visitor tries again.
def get_measurements(pokedex_id):
    key = f"pokeapi:pokemon:{pokedex_id}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    data = _fetch_json(POKEAPI_POKEMON_URL.format(pokedex_id=pokedex_id))
    height = data.get("height") if isinstance(data, dict) else None
    weight = data.get("weight") if isinstance(data, dict) else None
    if not _is_number(height) or not _is_number(weight):
        logger.warning("PokéAPI answer for #%s had no usable height and weight.", pokedex_id)
        raise PokeApiError("service_error")

    measurements = {"height_m": round(height / 10, 1), "weight_kg": round(weight / 10, 1)}
    _cache_set(key, measurements, CACHE_SECONDS)
    return measurements


# The number at the end of a PokéAPI address such as ".../evolution-chain/67/" (67). Anything
# else raises ValueError, which the caller turns into a "service_error".
def _id_from_url(url):
    return int(url.rstrip("/").rsplit("/", 1)[-1])


# Walks a PokéAPI evolution family depth-first and adds each species to `line` as
# {"pokedex_id": 133, "depth": 0}. Depth 0 is the first form, 1 is what it evolves into, and so on.
# Depth-first means one whole branch is listed before the next one starts, so Wurmple comes out as
# Wurmple, Silcoon, Beautifly, Cascoon, Dustox and each Pokémon sits right after the one it evolves
# from (the front end draws an arrow wherever the depth goes up by one).
def _flatten_chain(node, depth, line):
    line.append({"pokedex_id": _id_from_url(node["species"]["url"]), "depth": depth})
    for child in node["evolves_to"]:
        _flatten_chain(child, depth + 1, line)


# Returns a Pokémon's whole evolution family as a list like
# [{"pokedex_id": 1, "depth": 0}, {"pokedex_id": 2, "depth": 1}, {"pokedex_id": 3, "depth": 2}],
# or a list of one when it doesn't evolve. It takes two PokéAPI requests: the species says which
# chain it belongs to, and the chain holds the family tree. Both answers are cached: the chain
# number per Pokémon (filled in for the whole family at once), and the finished list per chain (so a
# whole family shares one entry).
# Failures are never cached, so the next visitor tries again.
def get_evolution_line(pokedex_id):
    chain_key = f"pokeapi:chain-of:{pokedex_id}"
    chain_id = _cache_get(chain_key)
    if chain_id is None:
        species = _fetch_json(POKEAPI_SPECIES_URL.format(pokedex_id=pokedex_id))
        try:
            chain_id = _id_from_url(species["evolution_chain"]["url"])
        except (KeyError, TypeError, ValueError, AttributeError):
            logger.warning("PokéAPI species answer for #%s had no usable evolution chain.", pokedex_id)
            raise PokeApiError("service_error")
        _cache_set(chain_key, chain_id, EVOLUTION_CACHE_SECONDS)

    line_key = f"pokeapi:evolutions:{chain_id}"
    line = _cache_get(line_key)
    if line is not None:
        return line

    data = _fetch_json(POKEAPI_CHAIN_URL.format(chain_id=chain_id))
    line = []
    try:
        _flatten_chain(data["chain"], 0, line)
    except (KeyError, TypeError, ValueError, AttributeError):
        logger.warning("PokéAPI evolution chain %s was in an unexpected shape.", chain_id)
        raise PokeApiError("service_error")
    _cache_set(line_key, line, EVOLUTION_CACHE_SECONDS)
    # Every member of a family belongs to the same chain, so remember that for all of them now. Without
    # this, the first visit to each relative (Ivysaur after Bulbasaur) would still need its own species
    # request to PokéAPI just to learn a chain number we already know.
    for member in line:
        _cache_set(f"pokeapi:chain-of:{member['pokedex_id']}", chain_id, EVOLUTION_CACHE_SECONDS)
    return line
