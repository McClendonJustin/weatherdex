from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import authenticate
from django.db import transaction

from .models import User
from .serializers import UserSerializer, RegisterSerializer, UserUpdateSerializer, PasswordChangeSerializer, DeleteAccountSerializer

# Create your views here.

def _resolve_login_email(identifier):
    cleaned = identifier.strip()
    if not cleaned:
        return None
    
    if "@" in cleaned:
        user = User.objects.filter(email__iexact=cleaned).first()
        return user.email if user else None
    
    user = User.objects.filter(trainer_name__iexact=cleaned).first()
    return user.email if user else None

class Register(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user = user)
        return Response(
            {
                "token": token.key,
                "user": UserSerializer(user).data
            },
            status=status.HTTP_201_CREATED
        )
        
class LogIn(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    
    def post(self, request):
        
        identifier = str(request.data.get("username") or "").strip()
        password = request.data.get("password")
        
        if not identifier or not password:
            return Response(
                {"detail": "Username (trainer name or email) and password are required."},
                status = status.HTTP_400_BAD_REQUEST,
            )
            
        login_email = _resolve_login_email(identifier)
 
        user = (
            authenticate(request, username=login_email, password=password)
            if login_email
            else None
        )
        if user is None:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user = user)
        return Response(
            {
                "token": token.key,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
    
class LogOut(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # request.user.auth_token.delete()
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
class Me(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
    
    # Permanently deletes the logged-in user's account (D22). Needs {"password": "..."} in the
    # body. Deleting the user also deletes, by cascade, their token, roster, teams (and members)
    # and expeditions, so the email and trainer name can be registered again. Staff and
    # superuser accounts are refused (manage those in the Django admin).
    def delete(self, request):
        user = request.user
        if user.is_staff or user.is_superuser:
            return Response(
                {"detail": "Staff accounts can't be deleted here. Use the Django admin."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = DeleteAccountSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    def patch(self, request):
        change_password = ("current_password" in request.data and "new_password" in request.data)
        check_password_payload = ("current_password" in request.data or "new_password" in request.data)
        change_trainer_name = "trainer_name" in request.data
        detail = []
        
        if check_password_payload and not change_password:
            return Response(
                {"detail": "Both current_password and new_password are required to change password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
            
        # Both changes are checked first and saved together in one transaction, so a bad
        # trainer name can't leave the password changed (or the other way round).
        password_serializer = None
        if change_password:
            password_serializer = PasswordChangeSerializer(
                data = request.data,
                context = {"request": request},
            )
            password_serializer.is_valid(raise_exception=True)

        name_serializer = None
        if change_trainer_name:
            name_serializer = UserUpdateSerializer(
                request.user,
                data = {"trainer_name": request.data.get("trainer_name")},
                partial=True,
            )
            name_serializer.is_valid(raise_exception=True)

        # A password change also rotates the login token: every old token is deleted (so any other
        # device or stolen token stops working) and a new one is created inside the same transaction.
        # The response carries it, and the front end swaps it in so this browser stays signed in.
        new_token = None
        with transaction.atomic():
            if password_serializer:
                password_serializer.save()
                Token.objects.filter(user=request.user).delete()
                new_token = Token.objects.create(user=request.user)
                detail.append("Password changed successfully.")
            if name_serializer:
                name_serializer.save()
                detail.append("Trainer name changed successfully.")

        if detail:
            payload = {
                "detail": " ".join(detail),
                "user": UserSerializer(request.user).data,
            }
            if new_token is not None:
                payload["token"] = new_token.key
            return Response(payload, status=status.HTTP_200_OK)
            
        return Response(
            {"detail": "Please provide trainer_name or current_password and new_password."},
            status=status.HTTP_400_BAD_REQUEST,
        )