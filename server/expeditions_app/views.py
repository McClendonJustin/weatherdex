from zoneinfo import ZoneInfo
from datetime import timedelta, timezone as dt_timezone

from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from roster_app.models import Roster
from teams_app.models import Team
from .models import Expedition, WEATHER_BOOSTED_TYPES
from .recommender import best_favorite, best_generated
from .serializers import ExpeditionFeedSerializer, ExpeditionSerializer
from .weather import resolve_weather_condition, geocode_location, WeatherServiceError

# Create your views here.

# Returns an error message if the planned time (a timezone-aware datetime) is in the past or
# more than 7 days away, otherwise None. Used when creating and updating expeditions.
def _validate_expedition_window(planned_time):
    now = timezone.now()
    if planned_time < now:
        return "Expedition time cannot be in the past."
    if planned_time > now + timedelta(days=7):
        return "Expedition time cannot be more than 7 days in the future."
    return None


# The serializer reads the time the trainer typed (local to the expedition's location, no UTC
# offset) and, with no timezone to go on, stamps it as UTC. This re-stamps those same clock
# numbers with the location's real timezone and converts the result to UTC for storage.
# Example: 14:00 with "America/Chicago" becomes 20:00 UTC in winter.
def _stamp_local_time(value, timezone_name):
    return value.replace(tzinfo=ZoneInfo(timezone_name)).astimezone(dt_timezone.utc)


# Looks up a city and state with the geocoder. Returns (place, None) on success, or
# (None, error_response) when the view should stop: a 400 if no such place exists, or a 503 if
# the geocoder could not be reached. The 503 is why nothing is saved: without coordinates and
# a timezone there is no valid expedition to store. "not_saved_note" ends the 503 message, so
# it can say "Your expedition was not saved." or "No changes were saved."
def _geocode_or_error(city, state, not_saved_note):
    try:
        place = geocode_location(city, state)
    except WeatherServiceError as error:
        return None, Response(
            {"detail": f"{error.message} {not_saved_note}", "reason": error.reason},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if place is None:
        return None, Response(
            {"city": [f"We couldn't find {city}, {state}. Check the spelling and use the full state name."]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return place, None


# Fetches the weather condition for a place and time. Returns (condition, weather_status).
# On success weather_status says "ok". If the forecast can't be fetched, condition is None and
# weather_status says "unavailable" with the reason and a message the front end can show to the
# trainer. The caller decides what to save; this never raises.
def _fetch_weather(latitude, longitude, planned_time):
    try:
        condition = resolve_weather_condition(latitude, longitude, planned_time)
    except WeatherServiceError as error:
        return None, {"status": "unavailable", "reason": error.reason, "message": error.message}
    return condition, {"status": "ok", "reason": None, "message": None}


# The response for trying to change a past expedition: past expeditions can only be read or
# deleted (not edited, and not given new weather). It is a 409 Conflict, not a 403: the trainer
# owns the expedition and is allowed to act on it, but its state (already in the past) blocks this
# action. 403 is kept for "logged in but not allowed".
def _past_expedition_response():
    return Response(
        {"detail": "Past expeditions can only be viewed or deleted."},
        status=status.HTTP_409_CONFLICT,
    )


## URL = /
# User sees All Upcoming Expeditions
# User sees X # of Past Expeditions (maybe something like we show 5 expeditions total, so if Upcoming is < 5, past = 5 - upcoming)
# User can create a new Expedition here
# User can delete an Expedition here

class ExpeditionsListCreate(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        now = timezone.now()
        base_qs = Expedition.objects.filter(user=request.user).select_related("team", "user")
        upcoming_qs = base_qs.filter(time__gte=now).order_by("time")
        upcoming_count = upcoming_qs.count()
        past_limit = max(0, 5 - upcoming_count)
        past_qs = base_qs.filter(time__lt=now).order_by("-time")[:past_limit]

        return Response(
            {
                "upcoming": ExpeditionSerializer(upcoming_qs, many=True).data,
                "past": ExpeditionSerializer(past_qs, many=True).data,
            },
            status=status.HTTP_200_OK
        )

    # Creates an expedition. In order: validate the fields; check the team belongs to the user;
    # geocode the city and state (400 if unknown, 503 and nothing saved if the geocoder is down);
    # convert the typed local time to UTC and check the 7-day window; fetch the weather; save.
    # If only the weather fetch fails, the expedition is still saved with no weather, and the
    # response's weather_status explains why so the trainer can refresh it later.
    def post(self, request):
        serializer = ExpeditionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        team = data.get("team")
        if team is not None and team.user_id != request.user.id:
            return Response(
                {"team": ["You can only assign teams that belong to your account."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        place, error_response = _geocode_or_error(data["city"], data["state"], "Your expedition was not saved.")
        if error_response:
            return error_response

        planned_time = _stamp_local_time(data["time"], place["timezone_name"])
        check_window = _validate_expedition_window(planned_time)
        if check_window:
            return Response({"time": [check_window]}, status=status.HTTP_400_BAD_REQUEST)

        weather_condition, weather_status = _fetch_weather(
            place["latitude"], place["longitude"], planned_time
        )
        expedition = serializer.save(
            user=request.user,
            time=planned_time,
            city=place["city"],
            state=place["state"],
            latitude=place["latitude"],
            longitude=place["longitude"],
            timezone_name=place["timezone_name"],
            weather_condition=weather_condition,
        )

        payload = dict(ExpeditionSerializer(expedition).data)
        payload["weather_status"] = weather_status
        return Response(payload, status=status.HTTP_201_CREATED)


## URL = /<int:pk>/
# User can see the details for a Specific Expedition
# User can manage the expedition
# - Change the Team (do we allow direct team management here, or just choosing an existing team?)
#   - Change out the members on a team (If the user has a saved Team selected, we should ask if they want the changes to persist, or create a new team)
#     - Since this screen will allow use of saved teams, we should consider allowing Team Renaming, Favoriting, and Member Changing on this screen
#   - Swap slot for members on a team
#   - Roll a new random Team (appropriately based off of the weather code, prioritizing favorited teams that meet the criteria)
# - Change the Time
# - Change the Location
# - Never more than 7 Days, Never in the Past

class ExpeditionDetail(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return get_object_or_404(
            Expedition.objects.select_related("team", "user"),
            pk=pk,
            user=request.user,
        )

    def get(self, request, pk):
        expedition = self.get_object(request, pk)
        return Response(ExpeditionSerializer(expedition).data, status=status.HTTP_200_OK)

    # Updates an upcoming expedition (past ones are refused with a 409). Only the fields sent
    # are changed. If the city or state changes, the place is geocoded again (400 if unknown,
    # 503 and no changes saved if the geocoder is down). If the time or place changes, the
    # weather is re-fetched; if that fails, the change is still saved but the OLD weather is
    # cleared, so a stale forecast is never left attached to a new time or place.
    def patch(self, request, pk):
        expedition = self.get_object(request, pk)
        if expedition.time < timezone.now():
            return _past_expedition_response()

        serializer = ExpeditionSerializer(expedition, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        new_team = data.get("team")
        if new_team is not None and new_team.user_id != request.user.id:
            return Response(
                {"team": ["You can only assign teams that belong to your account."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        save_kwargs = {}
        latitude, longitude = expedition.latitude, expedition.longitude
        timezone_name = expedition.timezone_name

        # Did the city or state change (ignoring upper/lower case)?
        place_changed = (
            data.get("city", expedition.city).casefold() != expedition.city.casefold()
            or data.get("state", expedition.state).casefold() != expedition.state.casefold()
        )
        if place_changed:
            place, error_response = _geocode_or_error(
                data.get("city", expedition.city),
                data.get("state", expedition.state),
                "No changes were saved.",
            )
            if error_response:
                return error_response
            latitude, longitude = place["latitude"], place["longitude"]
            timezone_name = place["timezone_name"]
            save_kwargs.update(
                city=place["city"],
                state=place["state"],
                latitude=latitude,
                longitude=longitude,
                timezone_name=timezone_name,
            )
        else:
            # Keep the saved spelling even if the client sent the same place in other letter case.
            save_kwargs.update(city=expedition.city, state=expedition.state)

        # Work out the new time in UTC. A time sent by the client is local to the (possibly new)
        # place. If only the place changed, keep the same local clock time at the new place.
        new_time = expedition.time
        if "time" in data:
            new_time = _stamp_local_time(data["time"], timezone_name)
        elif place_changed:
            old_local_time = expedition.time.astimezone(ZoneInfo(expedition.timezone_name))
            new_time = _stamp_local_time(old_local_time, timezone_name)

        if new_time != expedition.time:
            check_window = _validate_expedition_window(new_time)
            if check_window:
                return Response({"time": [check_window]}, status=status.HTTP_400_BAD_REQUEST)
            save_kwargs["time"] = new_time

        weather_status = None
        if place_changed or new_time != expedition.time:
            weather_condition, weather_status = _fetch_weather(latitude, longitude, new_time)
            save_kwargs["weather_condition"] = weather_condition

        with transaction.atomic():
            updated_expedition = serializer.save(**save_kwargs)

        payload = dict(ExpeditionSerializer(updated_expedition).data)
        if weather_status is not None:
            payload["weather_status"] = weather_status
            payload["prompt_new_team_recommendation"] = updated_expedition.weather_condition is not None
            payload["boosted_types"] = WEATHER_BOOSTED_TYPES.get(
                updated_expedition.weather_condition, []
            )
        return Response(payload, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        expedition = self.get_object(request, pk)
        expedition.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


## URL = /<int:pk>/weather/
# User asks us to try fetching this expedition's weather again (for example after an earlier
# attempt failed and the expedition was saved without weather).

# Re-fetches the weather for an upcoming expedition using its saved coordinates and time.
# On success it saves the new condition and returns the expedition with weather_status "ok".
# On failure it changes nothing (an existing forecast for the same time and place is still
# valid) and returns 503 with weather_status explaining why. Past expeditions get a 409.
class ExpeditionWeatherRefresh(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        expedition = get_object_or_404(
            Expedition.objects.select_related("team", "user"),
            pk=pk,
            user=request.user,
        )
        if expedition.time < timezone.now():
            return _past_expedition_response()

        weather_condition, weather_status = _fetch_weather(
            expedition.latitude, expedition.longitude, expedition.time
        )
        if weather_condition is not None:
            expedition.weather_condition = weather_condition
            expedition.save(update_fields=["weather_condition"])

        payload = dict(ExpeditionSerializer(expedition).data)
        payload["weather_status"] = weather_status
        if weather_condition is None:
            return Response(payload, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        payload["prompt_new_team_recommendation"] = True
        payload["boosted_types"] = WEATHER_BOOSTED_TYPES.get(weather_condition, [])
        return Response(payload, status=status.HTTP_200_OK)


# One roster entry as the plain dict the recommender works with (see recommender.py).
def _roster_entry_dict(roster_entry):
    return {
        "roster_id": roster_entry.id,
        "pokedex_id": roster_entry.pokemon_id,
        "name": roster_entry.pokemon.name,
        "image": roster_entry.pokemon.image_detail_url,
        "move_fast_type": roster_entry.move_fast_type,
        "move_charged_type": roster_entry.move_charged_type,
    }


# GET /api/v1/expeditions/<id>/recommendations/
# A preview of two teams for this expedition's weather: the best favorite team (from the
# trainer's favorites) and the best generated team (from their whole roster). Nothing is saved.
# Choosing a favorite is a PATCH of the expedition's team; saving a generated team comes later.
# Needs the expedition's weather (409 if it has none: refresh it first) and an upcoming
# expedition (409 for a past one). The scoring lives in recommender.py.
class ExpeditionRecommendations(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        expedition = get_object_or_404(Expedition, pk=pk, user=request.user)
        if expedition.time < timezone.now():
            return _past_expedition_response()
        if expedition.weather_condition is None:
            return Response(
                {
                    "detail": "This expedition has no weather yet. Refresh the weather first "
                              "(POST /api/v1/expeditions/%d/weather/)." % expedition.id,
                    "weather_status": {"status": "unavailable", "reason": "no_weather",
                                       "message": "No weather has been loaded for this expedition."},
                },
                status=status.HTTP_409_CONFLICT,
            )

        boosted = WEATHER_BOOSTED_TYPES.get(expedition.weather_condition, [])
        roster = [
            _roster_entry_dict(r)
            for r in Roster.objects.filter(user=request.user).select_related("pokemon").order_by("id")
        ]
        favorite_teams = Team.objects.filter(user=request.user, is_favorite=True).prefetch_related(
            "members__roster__pokemon"
        )
        teams = [
            {
                "team_id": team.id,
                "team_name": team.team_name,
                "members": [{"slot": m.slot, **_roster_entry_dict(m.roster)} for m in team.members.all()],
            }
            for team in favorite_teams
        ]

        return Response({
            "expedition_id": expedition.id,
            "weather_condition": expedition.weather_condition,
            "boosted_types": boosted,
            "favorite": best_favorite(teams, boosted, len(roster)),
            "generated": best_generated(roster, boosted),
        })


# GET /api/v1/expeditions/feed/
# The public homepage feed: the 5 most recently completed expeditions (planned time already
# passed), newest first, shown with ExpeditionFeedSerializer (city and state only, never
# coordinates). Upcoming expeditions never appear, and a deleted expedition is gone from the
# feed at once because nothing here is cached. Users with no trainer name are skipped. No login
# is needed, and any token sent is ignored.
class ExpeditionFeed(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        completed = (
            Expedition.objects.filter(time__lt=timezone.now(), user__trainer_name__isnull=False)
            .select_related("user", "team")
            .prefetch_related("team__members__roster__pokemon")
            .order_by("-time")[:5]
        )
        return Response(ExpeditionFeedSerializer(completed, many=True).data)
