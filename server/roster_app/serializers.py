from rest_framework.serializers import ModelSerializer, PrimaryKeyRelatedField, SerializerMethodField, ValidationError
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

    # Runs when pokedex_id is sent. On an update (PATCH /roster/<id>/) the Pokémon of an entry cannot
    # change, so a different one is refused with a 400 instead of being silently ignored. Sending the
    # species the entry already has is fine (a client may resend the whole object). Creating an entry
    # (POST) has no existing instance, so any valid Pokémon is accepted there.
    def validate_pokedex_id(self, value):
        if isinstance(self.instance, Roster) and value != self.instance.pokemon:
            raise ValidationError("A roster entry's Pokémon can't be changed. Delete this entry and add the Pokémon you want instead.")
        return value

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