from django.urls import path

from .views import RosterCollection, RosterDetail

urlpatterns = [
    path("", RosterCollection.as_view(), name="roster-collection"),
    path("<int:pk>/", RosterDetail.as_view(), name="roster-detail"),
]
