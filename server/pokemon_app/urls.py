from django.urls import path

from .views import PokemonDetail, PokemonList

# Mounted at /api/v1/pokemon/ in task_api/urls.py.
urlpatterns = [
    path("", PokemonList.as_view(), name="pokemon-list"),
    path("<int:pk>/", PokemonDetail.as_view(), name="pokemon-detail"),
]
