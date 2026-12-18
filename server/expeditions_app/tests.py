from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock
from zoneinfo import ZoneInfo

import requests
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

import expeditions_app.weather as weather
from expeditions_app.models import Expedition, WEATHER_BOOSTED_TYPES, WeatherCondition
from expeditions_app.recommender import is_team_complete, required_team_size, score_entry
from task_api.testing import APITestCase
from users_app.models import User


# ---------------------------------------------------------------------------------------------
# Recommender rules that don't need a database
# ---------------------------------------------------------------------------------------------
class RecommenderRuleTests(SimpleTestCase):
    def test_required_team_size_is_six_or_everything_owned(self):
        self.assertEqual([required_team_size(n) for n in (0, 3, 6, 10)], [0, 3, 6, 6])

    def test_complete_team_rules(self):
        self.assertTrue(is_team_complete(6, 10))   # a full team
        self.assertTrue(is_team_complete(3, 3))    # owns only 3, uses all 3
        self.assertFalse(is_team_complete(3, 4))   # owns 4, team has 3
        self.assertFalse(is_team_complete(2, 6))
        self.assertFalse(is_team_complete(0, 0))   # nothing owned: never complete

    def test_score_is_one_point_per_boosted_move_type(self):
        boosted = WEATHER_BOOSTED_TYPES[WeatherCondition.RAINY]
        self.assertEqual(score_entry("water", "electric", boosted), 2)
        self.assertEqual(score_entry("water", "fire", boosted), 1)
        self.assertEqual(score_entry("fire", "fire", boosted), 0)
        self.assertEqual(score_entry(None, None, boosted), 0)   # moves not set


# ---------------------------------------------------------------------------------------------
# Weather: code mapping (no network needed)
# ---------------------------------------------------------------------------------------------
class WeatherMappingTests(SimpleTestCase):
    def check(self, code, wind, expected):
        self.assertEqual(weather._map_wmo_to_condition(code, wind), expected, (code, wind))

    def test_each_condition(self):
        self.check(0, 5, WeatherCondition.CLEAR)
        self.check(2, 5, WeatherCondition.PARTLY_CLOUDY)
        self.check(3, 5, WeatherCondition.CLOUDY)
        self.check(61, 5, WeatherCondition.RAINY)
        self.check(73, 5, WeatherCondition.SNOW)
        self.check(45, 5, WeatherCondition.FOG)

    def test_wind_threshold_is_27_kmh(self):
        self.check(0, 26.9, WeatherCondition.CLEAR)
        self.check(0, 27, WeatherCondition.WINDY)

    def test_priority_snow_rain_fog_beat_wind_and_wind_beats_clouds(self):
        self.check(61, 60, WeatherCondition.RAINY)
        self.check(73, 60, WeatherCondition.SNOW)
        self.check(45, 60, WeatherCondition.FOG)
        self.check(3, 60, WeatherCondition.WINDY)

    def test_unknown_or_missing_codes_map_to_nothing(self):
        self.check(7, 5, None)
        self.check(None, 5, None)

    def test_every_condition_has_boosted_types(self):
        for condition in WeatherCondition:
            self.assertTrue(WEATHER_BOOSTED_TYPES[condition], condition)


# ---------------------------------------------------------------------------------------------
# Weather: talking to Open-Meteo (requests.get is replaced, so no internet is used)
# ---------------------------------------------------------------------------------------------
class FakeResponse:
    def __init__(self, status=200, body=None, bad_json=False):
        self.status_code, self._body, self._bad_json = status, body, bad_json

    def json(self):
        if self._bad_json:
            raise ValueError("not json")
        return self._body


NASHVILLE_RESULTS = FakeResponse(body={"results": [
    {"name": "Nashville", "admin1": "North Carolina", "latitude": 35.9, "longitude": -77.9, "timezone": "America/New_York"},
    {"name": "Nashville", "admin1": "Tennessee", "latitude": 36.16, "longitude": -86.78, "timezone": "America/Chicago"},
]})


class WeatherNetworkTests(APITestCase):
    def setUp(self):
        super().setUp()
        pause = mock.patch.object(weather, "RETRY_PAUSE_SECONDS", 0)
        pause.start()
        self.addCleanup(pause.stop)

    def fake_get(self, *responses):
        patcher = mock.patch.object(weather.requests, "get", side_effect=list(responses))
        self.addCleanup(patcher.stop)
        return patcher.start()

    def reason_of(self, call):
        with self.assertRaises(weather.WeatherServiceError) as caught:
            call()
        return caught.exception.reason

    # --- geocoding ---
    def test_geocode_picks_the_place_in_the_right_state(self):
        self.fake_get(NASHVILLE_RESULTS)
        place = weather.geocode_location("Nashville", "Tennessee")
        self.assertEqual(place["state"], "Tennessee")
        self.assertEqual(place["timezone_name"], "America/Chicago")

    def test_geocode_unknown_place_returns_none_and_is_not_cached(self):
        get = self.fake_get(FakeResponse(body={"results": []}), FakeResponse(body={"results": []}))
        self.assertIsNone(weather.geocode_location("Atlantis", "Texas"))
        self.assertIsNone(weather.geocode_location("Atlantis", "Texas"))
        self.assertEqual(get.call_count, 2)

    def test_geocode_blank_input_makes_no_request(self):
        get = self.fake_get()
        self.assertIsNone(weather.geocode_location("", "Tennessee"))
        self.assertEqual(get.call_count, 0)

    def test_geocode_is_cached_ignoring_case_and_spacing(self):
        get = self.fake_get(NASHVILLE_RESULTS)
        weather.geocode_location("Nashville", "Tennessee")
        again = weather.geocode_location(" nashville ", "TENNESSEE")
        self.assertEqual(again["city"], "Nashville")
        self.assertEqual(get.call_count, 1)

    # --- retry rules ---
    def test_temporary_errors_are_retried_once(self):
        get = self.fake_get(requests.Timeout(), NASHVILLE_RESULTS)
        self.assertIsNotNone(weather.geocode_location("Nashville", "Tennessee"))
        self.assertEqual(get.call_count, 2)

    def test_errors_that_persist_raise_a_reason(self):
        cases = [
            ([requests.Timeout()] * 2, "timeout"),
            ([requests.ConnectionError()] * 2, "network"),
            ([FakeResponse(429)] * 2, "rate_limited"),
            ([FakeResponse(503)] * 2, "service_error"),
            ([FakeResponse(bad_json=True)] * 2, "service_error"),
        ]
        for responses, reason in cases:
            cache.clear()
            self.fake_get(*responses)
            self.assertEqual(self.reason_of(lambda: weather.geocode_location("Nashville", "Tennessee")), reason)

    def test_a_400_is_not_retried(self):
        get = self.fake_get(FakeResponse(400))
        self.assertEqual(self.reason_of(lambda: weather.geocode_location("Nashville", "Tennessee")), "our_error")
        self.assertEqual(get.call_count, 1)

    # --- forecast ---
    def forecast(self, code, wind=5, start=None):
        start = start or datetime.now(dt_timezone.utc).replace(minute=0, second=0, microsecond=0)
        times = [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(192)]
        return FakeResponse(body={"hourly": {"time": times, "weather_code": [code] * 192, "wind_speed_10m": [wind] * 192}})

    def planned(self, hours=50, minutes=10):
        return datetime.now(dt_timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours, minutes=minutes)

    def test_forecast_is_turned_into_a_condition(self):
        self.fake_get(self.forecast(61))
        self.assertEqual(weather.resolve_weather_condition(36.1, -86.7, self.planned()), WeatherCondition.RAINY)

    def test_the_forecast_is_cached_and_shared_by_nearby_times(self):
        get = self.fake_get(self.forecast(0))
        weather.resolve_weather_condition(36.1, -86.7, self.planned(50))
        weather.resolve_weather_condition(36.1, -86.7, self.planned(70))
        self.assertEqual(get.call_count, 1)

    def test_a_time_beyond_the_forecast_has_no_data(self):
        self.fake_get(self.forecast(0))
        far = datetime.now(dt_timezone.utc) + timedelta(days=9)
        self.assertEqual(self.reason_of(lambda: weather.resolve_weather_condition(36.1, -86.7, far)), "no_forecast_data")

    def test_empty_or_null_forecast_data_is_an_error_and_not_cached(self):
        self.fake_get(FakeResponse(body={"hourly": {}}))
        self.assertEqual(self.reason_of(lambda: weather.resolve_weather_condition(36.1, -86.7, self.planned())), "no_forecast_data")
        self.assertIsNone(cache.get("forecast:36.1:-86.7"))

    def test_an_unmapped_code_is_our_error(self):
        self.fake_get(self.forecast(7))
        self.assertEqual(self.reason_of(lambda: weather.resolve_weather_condition(36.1, -86.7, self.planned())), "our_error")

    def test_coordinates_of_zero_are_accepted(self):
        self.fake_get(self.forecast(0))
        self.assertEqual(weather.resolve_weather_condition(0.0, 0.0, self.planned()), WeatherCondition.CLEAR)

    # --- a broken cache must never break a request ---
    def test_a_failing_cache_falls_back_to_the_network_and_backs_off(self):
        get = self.fake_get(NASHVILLE_RESULTS, NASHVILLE_RESULTS)
        with mock.patch.object(weather.cache, "get", side_effect=ConnectionError("redis down")) as cache_get, \
             mock.patch.object(weather.cache, "set", side_effect=ConnectionError("redis down")):
            self.assertIsNotNone(weather.geocode_location("Nashville", "Tennessee"))
            self.assertIsNotNone(weather.geocode_location("Nashville", "Tennessee"))
        self.assertEqual(get.call_count, 2)       # no cache, so two real lookups
        self.assertEqual(cache_get.call_count, 1)  # the circuit breaker skipped the cache the 2nd time


# ---------------------------------------------------------------------------------------------
# Creating and changing expeditions (geocoding and weather are replaced with fixed answers)
# ---------------------------------------------------------------------------------------------
PLACE = {"city": "Nashville", "state": "Tennessee", "latitude": 36.16, "longitude": -86.78, "timezone_name": "America/Chicago"}


class ExpeditionTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "Trainer1")
        self.other, self.other_client = self.make_user("b@example.com", "Trainer2")
        geo = mock.patch("expeditions_app.views.geocode_location", return_value=PLACE)
        rain = mock.patch("expeditions_app.views.resolve_weather_condition", return_value="rainy")
        self.geo, self.rain = geo.start(), rain.start()
        self.addCleanup(geo.stop)
        self.addCleanup(rain.stop)

    def local_time(self, days=2, hour=12):
        # The trainer types a time local to the city, with no UTC offset.
        day = (timezone.now() + timedelta(days=days)).date()
        return datetime(day.year, day.month, day.day, hour, 0, 0)

    def create(self, **extra):
        body = {"city": "Nashville", "state": "Tennessee", "time": self.local_time().isoformat(), **extra}
        return self.client.post("/api/v1/expeditions/", body, format="json")

    def test_create_converts_local_time_to_utc_and_sets_weather(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["weather_condition"], "rainy")
        self.assertEqual(data["weather_status"]["status"], "ok")
        saved = Expedition.objects.get(pk=data["id"])
        typed = self.local_time()
        expected = typed.replace(tzinfo=ZoneInfo("America/Chicago")).astimezone(dt_timezone.utc)
        self.assertEqual(saved.time, expected)

    def test_unknown_place_is_400_and_nothing_is_saved(self):
        self.geo.return_value = None
        self.assertEqual(self.create().status_code, 400)
        self.assertEqual(Expedition.objects.count(), 0)

    def test_geocoder_down_is_503_and_nothing_is_saved(self):
        self.geo.side_effect = weather.WeatherServiceError("timeout")
        response = self.create()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["reason"], "timeout")
        self.assertEqual(Expedition.objects.count(), 0)

    def test_forecast_down_still_saves_without_weather(self):
        self.rain.side_effect = weather.WeatherServiceError("service_error")
        response = self.create()
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["weather_condition"])
        self.assertEqual(response.json()["weather_status"]["status"], "unavailable")

    def test_the_time_window_is_now_to_seven_days(self):
        self.assertEqual(self.client.post("/api/v1/expeditions/", {"city": "Nashville", "state": "Tennessee", "time": self.local_time(days=-2).isoformat()}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/expeditions/", {"city": "Nashville", "state": "Tennessee", "time": self.local_time(days=9).isoformat()}, format="json").status_code, 400)
        self.assertEqual(self.create().status_code, 201)

    def test_a_time_with_an_offset_or_garbage_gets_a_friendly_400(self):
        for value in ("2026-12-30T14:00:00-06:00", "2026-12-30T14:00:00Z", "garbage"):
            response = self.client.post("/api/v1/expeditions/", {"city": "Nashville", "state": "Tennessee", "time": value}, format="json")
            self.assertEqual(response.status_code, 400, value)
            self.assertIn("without a UTC offset", str(response.json()))

    def test_a_team_must_belong_to_the_trainer(self):
        theirs = self.make_team(self.other, [self.add_roster(self.other, 25)])
        self.assertEqual(self.create(team=theirs.id, team_source="custom").status_code, 400)

    def test_a_foreign_team_id_looks_exactly_like_one_that_does_not_exist(self):
        theirs = self.make_team(self.other, [self.add_roster(self.other, 25)])
        existing = self.make_expedition(self.user)
        for pk in (theirs.id, 999999):
            expected = {"team": [f'Invalid pk "{pk}" - object does not exist.']}
            created = self.create(team=pk, team_source="custom")
            self.assertEqual(created.status_code, 400)
            self.assertEqual(created.json(), expected)
            patched = self.client.patch(f"/api/v1/expeditions/{existing.id}/", {"team": pk, "team_source": "custom"}, format="json")
            self.assertEqual(patched.status_code, 400)
            self.assertEqual(patched.json(), expected)
        existing.refresh_from_db()
        self.assertIsNone(existing.team)
        self.assertEqual(Expedition.objects.count(), 1)

    def test_an_incomplete_team_is_refused_and_a_complete_one_accepted(self):
        entries = [self.add_roster(self.user, pid) for pid in (1, 4, 7, 25)]
        short = self.make_team(self.user, entries[:3], name="Short")
        full = self.make_team(self.user, entries, name="Full")
        refused = self.create(team=short.id, team_source="custom")
        self.assertEqual(refused.status_code, 400)
        self.assertIn("A team needs 4", str(refused.json()))
        accepted = self.create(team=full.id, team_source="custom")
        self.assertEqual(accepted.status_code, 201)
        self.assertTrue(accepted.json()["team_complete"])

    def test_team_complete_flips_when_the_roster_grows(self):
        entries = [self.add_roster(self.user, pid) for pid in (1, 4)]
        team = self.make_team(self.user, entries)
        expedition_id = self.create(team=team.id, team_source="custom").json()["id"]
        self.add_roster(self.user, 7)
        self.assertFalse(self.client.get(f"/api/v1/expeditions/{expedition_id}/").json()["team_complete"])

    def test_changing_the_time_refreshes_the_weather_and_failure_clears_it(self):
        expedition_id = self.create().json()["id"]
        self.rain.return_value = "clear"
        patched = self.client.patch(f"/api/v1/expeditions/{expedition_id}/", {"time": self.local_time(days=3).isoformat()}, format="json")
        self.assertEqual(patched.json()["weather_condition"], "clear")
        self.rain.side_effect = weather.WeatherServiceError("timeout")
        patched = self.client.patch(f"/api/v1/expeditions/{expedition_id}/", {"time": self.local_time(days=4).isoformat()}, format="json")
        self.assertEqual(patched.status_code, 200)
        self.assertIsNone(patched.json()["weather_condition"])

    def test_past_expeditions_can_be_viewed_and_deleted_but_not_changed(self):
        past = self.make_expedition(self.user, days=-1)
        self.assertEqual(self.client.get(f"/api/v1/expeditions/{past.id}/").status_code, 200)
        self.assertIsNone(self.client.get(f"/api/v1/expeditions/{past.id}/").json()["team_complete"])
        self.assertEqual(self.client.patch(f"/api/v1/expeditions/{past.id}/", {"city": "Memphis"}, format="json").status_code, 409)
        self.assertEqual(self.client.post(f"/api/v1/expeditions/{past.id}/weather/").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/v1/expeditions/{past.id}/").status_code, 204)

    def test_list_splits_upcoming_and_past_and_hides_other_trainers(self):
        self.make_expedition(self.user, days=2)
        self.make_expedition(self.user, days=-1)
        self.make_expedition(self.other, days=2)
        data = self.client.get("/api/v1/expeditions/").json()
        self.assertEqual((len(data["upcoming"]), len(data["past"])), (1, 1))

    def test_other_trainers_expeditions_are_404(self):
        theirs = self.make_expedition(self.other)
        self.assertEqual(self.client.get(f"/api/v1/expeditions/{theirs.id}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/expeditions/{theirs.id}/").status_code, 404)

    def test_login_is_required(self):
        self.assertEqual(APIClient().get("/api/v1/expeditions/").status_code, 401)


# ---------------------------------------------------------------------------------------------
# Recommendations: GET /api/v1/expeditions/<id>/recommendations/
# ---------------------------------------------------------------------------------------------
class RecommendationTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "Trainer1")

    def recommend(self, expedition, client=None):
        return (client or self.client).get(f"/api/v1/expeditions/{expedition.id}/recommendations/")

    def test_no_pokemon_gives_empty_candidates_with_notices(self):
        data = self.recommend(self.make_expedition(self.user)).json()
        self.assertEqual(data["generated"]["members"], [])
        self.assertIn("Add Pokémon", data["generated"]["notice"])
        self.assertEqual(data["favorite"]["notice"], "You have no favorite teams yet.")
        self.assertEqual(data["boosted_types"], ["water", "electric", "bug"])

    def test_a_small_roster_gets_a_partial_team_ranked_by_score(self):
        self.add_roster(self.user, 7, "water", "water")      # 2
        self.add_roster(self.user, 25, "electric", "normal")  # 1
        self.add_roster(self.user, 1, "grass", "grass")       # 0
        generated = self.recommend(self.make_expedition(self.user)).json()["generated"]
        self.assertEqual([(m["slot"], m["pokedex_id"], m["score"]) for m in generated["members"]], [(1, 7, 2), (2, 25, 1), (3, 1, 0)])
        self.assertEqual(generated["total_score"], 3)
        self.assertTrue(generated["complete"])               # uses every Pokémon owned
        self.assertTrue(generated["notice"].startswith("Add more"))

    def test_best_entry_per_species_and_a_full_team_of_six(self):
        weak = self.add_roster(self.user, 25, "normal", "normal")
        strong = self.add_roster(self.user, 25, "electric", "electric")
        for pid, fast, charged in ((7, "water", "normal"), (12, "bug", "bug"), (1, "grass", "grass"),
                                   (4, "fire", "fire"), (6, "fire", "flying"), (133, "normal", "normal")):
            self.add_roster(self.user, pid, fast, charged)
        generated = self.recommend(self.make_expedition(self.user)).json()["generated"]
        ids = [m["roster_id"] for m in generated["members"]]
        self.assertEqual(len(ids), 6)
        self.assertIn(strong.id, ids)
        self.assertNotIn(weak.id, ids)
        self.assertIsNone(generated["notice"])
        scores = [m["score"] for m in generated["members"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_duplicates_fill_the_team_only_when_needed(self):
        for _ in range(3):
            self.add_roster(self.user, 25, "electric", "electric")
        for _ in range(3):
            self.add_roster(self.user, 133, "normal", "normal")
        generated = self.recommend(self.make_expedition(self.user)).json()["generated"]
        species = [m["pokedex_id"] for m in generated["members"]]
        self.assertEqual(len(species), 6)
        self.assertEqual(sorted(set(species)), [25, 133])
        self.assertTrue(generated["complete"])

    def test_unset_move_types_score_zero(self):
        self.add_roster(self.user, 25)
        generated = self.recommend(self.make_expedition(self.user)).json()["generated"]
        self.assertEqual(generated["total_score"], 0)

    def test_favorite_prefers_complete_then_higher_score_then_lower_id(self):
        entries = [self.add_roster(self.user, pid, f, c) for pid, f, c in (
            (25, "electric", "electric"), (12, "bug", "bug"), (7, "water", "normal"),
            (1, "grass", "grass"), (4, "fire", "fire"), (6, "fire", "flying"), (133, "normal", "normal"))]
        first = self.make_team(self.user, entries[:6], name="A", favorite=True)
        self.make_team(self.user, entries[:5] + [entries[6]], name="B", favorite=True)   # ties with A
        self.make_team(self.user, entries[:2], name="Short but high", favorite=True)      # incomplete
        self.make_team(self.user, entries[:6], name="Not a favorite", favorite=False)
        favorite = self.recommend(self.make_expedition(self.user)).json()["favorite"]
        self.assertEqual(favorite["team_id"], first.id)
        self.assertTrue(favorite["complete"])

    def test_only_incomplete_favorites_are_shown_with_a_notice(self):
        a = self.add_roster(self.user, 25, "electric", "electric")
        b = self.add_roster(self.user, 7, "water", "water")
        for pid in (1, 4, 6, 150):
            self.add_roster(self.user, pid)
        self.make_team(self.user, [a], name="S1", favorite=True)
        better = self.make_team(self.user, [a, b], name="S2", favorite=True)
        favorite = self.recommend(self.make_expedition(self.user)).json()["favorite"]
        self.assertEqual(favorite["team_id"], better.id)
        self.assertFalse(favorite["complete"])
        self.assertIn("needs 6", favorite["notice"])

    def test_no_weather_and_a_past_expedition_are_both_409(self):
        self.assertEqual(self.recommend(self.make_expedition(self.user, weather_condition=None)).status_code, 409)
        self.assertEqual(self.recommend(self.make_expedition(self.user, days=-1)).status_code, 409)

    def test_other_trainers_and_anonymous_users_are_refused(self):
        expedition = self.make_expedition(self.user)
        _, other_client = self.make_user("b@example.com", "Trainer2")
        self.assertEqual(self.recommend(expedition, other_client).status_code, 404)
        self.assertEqual(self.recommend(expedition, APIClient()).status_code, 401)

    def test_nothing_is_saved_by_asking_for_recommendations(self):
        for pid in (1, 4, 7):
            self.add_roster(self.user, pid, "water", "water")
        self.recommend(self.make_expedition(self.user))
        self.assertEqual(self.user.teams.count(), 0)


# ---------------------------------------------------------------------------------------------
# The public feed and the demo data command
# ---------------------------------------------------------------------------------------------
class FeedTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, _ = self.make_user("a@example.com", "FeedTrainer")
        self.anon = APIClient()

    def feed(self):
        return self.anon.get("/api/v1/expeditions/feed/").json()

    def test_five_most_recent_completed_expeditions_newest_first(self):
        for days in range(-8, 0):
            self.make_expedition(self.user, days=days)
        self.make_expedition(self.user, days=3)   # upcoming: never shown
        data = self.feed()
        self.assertEqual(len(data), 5)
        times = [item["time"] for item in data]
        self.assertEqual(times, sorted(times, reverse=True))

    def test_upcoming_expeditions_are_never_shown(self):
        self.make_expedition(self.user, days=2)
        self.assertEqual(self.feed(), [])

    def test_only_safe_fields_are_exposed(self):
        entry = self.add_roster(self.user, 25, "electric", "electric")
        team = self.make_team(self.user, [entry], name="Sparky")
        self.make_expedition(self.user, days=-1, team=team, source="custom")
        item = self.feed()[0]
        self.assertEqual(set(item), {"id", "trainer_name", "time", "city", "state", "weather_condition", "team_name", "team_source", "team_pokemon"})
        self.assertEqual(item["team_pokemon"][0]["name"], "Pikachu")
        self.assertEqual((item["city"], item["state"]), ("Nashville", "Tennessee"))

    def test_deleted_expeditions_disappear_immediately(self):
        expedition = self.make_expedition(self.user, days=-1)
        self.assertEqual(len(self.feed()), 1)
        expedition.delete()
        self.assertEqual(self.feed(), [])

    def test_trainers_without_a_trainer_name_are_skipped(self):
        nameless = User.objects.create_user(email="n@example.com", password="Sup3rSecret!x", trainer_name=None)
        self.make_expedition(nameless, days=-1)
        self.assertEqual(self.feed(), [])

    def test_the_feed_does_not_run_a_query_per_item(self):
        for days in range(-5, 0):
            entry = self.add_roster(self.user, 25)
            self.make_expedition(self.user, days=days, team=self.make_team(self.user, [entry]))
        with CaptureQueriesContext(connection) as queries:
            self.feed()
        self.assertLessEqual(len(queries), 8)


class SeedDemoTests(APITestCase):
    def test_seed_is_repeatable_and_clear_removes_only_demo_accounts(self):
        real, _ = self.make_user("real@example.com", "RealTrainer")
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)
        demo = User.objects.filter(email__endswith="@seed.invalid")
        self.assertEqual(demo.count(), 4)
        self.assertEqual(Expedition.objects.filter(user__in=demo).count(), 8)
        self.assertFalse(demo.first().has_usable_password())     # demo accounts cannot log in
        self.assertEqual(len(APIClient().get("/api/v1/expeditions/feed/").json()), 5)
        call_command("seed_demo", clear=True, verbosity=0)
        self.assertEqual(User.objects.filter(email__endswith="@seed.invalid").count(), 0)
        self.assertTrue(User.objects.filter(pk=real.pk).exists())
