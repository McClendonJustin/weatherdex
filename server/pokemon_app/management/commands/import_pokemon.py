import re
import time

import requests
from django.core.management.base import BaseCommand, CommandError

from pokemon_app.models import Pokemon, PokemonType

POKEAPI = "https://pokeapi.co/api/v2"
REQUEST_TIMEOUT_SECONDS = 10
PAUSE_BETWEEN_POKEMON_SECONDS = 0.1
PROGRESS_EVERY = 25
VALID_TYPES = set(PokemonType.values)


# Run with: python manage.py import_pokemon [--limit N]
# Fills the Pokemon table (pokemon_app/models.py) from PokeAPI. Pokémon already in the table are
# skipped, so running it again only adds new ones. The result is what gets exported to the
# fixture (pokemon_app/fixtures/pokemon.json).
class Command(BaseCommand):
    help = "Import Pokémon from PokeAPI into the database (skips ones already imported)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None,
                            help="Only consider the first N Pokémon (by Pokédex number).")

    def handle(self, *args, **options):
        session = requests.Session()
        # Tells PokéAPI who is calling (they ask callers to identify themselves); it shows in their logs.
        session.headers["User-Agent"] = "weatherdex-pokemon-importer"

        species_list = self.get_json(session, f"{POKEAPI}/pokemon-species?limit=2000")["results"]
        # Each entry's url ends with its Pokédex number, e.g. ".../pokemon-species/25/".
        ids = sorted(int(entry["url"].rstrip("/").rsplit("/", 1)[1]) for entry in species_list)
        if options["limit"]:
            ids = ids[: options["limit"]]

        already = set(Pokemon.objects.values_list("pokedex_id", flat=True))
        todo = [i for i in ids if i not in already]
        self.stdout.write(f"{len(ids)} considered, {len(ids) - len(todo)} already imported, {len(todo)} to fetch.")

        added, failed = 0, []
        for number, pokedex_id in enumerate(todo, start=1):
            try:
                Pokemon.objects.update_or_create(pokedex_id=pokedex_id, defaults=self.fetch_one(session, pokedex_id))
                added += 1
            except Exception as error:
                failed.append(pokedex_id)
                self.stderr.write(f"  #{pokedex_id} failed: {error}")
            if number % PROGRESS_EVERY == 0:
                self.stdout.write(f"  {number}/{len(todo)} done")
            time.sleep(PAUSE_BETWEEN_POKEMON_SECONDS)

        self.stdout.write(self.style.SUCCESS(f"Added {added}, failed {len(failed)}."))
        if failed:
            self.stdout.write(f"Failed ids (run again to retry): {failed}")

    # GET with a timeout and one retry on a temporary failure (network error, 429 or 5xx).
    def get_json(self, session, url):
        for attempt in (1, 2):
            try:
                response = session.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
                if response.status_code == 429 or response.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {response.status_code}")
                response.raise_for_status()
                return response.json()
            except (requests.ConnectionError, requests.Timeout, requests.HTTPError, ValueError) as error:
                if attempt == 2 or (isinstance(error, requests.HTTPError) and "HTTP 4" in str(error)
                                    and "429" not in str(error)):
                    raise CommandError(f"{url}: {error}")
                time.sleep(1)

    # Two calls per Pokémon: the species (names, genus, descriptions) and the Pokémon (types).
    # Returns the field values for the Pokemon row.
    def fetch_one(self, session, pokedex_id):
        species = self.get_json(session, f"{POKEAPI}/pokemon-species/{pokedex_id}/")
        pokemon = self.get_json(session, f"{POKEAPI}/pokemon/{pokedex_id}/")

        name = next((n["name"] for n in species["names"] if n["language"]["name"] == "en"),
                    species["name"].title())
        genus = next((g["genus"] for g in species["genera"] if g["language"]["name"] == "en"), "")

        types = [t["type"]["name"] for t in sorted(pokemon["types"], key=lambda t: t["slot"])]
        if not types or any(t not in VALID_TYPES for t in types):
            raise ValueError(f"unexpected types {types}")

        return {
            "name": name,
            "genus": genus,
            "type_primary": types[0],
            "type_secondary": types[1] if len(types) > 1 else None,
            "description": self.newest_description(species["flavor_text_entries"]),
        }

    # Picks the English Pokédex entry from the newest game (higher version id = newer game; falls
    # back to list order) and turns line breaks and form feeds into single spaces.
    def newest_description(self, entries):
        english = [e for e in entries if e["language"]["name"] == "en"]
        if not english:
            return ""

        def version_id(entry):
            match = re.search(r"/version/(\d+)/?$", entry["version"]["url"])
            return int(match.group(1)) if match else -1

        newest = max(enumerate(english), key=lambda pair: (version_id(pair[1]), pair[0]))[1]
        return re.sub(r"\s+", " ", newest["flavor_text"]).strip()
