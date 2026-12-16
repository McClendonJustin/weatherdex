from django.db import transaction
from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from .models import Team, TeamMember# , TeamType
from roster_app.models import Roster
from pokemon_app.serializers import PokemonSummarySerializer
from expeditions_app.recommender import MAX_TEAM_SIZE, is_team_complete

class TeamMemberSerializer(ModelSerializer):
    roster = serializers.PrimaryKeyRelatedField(queryset = Roster.objects.all())
    pokedex_id = serializers.IntegerField(source="roster.pokemon_id", read_only=True)
    move_fast_type = serializers.CharField(source="roster.move_fast_type", read_only=True)
    move_charged_type = serializers.CharField(source="roster.move_charged_type", read_only=True)
    # Read-only name, types and tile image of the member's Pokémon (same shape the roster uses).
    pokemon = PokemonSummarySerializer(source="roster.pokemon", read_only=True)
    
    class Meta:
        model = TeamMember
        fields = [
            'id',
            'roster',
            'slot',
            'pokedex_id',
            'pokemon',
            'move_fast_type',
            'move_charged_type',
        ]
        
    def validate_slot(self, value):
        if not 1 <= value <= MAX_TEAM_SIZE:
            raise serializers.ValidationError(f"Slot must be between 1 and {MAX_TEAM_SIZE}.")
        return value

class TeamSerializer(ModelSerializer):
    # On output, the team's members. On create, an optional list like
    # [{"roster": 12, "slot": 1}, ...] saves the team and all its members in one request
    # (all or nothing). Changing members of an existing team still uses the members endpoints.
    members = TeamMemberSerializer(many = True, required = False)
    # Whether the team is complete right now: 6 members, or every Pokémon the trainer owns if
    # they own fewer than 6 (the same rule as the recommender and expeditions).
    complete = serializers.SerializerMethodField()
    # team_type = serializers.ChoiceField(choices=TeamType.choices, allow_blank=True, required=False)
    class Meta:
        model = Team
        fields = [
            'id',
            'team_name',
            'is_favorite',
            'complete',
            'members'
        ]
        read_only_fields = ['id', 'complete']

    def get_complete(self, obj):
        # Roster counts are remembered per request so a list of teams asks only once.
        counts = self.context.setdefault("roster_counts", {})
        if obj.user_id not in counts:
            counts[obj.user_id] = Roster.objects.filter(user=obj.user_id).count()
        return is_team_complete(len(obj.members.all()), counts[obj.user_id])

    # Checks the members list sent when creating a team: at most 6, no repeated slot or roster
    # entry, and every roster entry must belong to the user making the request. (Each item's
    # slot is already checked to be 1-6 by TeamMemberSerializer.)
    def validate_members(self, value):
        if self.instance is not None:
            raise serializers.ValidationError(
                "Members can't be changed here. Use the team's members endpoints."
            )
        if len(value) > MAX_TEAM_SIZE:
            raise serializers.ValidationError(f"A team can have at most {MAX_TEAM_SIZE} members.")
        if len({m["slot"] for m in value}) != len(value):
            raise serializers.ValidationError("Each member needs a different slot.")
        if len({m["roster"].id for m in value}) != len(value):
            raise serializers.ValidationError("The same roster entry can't be on a team twice.")
        user = self.context["request"].user
        if any(m["roster"].user_id != user.id for m in value):
            raise serializers.ValidationError("You can only add Pokémon from your own roster.")
        return value

    # Creates the team and its members together; if anything fails nothing is saved.
    def create(self, validated_data):
        members = validated_data.pop("members", [])
        with transaction.atomic():
            team = Team.objects.create(**validated_data)
            for member in members:
                TeamMember.objects.create(team=team, roster=member["roster"], slot=member["slot"])
        return team