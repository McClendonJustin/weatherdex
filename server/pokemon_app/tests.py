from unittest import mock

import requests
from rest_framework.test import APIClient

from pokemon_app import pokeapi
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


def pokeapi_response(status=200, body=None, bad_json=False):
    response = mock.Mock()
    response.status_code = status
    if bad_json:
        response.json.side_effect = ValueError("not json")
    else:
        response.json.return_value = body if body is not None else {"height": 4, "weight": 60}
    return response


class PokemonStatsTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        patcher = mock.patch.object(pokeapi.requests, "get")
        self.get_mock = patcher.start()
        self.addCleanup(patcher.stop)
        self.get_mock.return_value = pokeapi_response()

    def stats(self, pk=25):
        return self.client.get(f"/api/v1/pokemon/{pk}/stats/")

    def test_height_and_weight_are_converted_to_metres_and_kilograms(self):
        response = self.stats()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"pokedex_id": 25, "height_m": 0.4, "weight_kg": 6.0})
        self.assertEqual(self.get_mock.call_args.args[0], "https://pokeapi.co/api/v2/pokemon/25/")
        self.assertEqual(self.get_mock.call_args.kwargs["timeout"], pokeapi.REQUEST_TIMEOUT_SECONDS)

    def test_a_decimal_weight_is_kept(self):
        self.get_mock.return_value = pokeapi_response(body={"height": 20, "weight": 1219})
        data = self.stats(150).json()
        self.assertEqual((data["height_m"], data["weight_kg"]), (2.0, 121.9))

    def test_the_second_request_comes_from_the_cache(self):
        self.stats()
        self.stats()
        self.assertEqual(self.get_mock.call_count, 1)
        self.assertEqual(self.stats().json()["height_m"], 0.4)

    def test_each_pokemon_is_cached_separately(self):
        self.stats(25)
        self.stats(26)
        self.assertEqual(self.get_mock.call_count, 2)

    def test_unknown_pokemon_is_404_without_calling_pokeapi(self):
        self.assertEqual(self.stats(9999).status_code, 404)
        self.get_mock.assert_not_called()

    def test_failures_are_503_with_a_reason_and_are_not_cached(self):
        cases = (
            (requests.Timeout(), "timeout"),
            (requests.ConnectionError(), "network"),
            (pokeapi_response(status=429), "rate_limited"),
            (pokeapi_response(status=500), "service_error"),
            (pokeapi_response(status=404), "not_found"),
            (pokeapi_response(bad_json=True), "service_error"),
            (pokeapi_response(body={"height": None, "weight": 60}), "service_error"),
            (pokeapi_response(body=["unexpected"]), "service_error"),
        )
        for outcome, reason in cases:
            self.get_mock.side_effect = [outcome]
            response = self.stats()
            self.assertEqual(response.status_code, 503, reason)
            self.assertEqual(response.json()["reason"], reason)
            self.assertTrue(response.json()["detail"])
        self.get_mock.side_effect = None
        self.assertEqual(self.stats().status_code, 200)

    def test_a_broken_cache_does_not_stop_the_request(self):
        with mock.patch.object(pokeapi.cache, "get", side_effect=ConnectionError("redis down")), \
             mock.patch.object(pokeapi.cache, "set", side_effect=ConnectionError("redis down")):
            response = self.stats()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["weight_kg"], 6.0)

    def test_no_login_is_needed_and_a_bad_token_is_ignored(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        self.assertEqual(self.stats().status_code, 200)

    def test_only_get_is_allowed(self):
        _, client = self.make_user("a@example.com", "Trainer1")
        self.assertEqual(client.post("/api/v1/pokemon/25/stats/").status_code, 405)
        self.assertEqual(client.delete("/api/v1/pokemon/25/stats/").status_code, 405)
