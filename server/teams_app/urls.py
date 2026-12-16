from django.urls import path

from .views import TeamDetail, TeamListCreate, TeamMemberAdd, TeamMemberRemove, TeamSlotSwap

urlpatterns = [
    path("", TeamListCreate.as_view(), name="team-list-create"),
    path("<int:pk>/", TeamDetail.as_view(), name="team-detail"),
    path("<int:pk>/members/", TeamMemberAdd.as_view(), name="team-member-add"),
    path("<int:pk>/members/<int:member_pk>/", TeamMemberRemove.as_view(), name="team-member-remove"),
    path("<int:pk>/swap/", TeamSlotSwap.as_view(), name="team-slot-swap"),
]