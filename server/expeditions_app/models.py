from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from users_app.models import User
from teams_app.models import Team

# Create your models here.

# The seven Pokémon GO weather conditions. The first value is what is stored in the
# database; the second is the human-readable label. Used by Expedition.weather_condition
# below and by the mapping code in weather.py.
class WeatherCondition(models.TextChoices):
    CLEAR = "clear", "Clear"
    PARTLY_CLOUDY = "partly_cloudy", "Partly Cloudy"
    CLOUDY = "cloudy", "Cloudy"
    RAINY = "rainy", "Rainy"
    SNOW = "snow", "Snow"
    WINDY = "windy", "Windy"
    FOG = "fog", "Fog"

# Which Pokémon types get a boost under each weather condition. The recommender will look
# up the expedition's weather here to score roster Pokémon, and the expedition views use it
# to tell the client which types are boosted.
WEATHER_BOOSTED_TYPES = {
    WeatherCondition.CLEAR: ["fire", "grass", "ground"],
    WeatherCondition.PARTLY_CLOUDY: ["normal", "rock"],
    WeatherCondition.CLOUDY: ["fairy", "fighting", "poison"],
    WeatherCondition.RAINY: ["water", "electric", "bug"],
    WeatherCondition.SNOW: ["ice", "steel"],
    WeatherCondition.WINDY: ["dragon", "flying", "psychic"],
    WeatherCondition.FOG: ["dark", "ghost"],
}

# Where an expedition's team came from. Stored on Expedition.team_source so the public
# feed can label a team as Generated (by our recommender), From Favorites (a saved favorite),
# or Custom (the trainer changed the members). The client sets it when the expedition is saved.
class TeamSource(models.TextChoices):
    GENERATED = "generated", "Generated"
    FAVORITE = "favorite", "Favorite"
    CUSTOM = "custom", "Custom"

# One planned (or completed) trip. Each row belongs to one user, happens at one time in one
# city, and may point at one Team. The serializer in serializers.py turns these rows to and
# from JSON, and the views in views.py create, read, update and delete them.
class Expedition(models.Model):
    # The trainer who owns this expedition; deleting the user deletes their expeditions.
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="expeditions")

    # The planned time, stored in UTC. The local time at the expedition is rebuilt from
    # timezone_name below when it needs to be shown.
    time = models.DateTimeField()

    # The place, as entered by the trainer: a city and its full state name (e.g. "Nashville",
    # "Tennessee"). These are the only location fields shown publicly (for example in the feed).
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=50)

    # The coordinates found by geocoding the city and state. They are used only to ask the
    # forecast API for weather and are never shown publicly.
    latitude = models.FloatField()
    longitude = models.FloatField()

    # The IANA timezone name of the location (e.g. "America/Chicago"), taken from the geocoder.
    # It lets us treat the trainer's planned time as local to the expedition's location.
    timezone_name = models.CharField(max_length=64)

    # The Pokémon GO weather condition at that time and place, filled in from the forecast.
    # Stays empty if the forecast could not be fetched.
    weather_condition = models.CharField(
        max_length=20,
        choices=WeatherCondition.choices,
        null=True,
        blank=True,
    )

    # The team chosen for this expedition, if any. If that Team is later deleted, the
    # expedition is kept and its team is simply cleared.
    team = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name="expeditions")

    # Where that team came from (see TeamSource above); empty when there is no team.
    team_source = models.CharField(
        max_length=20,
        choices=TeamSource.choices,
        null=True,
        blank=True,
    )

    # How an expedition is shown in the Django admin and when printed.
    def __str__(self):
        return f"Expedition: {self.user} in {self.city}, {self.state} at {self.time}"


# Keeps team and team_source in step when a Team is deleted. Deleting a Team makes Django
# clear Expedition.team (SET_NULL above) but it knows nothing about team_source, which would be
# left saying "favorite" for an expedition with no team. Django calls this function just before
# any Team is deleted (from a view, the admin, or because its user was deleted), and it clears
# team_source on every expedition that used that team.
@receiver(pre_delete, sender=Team)
def clear_team_source_when_team_deleted(sender, instance, **kwargs):
    Expedition.objects.filter(team=instance).update(team_source=None)
