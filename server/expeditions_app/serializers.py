from zoneinfo import ZoneInfo

from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from django.utils import timezone
from roster_app.models import Roster
from pokemon_app.serializers import PokemonSummarySerializer
from teams_app.models import Team
from task_api.fields import OwnedPrimaryKeyRelatedField
from .models import Expedition
from .recommender import is_team_complete, required_team_size


# A small add-on shared by the serializers below. The database stores an expedition's time
# in UTC, but trainers think in the local time at the expedition's location. This changes the
# "time" in the JSON we send back into that local time (with its UTC offset, e.g.
# 2026-12-18T14:00:00-06:00), using the timezone_name saved on the expedition.
class LocalTimeMixin:
    def to_representation(self, instance):
        data = super().to_representation(instance)
        local_time = instance.time.astimezone(ZoneInfo(instance.timezone_name))
        data["time"] = local_time.isoformat()
        return data


# The full view of an expedition, used by the owner's own endpoints (list, create, detail,
# update). Used by ExpeditionsListCreate and ExpeditionDetail in views.py.
#
# What the client may send:  time, city, state, team, team_source
# What only the server sets: weather_condition, latitude, longitude, timezone_name
# (those four are read-only here; the view fills them in after geocoding and fetching weather).
class ExpeditionSerializer(LocalTimeMixin, ModelSerializer):
    # The owner's trainer name, read from the related User (the Expedition itself has no
    # trainer_name column).
    trainer_name = serializers.CharField(source="user.trainer_name", read_only=True)

    # The planned time as the trainer would type it: local to the expedition's location, with
    # NO UTC offset (e.g. "2026-12-18T14:00:00" or "2026-12-18T14:00"). Strings that include an
    # offset are rejected, because the view re-stamps this value with the location's real
    # timezone once geocoding has found it.
    time = serializers.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"],
        error_messages={
            "invalid": "Use the local time at the destination without a UTC offset or 'Z', "
                       "for example 2026-12-18T14:00 or 2026-12-18T14:00:00.",
        },
    )

    # The team chosen for the expedition (optional). Only the requesting trainer's own teams are
    # accepted; anyone else's team id gets the same "does not exist" error as an unknown id (see
    # task_api/fields.py). The views pass the request in as context for this.
    team = OwnedPrimaryKeyRelatedField(queryset=Team.objects.all(), required=False, allow_null=True)

    # Whether the expedition's team is complete right now (6 members, or every Pokémon the
    # trainer owns if they own fewer than 6). Worked out live, so it turns False if a team
    # loses a member or the roster grows. None when there is no team, or the expedition is in
    # the past (history is exempt).
    team_complete = serializers.SerializerMethodField()

    class Meta:
        model = Expedition
        fields = [
            'id',
            'trainer_name',
            'time',
            'city',
            'state',
            'weather_condition',
            'team',
            'team_source',
            'team_complete',
            'latitude',
            'longitude',
            'timezone_name',
        ]
        read_only_fields = [
            'id',
            'weather_condition',
            'latitude',
            'longitude',
            'timezone_name',
        ]

    def get_team_complete(self, obj):
        if obj.team is None or obj.time < timezone.now():
            return None
        roster_count = Roster.objects.filter(user=obj.team.user_id).count()
        return is_team_complete(obj.team.members.count(), roster_count)

    # Checks that team and team_source agree with each other, for both creating and
    # (partial) updating. Rules: a team needs a team_source; a team_source needs a team;
    # and clearing the team also clears the team_source. For an update, anything the client
    # did not send is read from the existing expedition (self.instance).
    def validate(self, attrs):
        current_team = self.instance.team if self.instance else None
        current_source = self.instance.team_source if self.instance else None

        team = attrs.get("team", current_team)

        if "team" in attrs and attrs["team"] is None:
            attrs["team_source"] = None
            return attrs

        source = attrs.get("team_source", current_source)

        # A newly chosen team must be complete (see recommender.is_team_complete): 6 members,
        # or every Pokémon the trainer owns if they own fewer than 6.
        if team is not None and "team" in attrs:
            roster_count = Roster.objects.filter(user=team.user_id).count()
            if not is_team_complete(team.members.count(), roster_count):
                raise serializers.ValidationError({
                    "team": (
                        f"A team needs {max(required_team_size(roster_count), 1)} Pokémon "
                        "(6, or all of your Pokémon if you have fewer than 6) "
                        "before it can be used on an expedition."
                    )
                })

        if team is not None and "team" in attrs and "team_source" not in attrs:
            raise serializers.ValidationError(
                {"team_source": "team_source is required when a team is set."}
            )
        if team is None and source is not None:
            raise serializers.ValidationError(
                {"team_source": "team_source can only be set when a team is set."}
            )
        return attrs


# The public, read-only view of an expedition, used by the homepage feed (added to views.py
# later). It deliberately leaves out latitude, longitude, timezone_name and the team's id:
# the feed shows only who, when (local time), roughly where (city and state), the weather,
# and what kind of team. Nothing in it can be edited.
class ExpeditionFeedSerializer(LocalTimeMixin, ModelSerializer):
    trainer_name = serializers.CharField(source="user.trainer_name", read_only=True)

    # The team's name (may be blank, or None when the expedition has no team), so the feed can
    # show "Name" next to the Generated / Favorite / Custom label in team_source.
    team_name = serializers.SerializerMethodField()

    # The team's Pokémon in slot order (slot, name, types, tile image) so the feed can show them.
    # This is the team's current makeup, not a snapshot from when the expedition happened.
    team_pokemon = serializers.SerializerMethodField()

    class Meta:
        model = Expedition
        fields = [
            'id',
            'trainer_name',
            'time',
            'city',
            'state',
            'weather_condition',
            'team_name',
            'team_source',
            'team_pokemon',
        ]
        read_only_fields = fields

    def get_team_name(self, obj):
        return obj.team.team_name if obj.team else None

    def get_team_pokemon(self, obj):
        if obj.team is None:
            return []
        members = sorted(obj.team.members.all(), key=lambda m: m.slot)
        return [
            {"slot": m.slot, **PokemonSummarySerializer(m.roster.pokemon).data} for m in members
        ]
