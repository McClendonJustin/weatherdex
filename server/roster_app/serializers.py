from rest_framework.serializers import ModelSerializer, PrimaryKeyRelatedField, SerializerMethodField
from pokemon_app.models import Pokemon
from pokemon_app.serializers import PokemonSummarySerializer
from .models import Roster

class RosterSerializer(ModelSerializer):
    # The client sends and receives the Pokédex number as "pokedex_id"; it is checked against
    # the Pokémon table, so an unknown number is rejected with a clear error.
    pokedex_id = PrimaryKeyRelatedField(source="pokemon", queryset=Pokemon.objects.all())
    # Read-only name, types and image of that Pokémon, so the front end needs no extra requests.
    pokemon = PokemonSummarySerializer(read_only=True)
    teams = SerializerMethodField()
    class Meta:
        model = Roster
        fields = [
            'id',
            'pokedex_id',
            'pokemon',
            'move_fast_type',
            'move_charged_type',
            'teams',
        ]
        read_only_fields = ['id', 'pokemon', 'teams']
        
    def get_teams(self, obj):
        return list(obj.team_memberships.values_list("team_id", flat=True))
    
    def update(self, instance, validated_data):
        validated_data.pop("pokemon", None)
        return super().update(instance, validated_data)

"""
{
    "id": 1,
    "pokedex_id": 1,
    "move_fast_type": "grass",
    "move_charged_type": "grass",
    "teams": [
        1, 2, 3
    ]
},
{
    "id": 2,
    "pokedex_id": 4,
    "move_fast_type": "water",
    "move_charged_type": "water",
    "teams": [
        1, 2, 3
    ]
}
"""