from django.contrib import admin

from .models import Pokemon


# Lets you browse and search the Pokémon table at /admin/.
@admin.register(Pokemon)
class PokemonAdmin(admin.ModelAdmin):
    list_display = ["pokedex_id", "name", "genus", "type_primary", "type_secondary"]
    search_fields = ["name"]
