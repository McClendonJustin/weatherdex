from datetime import timedelta
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from expeditions_app.models import Expedition
from pokemon_app.models import Pokemon
from roster_app.models import Roster
from teams_app.models import Team, TeamMember
from users_app.models import User

# Every demo account has an email ending in this reserved suffix (it can never be a real
# address), which is how the command finds them again to refresh or remove them.
DEMO_EMAIL_SUFFIX = "@seed.invalid"

# Each demo trainer: trainer name, then their roster as (pokedex_id, fast move type, charged
# move type), then their teams as (team name, is_favorite, [indexes into the roster]).
TRAINERS = {
    "MistyFan": {
        "roster": [(7, "water", "water"), (54, "water", "electric"), (60, "water", "water"),
                   (118, "water", "bug"), (121, "water", "psychic"), (130, "water", "dragon")],
        "teams": [("Rain Squad", True, [0, 1, 2, 3, 4, 5])],
    },
    "RouteRunner": {
        "roster": [(6, "fire", "fire"), (1, "grass", "poison"), (4, "fire", "fire"),
                   (74, "rock", "ground"), (50, "ground", "ground"), (3, "grass", "grass")],
        "teams": [("Sunny Day", True, [0, 1, 2, 3, 4, 5]), ("Quick Pick", False, [0, 2, 4, 5, 1, 3])],
    },
    "PalletPete": {
        "roster": [(87, "ice", "ice"), (124, "ice", "psychic"), (131, "ice", "water"),
                   (92, "ghost", "poison"), (93, "ghost", "ghost"), (94, "ghost", "dark")],
        "teams": [("Cold Case", True, [0, 1, 2, 3, 4, 5])],
    },
    "CeruleanSam": {
        "roster": [(142, "rock", "flying"), (149, "dragon", "flying"), (6, "fire", "flying"),
                   (63, "psychic", "psychic"), (65, "psychic", "psychic"), (18, "normal", "flying")],
        "teams": [("Wind Riders", True, [0, 1, 2, 3, 4, 5])],
    },
}

# Cities used by the demo expeditions: (city, state, latitude, longitude, timezone).
# Written here so seeding never has to call Open-Meteo.
CITIES = {
    "Nashville": ("Nashville", "Tennessee", 36.17, -86.78, "America/Chicago"),
    "Denver": ("Denver", "Colorado", 39.74, -104.98, "America/Denver"),
    "Seattle": ("Seattle", "Washington", 47.61, -122.33, "America/Los_Angeles"),
    "Portland": ("Portland", "Maine", 43.66, -70.26, "America/New_York"),
    "Phoenix": ("Phoenix", "Arizona", 33.45, -112.07, "America/Phoenix"),
    "Boston": ("Boston", "Massachusetts", 42.36, -71.06, "America/New_York"),
    "Austin": ("Austin", "Texas", 30.27, -97.74, "America/Chicago"),
    "Chicago": ("Chicago", "Illinois", 41.88, -87.63, "America/Chicago"),
}

# Completed expeditions: (trainer, city, weather, days ago, local hour, team name or None, source).
EXPEDITIONS = [
    ("MistyFan", "Seattle", "rainy", 1, 9, "Rain Squad", "favorite"),
    ("PalletPete", "Boston", "snow", 2, 18, "Cold Case", "favorite"),
    ("RouteRunner", "Phoenix", "clear", 3, 14, "Sunny Day", "favorite"),
    ("CeruleanSam", "Chicago", "windy", 4, 11, "Wind Riders", "generated"),
    ("MistyFan", "Portland", "cloudy", 6, 16, "Rain Squad", "custom"),
    ("RouteRunner", "Austin", "partly_cloudy", 8, 10, "Quick Pick", "custom"),
    ("PalletPete", "Denver", "snow", 10, 8, None, None),
    ("CeruleanSam", "Nashville", "cloudy", 12, 15, "Wind Riders", "generated"),
]


# Run with: python manage.py seed_demo          (create or refresh the demo data)
#           python manage.py seed_demo --clear  (remove the demo data and stop)
#
# Creates 4 demo trainers (MistyFan, RouteRunner, PalletPete, CeruleanSam) with rosters, teams
# and 8 completed expeditions, so the public feed (ExpeditionFeed in views.py) has something to
# show. The demo trainers can't be logged into (their passwords are unusable).
#
# REMOVING THE DEMO DATA LATER: run "python manage.py seed_demo --clear". It deletes only users
# whose email ends in @seed.invalid, and (by cascade) their rosters, teams and expeditions, which
# also frees the four trainer names. Real users are never touched. Running the command without
# --clear removes and recreates the demo data, so its dates are fresh.
class Command(BaseCommand):
    help = "Create (or refresh) demo trainers with completed expeditions for the public feed."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true",
                            help="Only remove the demo data (users with a @seed.invalid email).")

    def handle(self, *args, **options):
        removed = User.objects.filter(email__endswith=DEMO_EMAIL_SUFFIX).delete()[0]
        if options["clear"]:
            self.stdout.write(self.style.SUCCESS(f"Removed {removed} demo rows (users and everything they own)."))
            return

        needed = {pid for t in TRAINERS.values() for pid, _, _ in t["roster"]}
        have = set(Pokemon.objects.filter(pokedex_id__in=needed).values_list("pokedex_id", flat=True))
        if needed - have:
            raise CommandError(
                "The Pokémon table is missing demo Pokémon "
                f"{sorted(needed - have)}. Load it first: python manage.py loaddata pokemon"
            )

        teams = {}  # (trainer name, team name) -> Team
        users = {}
        for trainer_name, data in TRAINERS.items():
            user = User.objects.create_user(
                email=f"{trainer_name.lower()}{DEMO_EMAIL_SUFFIX}", password=None, trainer_name=trainer_name
            )
            users[trainer_name] = user
            entries = [
                Roster.objects.create(user=user, pokemon_id=pid, move_fast_type=fast, move_charged_type=charged)
                for pid, fast, charged in data["roster"]
            ]
            for team_name, is_favorite, indexes in data["teams"]:
                team = Team.objects.create(user=user, team_name=team_name, is_favorite=is_favorite)
                for slot, index in enumerate(indexes, start=1):
                    TeamMember.objects.create(team=team, roster=entries[index], slot=slot)
                teams[(trainer_name, team_name)] = team

        now = timezone.now()
        for trainer_name, city_key, weather, days_ago, hour, team_name, source in EXPEDITIONS:
            city, state, latitude, longitude, tz = CITIES[city_key]
            local = (now - timedelta(days=days_ago)).astimezone(ZoneInfo(tz))
            local = local.replace(hour=hour, minute=0, second=0, microsecond=0)
            Expedition.objects.create(
                user=users[trainer_name], time=local, city=city, state=state,
                latitude=latitude, longitude=longitude, timezone_name=tz,
                weather_condition=weather,
                team=teams[(trainer_name, team_name)] if team_name else None,
                team_source=source,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Created {len(users)} demo trainers and {len(EXPEDITIONS)} completed expeditions."
        ))
