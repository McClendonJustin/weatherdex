from django.test.utils import CaptureQueriesContext
from django.db import connection
from rest_framework.test import APIClient

from task_api.testing import APITestCase
from teams_app.models import Team


# Saving teams (in one call or member by member), the 6-member rule, and slot swapping.
class TeamTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "Trainer1")
        self.other, _ = self.make_user("b@example.com", "Trainer2")
        # 7 Pokémon owned by this trainer, plus one owned by someone else.
        self.entries = [self.add_roster(self.user, pid, "water", "water") for pid in (7, 25, 1, 4, 6, 133, 150)]
        self.foreign = self.add_roster(self.other, 25)

    def body(self, entries, **extra):
        return {
            "team_name": "Rainy",
            "is_favorite": False,
            "members": [{"roster": e.id, "slot": i} for i, e in enumerate(entries, start=1)],
            **extra,
        }

    def test_save_a_full_team_in_one_call(self):
        response = self.client.post("/api/v1/teams/", self.body(self.entries[:6]), format="json")
        data = response.json()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(data["members"]), 6)
        self.assertTrue(data["complete"])
        self.assertEqual(data["members"][1]["pokemon"]["name"], "Pikachu")

    def test_invalid_teams_are_refused_and_nothing_is_saved(self):
        cases = {
            "someone else's roster entry": self.body(self.entries[:2] + [self.foreign]),
            "same roster entry twice": {"team_name": "x", "members": [
                {"roster": self.entries[0].id, "slot": 1}, {"roster": self.entries[0].id, "slot": 2}]},
            "same slot twice": {"team_name": "x", "members": [
                {"roster": self.entries[0].id, "slot": 1}, {"roster": self.entries[1].id, "slot": 1}]},
            "slot 0": {"team_name": "x", "members": [{"roster": self.entries[0].id, "slot": 0}]},
            "slot 7": {"team_name": "x", "members": [{"roster": self.entries[0].id, "slot": 7}]},
            "seven members": {"team_name": "x", "members": [
                {"roster": e.id, "slot": (i % 6) + 1} for i, e in enumerate(self.entries)]},
            "unknown roster id": {"team_name": "x", "members": [{"roster": 999999, "slot": 1}]},
        }
        for label, payload in cases.items():
            response = self.client.post("/api/v1/teams/", payload, format="json")
            self.assertEqual(response.status_code, 400, label)
        self.assertEqual(Team.objects.count(), 0)

    def test_a_foreign_roster_id_looks_exactly_like_one_that_does_not_exist(self):
        team = self.make_team(self.user, [])
        for pk in (self.foreign.id, 999999):
            expected = f'Invalid pk "{pk}" - object does not exist.'
            added = self.client.post(f"/api/v1/teams/{team.id}/members/", {"roster": pk, "slot": 1}, format="json")
            self.assertEqual(added.status_code, 400)
            self.assertEqual(added.json(), {"roster": [expected]})
            created = self.client.post("/api/v1/teams/", {"team_name": "x", "members": [{"roster": pk, "slot": 1}]}, format="json")
            self.assertEqual(created.status_code, 400)
            self.assertEqual(created.json(), {"members": {"0": {"roster": [expected]}}})
        self.assertEqual(team.members.count(), 0)
        self.assertEqual(Team.objects.count(), 1)

    def test_the_roster_field_accepts_nothing_without_a_logged_in_request(self):
        from django.contrib.auth.models import AnonymousUser
        from rest_framework.test import APIRequestFactory
        from teams_app.serializers import TeamMemberSerializer
        anonymous = APIRequestFactory().post("/")
        anonymous.user = AnonymousUser()
        for context in ({}, {"request": anonymous}):
            serializer = TeamMemberSerializer(data={"roster": self.entries[0].id, "slot": 1}, context=context)
            self.assertFalse(serializer.is_valid())
            self.assertIn("roster", serializer.errors)

    def test_a_seventh_member_cannot_be_added_even_with_a_free_looking_slot(self):
        team = self.make_team(self.user, self.entries[:6])
        for slot in (1, 6, 7):
            response = self.client.post(f"/api/v1/teams/{team.id}/members/", {"roster": self.entries[6].id, "slot": slot}, format="json")
            self.assertEqual(response.status_code, 400)
        self.assertEqual(team.members.count(), 6)

    def test_a_trainer_can_still_use_their_own_roster_ids(self):
        team = self.make_team(self.user, [])
        added = self.client.post(f"/api/v1/teams/{team.id}/members/", {"roster": self.entries[0].id, "slot": 1}, format="json")
        self.assertEqual(added.status_code, 201)
        created = self.client.post("/api/v1/teams/", self.body(self.entries[1:3]), format="json")
        self.assertEqual(created.status_code, 201)

    def test_a_team_without_members_is_allowed_but_not_complete(self):
        response = self.client.post("/api/v1/teams/", {"team_name": "Bare", "is_favorite": True}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["members"], [])
        self.assertFalse(response.json()["complete"])

    def test_members_endpoint_refuses_a_seventh_member_and_a_bad_slot(self):
        team = self.make_team(self.user, self.entries[:6])
        response = self.client.post(f"/api/v1/teams/{team.id}/members/", {"roster": self.entries[6].id, "slot": 3}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("at most 6", response.json()["detail"])
        small = self.make_team(self.user, [])
        response = self.client.post(f"/api/v1/teams/{small.id}/members/", {"roster": self.entries[0].id, "slot": 9}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_swap_two_slots(self):
        team = self.make_team(self.user, self.entries[:3])
        response = self.client.post(f"/api/v1/teams/{team.id}/swap/", {"slot_a": 1, "slot_b": 3}, format="json")
        self.assertEqual(response.status_code, 200)
        slots = {m.roster_id: m.slot for m in team.members.all()}
        self.assertEqual(slots[self.entries[0].id], 3)
        self.assertEqual(slots[self.entries[2].id], 1)

    def test_patch_can_rename_and_favorite_but_not_replace_members(self):
        team = self.make_team(self.user, self.entries[:2])
        response = self.client.patch(f"/api/v1/teams/{team.id}/", {"team_name": "Renamed", "is_favorite": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["team_name"], "Renamed")
        refused = self.client.patch(f"/api/v1/teams/{team.id}/", {"members": []}, format="json")
        self.assertEqual(refused.status_code, 400)
        self.assertIn("can't be changed here", str(refused.json()))

    def test_complete_follows_the_roster_size(self):
        # Owning exactly 3 Pokémon: a 3-member team is complete until a 4th Pokémon is added.
        user, client = self.make_user("c@example.com", "Trainer3")
        entries = [self.add_roster(user, pid) for pid in (1, 4, 7)]
        team = client.post("/api/v1/teams/", self.body(entries), format="json").json()
        self.assertTrue(team["complete"])
        self.add_roster(user, 25)
        self.assertFalse(client.get(f"/api/v1/teams/{team['id']}/").json()["complete"])

    def test_other_trainers_teams_are_404(self):
        theirs = self.make_team(self.other, [self.foreign])
        self.assertEqual(self.client.get(f"/api/v1/teams/{theirs.id}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/teams/{theirs.id}/").status_code, 404)

    def test_the_team_list_does_not_run_a_query_per_team(self):
        for n in range(4):
            self.make_team(self.user, self.entries[:3], name=f"T{n}")
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get("/api/v1/teams/").status_code, 200)
        self.assertLessEqual(len(queries), 8)

    def test_login_is_required(self):
        self.assertEqual(APIClient().post("/api/v1/teams/", {}, format="json").status_code, 401)
