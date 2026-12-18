from rest_framework.relations import PrimaryKeyRelatedField


# A relation field (a field that takes another record's id, like a roster entry or a team) that only
# accepts records owned by the trainer making the request. Another trainer's id is treated exactly
# like an id that doesn't exist, so the error message can't be used to find out which ids exist.
# Used by TeamMemberSerializer (teams_app/serializers.py) for `roster` and by ExpeditionSerializer
# (expeditions_app/serializers.py) for `team`. The model behind the queryset needs a `user` column.
# The serializer must be given context={"request": request}; without a request, or with an anonymous
# one (not logged in), nothing is accepted.
class OwnedPrimaryKeyRelatedField(PrimaryKeyRelatedField):
    def get_queryset(self):
        queryset = super().get_queryset()
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return queryset.none()
        return queryset.filter(user=request.user)
