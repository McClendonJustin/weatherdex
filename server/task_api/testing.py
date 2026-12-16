# Shared building blocks for every app's tests (tests.py in each app). Run all tests with:
#   python manage.py test
import logging
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

import expeditions_app.weather as weather
from expeditions_app.models import Expedition
from roster_app.models import Roster
from teams_app.models import Team, TeamMember
from users_app.models import User

PASSWORD = "Sup3rSecret!x"

# The app logs warnings on purpose (failed weather lookups, cache problems), and many tests
# trigger those on purpose. Silence logging during tests so the test output stays readable.
logging.disable(logging.CRITICAL)


# The base class for tests that touch the database. Each test runs in its own transaction that
# is rolled back afterwards, so tests never leave data behind or affect each other.
#  - "pokemon" fixture: the first 151 Pokémon, so roster entries have real species to point at.
#  - Cache: swapped for a throwaway in-memory cache, so tests never touch Redis, and cleared
#    before each test (weather.py's cache circuit breaker is reset too).
@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class APITestCase(TestCase):
    fixtures = ["pokemon"]

    def setUp(self):
        cache.clear()
        weather._cache_unavailable_until = 0.0

    # Creates a user and returns (user, client) where the client is already logged in with the
    # user's token. The user manager creates the token, so we only look it up.
    def make_user(self, email, trainer_name, **extra):
        user = User.objects.create_user(
            email=email, password=PASSWORD, trainer_name=trainer_name, **extra
        )
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get(user=user).key)
        return user, client

    # One roster entry (a Pokémon the trainer owns). Pokémon ids come from the fixture (1-151).
    def add_roster(self, user, pokedex_id, fast=None, charged=None):
        return Roster.objects.create(
            user=user, pokemon_id=pokedex_id, move_fast_type=fast, move_charged_type=charged
        )

    # A team whose members are the given roster entries, in slots 1, 2, 3, ...
    def make_team(self, user, entries, name="Team", favorite=False):
        team = Team.objects.create(user=user, team_name=name, is_favorite=favorite)
        for slot, entry in enumerate(entries, start=1):
            TeamMember.objects.create(team=team, roster=entry, slot=slot)
        return team

    # An expedition saved straight into the database (no geocoding or weather calls), with the
    # weather already set. Negative `days` makes a past (completed) expedition.
    def make_expedition(self, user, weather_condition="rainy", days=2, team=None, source=""):
        return Expedition.objects.create(
            user=user,
            time=timezone.now() + timedelta(days=days),
            city="Nashville",
            state="Tennessee",
            latitude=36.17,
            longitude=-86.78,
            timezone_name="America/Chicago",
            weather_condition=weather_condition,
            team=team,
            team_source=source,
        )
