from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from .models import Team, TeamMember
from roster_app.models import Roster

class TeamMemberSerializer(ModelSerializer):
    roster = serializers.PrimaryKeyRelatedField(queryset = Roster.objects.all())
    
    class Meta:
        model = TeamMember
        fields = [
            'id',
            'roster',
            'slot'
        ]

class TeamSerializer(ModelSerializer):
    members = TeamMemberSerializer(many = True, read_only = True)
    class Meta:
        model = Team
        fields = [
            'id',
            'team_name',
            'team_type',
            'members'
        ]