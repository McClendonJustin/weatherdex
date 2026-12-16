from rest_framework.serializers import ModelSerializer, ReadOnlyField

from .models import Pokemon


# The short version of a Pokémon, nested inside roster responses (and later team and expedition
# responses) so the front end gets a name, types and tile image without extra requests.
# Read-only: it is only ever used to show data.
class PokemonSummarySerializer(ModelSerializer):
    types = ReadOnlyField()
    image = ReadOnlyField(source="image_detail_url")

    class Meta:
        model = Pokemon
        fields = ["pokedex_id", "name", "types", "image"]
        read_only_fields = fields


# The full version, for the public Pokémon details page: everything in the summary plus the
# category line, description and the large artwork.
class PokemonDetailSerializer(PokemonSummarySerializer):
    image_full = ReadOnlyField(source="image_full_url")

    class Meta(PokemonSummarySerializer.Meta):
        fields = ["pokedex_id", "name", "genus", "types", "description", "image", "image_full"]
        read_only_fields = fields
