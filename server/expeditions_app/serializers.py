from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from .models import Expedition

class ExpeditionSerializer(ModelSerializer):
    trainer_name = serializers.CharField(source="user.trainer_name", read_only=True)
    
    class Meta:
        model = Expedition
        fields = [
            'id',
            'trainer_name',
            'time',
            'location',
            'weather_condition',
            'team'
        ]