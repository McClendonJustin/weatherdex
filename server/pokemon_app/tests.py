from rest_framework.test import APIClient

from pokemon_app.models import Pokemon
from task_api.testing import APITestCase


# The public Pokémon search/list: paging, matching by id or name, and "no match" answers.
class PokemonListTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()

    def get(self, **params):
        return self.client.get("/api/v1/pokemon/", params)

    def test_blank_search_returns_the_first_page_of_the_pokedex(self):
        for params in ({}, {"search": ""}, {"search": "   "}):
            data = self.get(**params).json()
            self.assertEqual(data["count"], 151, params)
            self.assertEqual(len(data["results"]), 20)
            self.assertEqual(data["results"][0]["pokedex_id"], 1)

    def test_pages_and_the_last_page(self):
        self.assertEqual(self.get(page=2).json()["results"][0]["pokedex_id"], 21)
        last = self.get(page=8).json()
        self.assertEqual(len(last["results"]), 11)
        self.assertIsNone(last["next"])

    def test_a_page_past_the_end_is_404(self):
        self.assertEqual(self.get(page=999).status_code, 404)

    def test_search_by_name_is_partial_and_ignores_case(self):
        names = [p["name"] for p in self.get(search="PIKA").json()["results"]]
        self.assertEqual(names, ["Pikachu"])

    def test_digits_search_means_an_exact_pokedex_number(self):
        results = self.get(search="25").json()["results"]
        self.assertEqual([p["pokedex_id"] for p in results], [25])

    def test_names_with_punctuation_can_be_found(self):
        results = self.get(search="mr. mime").json()["results"]
        self.assertEqual([p["pokedex_id"] for p in results], [122])

    def test_no_match_is_200_with_a_message_and_suggestions(self):
        for term in ("pikchu", "9999"):
            response = self.get(search=term)
            self.assertEqual(response.status_code, 200, term)
            data = response.json()
            self.assertEqual(data["count"], 0)
            self.assertEqual(data["results"], [])
            self.assertTrue(data["message"])
            self.assertEqual(len(data["suggestions"]), 20)

    def test_summary_has_name_types_and_an_image_link(self):
        pikachu = self.get(search="pikachu").json()["results"][0]
        self.assertEqual(pikachu["types"], ["electric"])
        self.assertTrue(pikachu["image"].endswith("/detail/025.png"))


class PokemonDetailTests(APITestCase):
    def test_detail_has_description_genus_and_full_image(self):
        data = APIClient().get("/api/v1/pokemon/25/").json()
        self.assertEqual(data["name"], "Pikachu")
        self.assertTrue(data["description"])
        self.assertTrue(data["genus"])
        self.assertTrue(data["image_full"].endswith("/full/025.png"))

    def test_unknown_pokemon_is_404(self):
        self.assertEqual(APIClient().get("/api/v1/pokemon/9999/").status_code, 404)

    def test_the_pokemon_table_is_read_only_through_the_api(self):
        _, client = self.make_user("a@example.com", "Trainer1")
        before = Pokemon.objects.count()
        self.assertEqual(client.post("/api/v1/pokemon/", {"pokedex_id": 999, "name": "X"}, format="json").status_code, 405)
        self.assertEqual(client.delete("/api/v1/pokemon/25/").status_code, 405)
        self.assertEqual(Pokemon.objects.count(), before)
