from django.urls import path

from .views import ExpeditionsListCreate, ExpeditionDetail, ExpeditionFeed, ExpeditionRecommendations, ExpeditionWeatherRefresh

urlpatterns = [
    path("", ExpeditionsListCreate.as_view(), name="expedition-list-create"),
    # Public feed of the most recently completed expeditions (no login).
    path("feed/", ExpeditionFeed.as_view(), name="expedition-feed"),
    path("<int:pk>/", ExpeditionDetail.as_view(), name="expedition-detail"),
    # POST here asks for this expedition's weather to be fetched again.
    path("<int:pk>/weather/", ExpeditionWeatherRefresh.as_view(), name="expedition-weather-refresh"),
    # GET here returns the best favorite team and the best generated team for this expedition.
    path("<int:pk>/recommendations/", ExpeditionRecommendations.as_view(), name="expedition-recommendations"),
]