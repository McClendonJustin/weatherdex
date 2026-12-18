from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Pokemon
from .pokeapi import PokeApiError, get_evolution_line, get_measurements
from .serializers import PokemonDetailSerializer, PokemonSummarySerializer


# 20 Pokémon per page; the client asks for the next page with ?page=2. A page past the end gives
# a 404 ("Invalid page").
class PokemonPagination(PageNumberPagination):
    page_size = 20


# GET /api/v1/pokemon/?search=pika&page=1
# Public search of the Pokemon table (pokemon_app/models.py). A number matches that Pokédex id,
# any other text matches names containing it (ignoring case). A blank or missing search browses
# everything from #1. Results are always in Pokédex order. If a search matches nothing, the
# response still has an empty "results" plus a message and the first 20 Pokémon as "suggestions".
class PokemonList(APIView):
    # No login needed, and any token sent is ignored so an expired one can't cause a 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        search = request.query_params.get("search", "").strip()
        queryset = Pokemon.objects.all()
        if search.isdigit():
            queryset = queryset.filter(pokedex_id=int(search))
        elif search:
            queryset = queryset.filter(name__icontains=search)

        paginator = PokemonPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        response = paginator.get_paginated_response(
            PokemonSummarySerializer(page, many=True).data
        )

        if search and paginator.page.paginator.count == 0:
            response.data["message"] = (
                f"No Pokémon found for '{search}'. Showing the first 20 Pokémon instead."
            )
            response.data["suggestions"] = PokemonSummarySerializer(
                Pokemon.objects.all()[:PokemonPagination.page_size], many=True
            ).data
        return response


# GET /api/v1/pokemon/<id>/
# Public details page data for one Pokémon (name, genus, types, description, both images), or 404.
class PokemonDetail(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        pokemon = get_object_or_404(Pokemon, pk=pk)
        return Response(PokemonDetailSerializer(pokemon).data)


# GET /api/v1/pokemon/<id>/stats/
# Public. A Pokémon's height in metres and weight in kilograms, fetched live from PokéAPI by
# pokeapi.py and remembered in Redis for a week. It is a separate request from the details above
# so the details page can draw straight from our own database and fill this in afterwards; if
# PokéAPI is down, only this part is missing. 404 if the Pokémon isn't in our table (PokéAPI is
# not called), 503 with {"detail": message, "reason": code} if PokéAPI can't be reached or
# answers badly.
class PokemonStats(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        pokemon = get_object_or_404(Pokemon, pk=pk)
        try:
            measurements = get_measurements(pokemon.pokedex_id)
        except PokeApiError as error:
            return Response(
                {"detail": error.message, "reason": error.reason},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"pokedex_id": pokemon.pokedex_id, **measurements})


# GET /api/v1/pokemon/<id>/evolutions/
# The Pokémon's evolution family for the details page: {"evolutions": [{pokedex_id, name, image,
# depth}, ...]} in the order the page draws them (see _flatten_chain in pokeapi.py). The family
# comes live from PokéAPI (cached in Redis); names and pictures come from our own table, and a
# member we don't have is left out. A Pokémon that doesn't evolve gets an empty list, so the page
# can leave the section out. 404 if the Pokémon isn't in our table (PokéAPI is not called), 503
# with {"detail": message, "reason": code} if PokéAPI can't be reached or answers badly.
class PokemonEvolutions(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        pokemon = get_object_or_404(Pokemon, pk=pk)
        try:
            line = get_evolution_line(pokemon.pokedex_id)
        except PokeApiError as error:
            return Response(
                {"detail": error.message, "reason": error.reason},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        ours = Pokemon.objects.in_bulk([member["pokedex_id"] for member in line])
        evolutions = [
            {
                "pokedex_id": member["pokedex_id"],
                "name": ours[member["pokedex_id"]].name,
                "image": ours[member["pokedex_id"]].image_detail_url,
                "depth": member["depth"],
            }
            for member in line
            if member["pokedex_id"] in ours
        ]
        return Response({"evolutions": evolutions if len(evolutions) > 1 else []})
