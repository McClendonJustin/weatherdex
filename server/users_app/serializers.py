from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from .models import User, normalize_trainer_name
from roster_app.serializers import RosterSerializer
from teams_app.serializers import TeamSerializer
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password

# Returns True if another user already has this trainer name, ignoring upper/lower case.
# When a user is changing their own name, pass their id as exclude_pk so their own current
# name doesn't count as "taken" (this also allows changing only the capitalization).
def _trainer_name_taken(value, exclude_pk=None):
    others = User.objects.filter(trainer_name__iexact=value)
    if exclude_pk is not None:
        others = others.exclude(pk=exclude_pk)
    return others.exists()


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
        
class RegisterSerializer(ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    trainer_name = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=50,
    )
    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'trainer_name',
            'password',
            'password_confirm'
        ]
        
    # Rejects an email that is already registered in any capitalization, and returns it in
    # lowercase (the form that gets stored).
    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    # Checks the trainer name's format, then that nobody else has it in any capitalization.
    # The name is returned as typed.
    def validate_trainer_name(self, value):
        try:
            value = normalize_trainer_name(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        if _trainer_name_taken(value):
            raise serializers.ValidationError("That trainer name is already taken.")
        return value

    def validate(self, attrs):
        if attrs.get("password") != attrs.pop("password_confirm", None):
            raise serializers.ValidationError({"password_confirm": "Passwords must match."})
        # Applies the AUTH_PASSWORD_VALIDATORS from settings.py (not too common, not all
        # digits, not too similar to the email or trainer name).
        try:
            validate_password(attrs["password"], user=User(email=attrs.get("email"), trainer_name=attrs.get("trainer_name")))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs
    
    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
    
class UserUpdateSerializer(ModelSerializer):
    trainer_name = serializers.CharField(
        required = False,
        allow_blank = False,
        max_length = 50,
    )
    
    class Meta:
        model = User
        # Email is deliberately left out: it is the login identity and cannot be changed (D17).
        fields = ["trainer_name"]
        
    # Same checks as registration, except the user's own current name doesn't count as taken.
    def validate_trainer_name(self, value):
        try:
            value = normalize_trainer_name(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        if _trainer_name_taken(value, exclude_pk=self.instance.pk if self.instance else None):
            raise serializers.ValidationError("That trainer name is already taken.")
        return value

class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only = True)
    new_password = serializers.CharField(write_only = True, min_length = 8)
    
    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
    
    # Applies the AUTH_PASSWORD_VALIDATORS from settings.py to the new password.
    def validate_new_password(self, value):
        try:
            validate_password(value, user=self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        return user

# Confirms a profile deletion: the request must include the user's current password. Used by
# Me.delete in views.py. Like PasswordChangeSerializer it needs the request in its context.
class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(write_only = True)

    def validate_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Password is incorrect.")
        return value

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
        }
    ],
    "teams": [
        {
            "id": 1,
            "team_name": "Fire Team",
            "is_favorite": "True",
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