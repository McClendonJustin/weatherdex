from rest_framework.serializers import ModelSerializer
from .models import User
from roster_app.serializers import RosterSerializer
from teams_app.serializers import TeamSerializer

class UserSerializer(ModelSerializer):
    rosters = RosterSerializer(many = True, read_only = True)
    teams = TeamSerializer(many = True, read_only = True)
    
    class Meta:
        model = User
        fields = [
            'email',
            'trainer_name',
            'rosters',
            'teams'
        ]
        
"""
{
    "email": "justin@justin.com",
    "trainer_name": "Justin0624",
    "rosters": [
        {
            "id": 1,
            "pokedex_id": 25,
            "move_fast_type": "electric",
            "move_charged_type": "electric",
            "teams": [1, 2, 3, 4]
        },
        {
            "id": 2,
            "pokedex_id": 9,
            "move_fast_type": "fire",
            "move_charged_type": "fire",
            "teams": [2, 4, 6, 8]
        },
    ],
    "teams": [
        {
            "id": 1,
            "team_name": "Fire Team",
            "team_type": "favorite",
            "members": [
                {
                    "id": 1,
                    "team": 1,
                    "roster": 1,
                    "slot": 1
                },
                {
                    "id": 2,
                    "team": 1,
                    "roster": 2,
                    "slot": 2
                }
            ]
        }
    ],
    "expeditions": [
        {
            "id": 1,
            "time": "2026-12-25 13:30:00",
            "location": "35.681114, -85.773092",
            "weather_condition": "clear",
            "team": 1
        }
    ]
}
"""