from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
# from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
# from django.contrib.auth import authenticate

from .models import Roster
from .serializers import RosterSerializer

# Create your views here.

class RosterCollection(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        queryset = Roster.objects.filter(user=request.user).select_related("pokemon").order_by("id")
        return Response(RosterSerializer(queryset, many=True).data, status=status.HTTP_200_OK)
    
    def post(self, request):
        serializer = RosterSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        roster_entry = serializer.save(user=request.user)
        return Response(
            RosterSerializer(roster_entry).data,
            status=status.HTTP_201_CREATED,
        )

class RosterDetail(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get_object(self, request, pk):
        return get_object_or_404(Roster, pk=pk, user=request.user)
    
    def get(self, request, pk):
        entry = self.get_object(request, pk)
        return Response(RosterSerializer(entry).data, status=status.HTTP_200_OK)
    
    def patch(self, request, pk):
        entry = self.get_object(request, pk)
        serializer = RosterSerializer(entry, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(RosterSerializer(entry).data, status=status.HTTP_200_OK)
    
    def delete(self, request, pk):
        entry = self.get_object(request, pk)
        entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)