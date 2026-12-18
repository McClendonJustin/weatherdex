from django.urls import path

from .views import PokemonDetail, PokemonEvolutions, PokemonList, PokemonStats

# Mounted at /api/v1/pokemon/ in task_api/urls.py.
urlpatterns = [
    path("", PokemonList.as_view(), name="pokemon-list"),
    path("<int:pk>/", PokemonDetail.as_view(), name="pokemon-detail"),
    # Height and weight, fetched live from PokéAPI (cached in Redis).
    path("<int:pk>/stats/", PokemonStats.as_view(), name="pokemon-stats"),
    # The evolution family, fetched live from PokéAPI (cached in Redis).
    path("<int:pk>/evolutions/", PokemonEvolutions.as_view(), name="pokemon-evolutions"),
]
