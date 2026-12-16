from django.db import models


# The 18 Pokémon types. Used for a Pokémon's own types (below) and, in roster_app/models.py,
# for the type of each move on a roster entry. It lives here because roster_app depends on
# pokemon_app, never the other way around.
class PokemonType(models.TextChoices):
    FIRE = "fire", "Fire"
    GRASS = "grass", "Grass"
    GROUND = "ground", "Ground"
    NORMAL = "normal", "Normal"
    ROCK = "rock", "Rock"
    FAIRY = "fairy", "Fairy"
    FIGHTING = "fighting", "Fighting"
    POISON = "poison", "Poison"
    WATER = "water", "Water"
    ELECTRIC = "electric", "Electric"
    BUG = "bug", "Bug"
    ICE = "ice", "Ice"
    STEEL = "steel", "Steel"
    DRAGON = "dragon", "Dragon"
    FLYING = "flying", "Flying"
    PSYCHIC = "psychic", "Psychic"
    DARK = "dark", "Dark"
    GHOST = "ghost", "Ghost"


# Where pokemon.com keeps its official artwork. The file names use the Pokédex number padded
# to three digits ("025.png"); 1000 and up are used as they are ("1025.png").
IMAGE_BASE_URL = "https://assets.pokemon.com/assets/cms2/img/pokedex"


# One row per Pokémon species, filled by the import_pokemon command (from PokeAPI) or loaded
# from the fixture. Public, read-only reference data: nobody edits it through the API.
# Roster entries point at it (roster_app.Roster.pokemon) and the public search and detail
# endpoints read from it.
class Pokemon(models.Model):
    # The national Pokédex number is the primary key, so Roster can store the same number it
    # always did, now checked against this table.
    pokedex_id = models.PositiveIntegerField(primary_key=True)
    # English display name, e.g. "Pikachu" or "Mr. Mime".
    name = models.CharField(max_length=100, db_index=True)
    # The category line, e.g. "Mouse Pokémon".
    genus = models.CharField(max_length=100, blank=True)
    type_primary = models.CharField(max_length=20, choices=PokemonType.choices)
    # Many Pokémon have only one type.
    type_secondary = models.CharField(
        max_length=20,
        choices=PokemonType.choices,
        null=True,
        blank=True,
    )
    # One cleaned-up English Pokédex entry.
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["pokedex_id"]
        verbose_name_plural = "pokemon"

    def __str__(self):
        return f"{self.name} #{self.pokedex_id}"

    # Small (215 px) artwork, for tiles on the roster, team and expedition pages.
    @property
    def image_detail_url(self):
        return f"{IMAGE_BASE_URL}/detail/{self.pokedex_id:03d}.png"

    # Large (475 px) artwork, for the Pokémon details page.
    @property
    def image_full_url(self):
        return f"{IMAGE_BASE_URL}/full/{self.pokedex_id:03d}.png"

    # The types as a list, e.g. ["fire", "flying"] or ["electric"].
    @property
    def types(self):
        return [t for t in (self.type_primary, self.type_secondary) if t]
