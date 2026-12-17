from django.db.models.deletion import ProtectedError
from rest_framework.test import APIClient

from pokemon_app.models import Pokemon
from roster_app.models import Roster
from task_api.testing import APITestCase


# The trainer's own collection of Pokémon, each with a fast and a charged move type.
class RosterTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "Trainer1")
        self.other, self.other_client = self.make_user("b@example.com", "Trainer2")

    def add(self, pokedex_id=25, fast="electric", charged="fire"):
        return self.client.post(
            "/api/v1/roster/",
            {"pokedex_id": pokedex_id, "move_fast_type": fast, "move_charged_type": charged},
            format="json",
        )

    def test_add_a_pokemon_returns_its_summary(self):
        response = self.add()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["pokemon"]["name"], "Pikachu")

    def test_duplicates_are_allowed(self):
        self.assertEqual(self.add().status_code, 201)
        self.assertEqual(self.add(fast="water").status_code, 201)
        self.assertEqual(Roster.objects.filter(user=self.user, pokemon_id=25).count(), 2)

    def test_unknown_pokemon_and_invalid_move_type_are_400(self):
        self.assertEqual(self.add(pokedex_id=9999).status_code, 400)
        self.assertEqual(self.add(fast="banana").status_code, 400)

    def test_move_types_are_optional(self):
        response = self.client.post("/api/v1/roster/", {"pokedex_id": 4}, format="json")
        self.assertEqual(response.status_code, 201)

    def test_changing_the_species_is_refused_and_nothing_is_saved(self):
        entry_id = self.add().json()["id"]
        response = self.client.patch(
            f"/api/v1/roster/{entry_id}/", {"pokedex_id": 4, "move_fast_type": "water"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("pokedex_id", response.json())
        entry = Roster.objects.get(pk=entry_id)
        self.assertEqual(entry.pokemon_id, 25)
        self.assertEqual(entry.move_fast_type, "electric")

    def test_moves_can_change_without_sending_the_species(self):
        entry_id = self.add().json()["id"]
        response = self.client.patch(f"/api/v1/roster/{entry_id}/", {"move_fast_type": "water"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Roster.objects.get(pk=entry_id).move_fast_type, "water")

    def test_resending_the_same_species_is_accepted(self):
        entry_id = self.add().json()["id"]
        response = self.client.patch(
            f"/api/v1/roster/{entry_id}/", {"pokedex_id": 25, "move_fast_type": "water"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        entry = Roster.objects.get(pk=entry_id)
        self.assertEqual(entry.pokemon_id, 25)
        self.assertEqual(entry.move_fast_type, "water")

    def test_list_only_shows_my_entries(self):
        self.add()
        self.other_client.post("/api/v1/roster/", {"pokedex_id": 1}, format="json")
        data = self.client.get("/api/v1/roster/").json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["pokemon"]["name"], "Pikachu")

    def test_other_trainers_entries_are_404(self):
        theirs = self.add_roster(self.other, 25)
        self.assertEqual(self.client.get(f"/api/v1/roster/{theirs.id}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/roster/{theirs.id}/", {"move_fast_type": "fire"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/roster/{theirs.id}/").status_code, 404)
        self.assertTrue(Roster.objects.filter(pk=theirs.pk).exists())

    def test_delete_my_entry(self):
        entry_id = self.add().json()["id"]
        self.assertEqual(self.client.delete(f"/api/v1/roster/{entry_id}/").status_code, 204)
        self.assertFalse(Roster.objects.filter(pk=entry_id).exists())

    def test_login_is_required(self):
        self.assertEqual(APIClient().post("/api/v1/roster/", {"pokedex_id": 25}, format="json").status_code, 401)

    def test_a_pokemon_that_is_owned_cannot_be_deleted_from_the_table(self):
        self.add_roster(self.user, 25)
        with self.assertRaises(ProtectedError):
            Pokemon.objects.get(pk=25).delete()
