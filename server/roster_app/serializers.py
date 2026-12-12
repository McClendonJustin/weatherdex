from rest_framework.serializers import ModelSerializer
from .models import Roster

class RosterSerializer(ModelSerializer):
    class Meta:
        model = Roster
        fields = [
            'id',
            'pokedex_id',
            'move_fast_type',
            'move_charged_type'
        ]