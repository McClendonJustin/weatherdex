from django.shortcuts import get_object_or_404
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from expeditions_app.recommender import MAX_TEAM_SIZE
from .models import Team, TeamMember
from .serializers import TeamSerializer, TeamMemberSerializer

# Create your views here.
class TeamListCreate(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = (
            Team.objects.filter(user=request.user)
            .prefetch_related("members__roster__pokemon")
            .order_by("-is_favorite", "id")
        )
        return Response(TeamSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = TeamSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        team = serializer.save(user=request.user)
        return Response(TeamSerializer(team).data, status=status.HTTP_201_CREATED)

class TeamDetail(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return get_object_or_404(
            Team.objects.prefetch_related("members__roster__pokemon"),
            pk=pk,
            user=request.user,
        )

    def get(self, request, pk):
        team = self.get_object(request, pk)
        return Response(TeamSerializer(team).data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        team = self.get_object(request, pk)
        serializer = TeamSerializer(team, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(TeamSerializer(team).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        team = self.get_object(request, pk)
        team.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TeamMemberAdd(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        team = get_object_or_404(Team, pk=pk, user=request.user)
        # A team holds at most 6 Pokémon. This count only gives a friendly early message. The real
        # guarantee is in the database: slots must be 1-6 (TeamMemberSerializer.validate_slot) and each
        # slot can be used once per team (the unique_slot_per_team constraint), so even two simultaneous
        # requests cannot create a 7th member; the second one hits the IntegrityError handled below.
        if team.members.count() >= MAX_TEAM_SIZE:
            return Response(
                {"detail": f"A team can have at most {MAX_TEAM_SIZE} members."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # The request goes in as context so the roster field accepts only this trainer's own entries.
        serializer = TeamMemberSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        try:
            member = serializer.save(team=team)
        except IntegrityError:
            return Response(
                {"detail": "This Pokémon or slot is already in use on this team."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(TeamMemberSerializer(member).data, status=status.HTTP_201_CREATED)


class TeamMemberRemove(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk, member_pk):
        team = get_object_or_404(Team, pk=pk, user=request.user)
        member = get_object_or_404(TeamMember, pk=member_pk, team=team)
        member.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TeamSlotSwap(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        team = get_object_or_404(Team, pk=pk, user=request.user)
        slot_a = request.data.get("slot_a")
        slot_b = request.data.get("slot_b")

        if (
            isinstance(slot_a, bool)
            or isinstance(slot_b, bool)
            or not isinstance(slot_a, int)
            or not isinstance(slot_b, int)
            or slot_a <= 0
            or slot_b <= 0
            or slot_a == slot_b
        ):
            return Response(
                {"detail": "Provide two distinct positive integer slots (slot_a and slot_b)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        member_a = TeamMember.objects.filter(team=team, slot=slot_a).first()
        member_b = TeamMember.objects.filter(team=team, slot=slot_b).first()

        if not member_a or not member_b:
            return Response(
                {"detail": "Both slots must currently contain a Pokémon to swap."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            ghost_slot = -1
            member_a.slot = ghost_slot
            member_a.save(update_fields=["slot"])

            member_b.slot = slot_a
            member_b.save(update_fields=["slot"])

            member_a.slot = slot_b
            member_a.save(update_fields=["slot"])

            member_a.refresh_from_db(fields=["slot"])
            member_b.refresh_from_db(fields=["slot"])
            if member_a.slot <= 0 or member_b.slot <= 0:
                raise IntegrityError("Swap ended with a non-positive slot.")

        return Response(TeamSerializer(team).data, status=status.HTTP_200_OK)