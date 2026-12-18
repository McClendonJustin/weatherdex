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


def species_body(chain_id):
    return {"evolution_chain": {"url": f"https://pokeapi.co/api/v2/evolution-chain/{chain_id}/"}}


def node(pokedex_id, *children):
    return {
        "species": {"name": f"p{pokedex_id}", "url": f"https://pokeapi.co/api/v2/pokemon-species/{pokedex_id}/"},
        "evolves_to": list(children),
    }


BULBASAUR_CHAIN = {"id": 1, "chain": node(1, node(2, node(3)))}
EEVEE_CHAIN = {"id": 67, "chain": node(133, node(134), node(135), node(136))}
TWO_BRANCH_CHAIN = {"id": 10, "chain": node(1, node(2, node(3)), node(4, node(5)))}
SINGLE_CHAIN = {"id": 99, "chain": node(144)}


class PokemonEvolutionTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.chains = {1: BULBASAUR_CHAIN, 2: BULBASAUR_CHAIN, 3: BULBASAUR_CHAIN, 133: EEVEE_CHAIN, 144: SINGLE_CHAIN}
        patcher = mock.patch.object(pokeapi.requests, "get", side_effect=self.fake_pokeapi)
        self.get_mock = patcher.start()
        self.addCleanup(patcher.stop)

    def fake_pokeapi(self, url, timeout=None):
        kind, number = url.rstrip("/").rsplit("/", 2)[-2:]
        number = int(number)
        if kind == "pokemon-species":
            return pokeapi_response(body=species_body(self.chains[number]["id"]))
        return pokeapi_response(body=next(c for c in self.chains.values() if c["id"] == number))

    def evolutions(self, pk=1):
        return self.client.get(f"/api/v1/pokemon/{pk}/evolutions/")

    def test_a_straight_line_comes_back_in_order_with_names_and_images(self):
        response = self.evolutions()
        self.assertEqual(response.status_code, 200)
        evolutions = response.json()["evolutions"]
        self.assertEqual([e["pokedex_id"] for e in evolutions], [1, 2, 3])
        self.assertEqual([e["depth"] for e in evolutions], [0, 1, 2])
        self.assertEqual(evolutions[0]["name"], Pokemon.objects.get(pk=1).name)
        self.assertEqual(evolutions[0]["image"], Pokemon.objects.get(pk=1).image_detail_url)

    def test_every_member_of_a_family_gets_the_same_answer(self):
        self.assertEqual(self.evolutions(1).json(), self.evolutions(3).json())

    def test_a_branching_family_lists_each_branch_after_the_one_before_it(self):
        self.chains[133] = EEVEE_CHAIN
        evolutions = self.evolutions(133).json()["evolutions"]
        self.assertEqual([(e["pokedex_id"], e["depth"]) for e in evolutions], [(133, 0), (134, 1), (135, 1), (136, 1)])

    def test_two_branches_are_walked_one_whole_branch_at_a_time(self):
        self.chains[1] = TWO_BRANCH_CHAIN
        evolutions = self.evolutions(1).json()["evolutions"]
        self.assertEqual([(e["pokedex_id"], e["depth"]) for e in evolutions], [(1, 0), (2, 1), (3, 2), (4, 1), (5, 2)])

    def test_a_pokemon_that_does_not_evolve_gets_an_empty_list(self):
        self.assertEqual(self.evolutions(144).json(), {"evolutions": []})

    def test_members_missing_from_our_table_are_left_out(self):
        self.chains[1] = {"id": 1, "chain": node(1, node(2, node(9999)))}
        evolutions = self.evolutions(1).json()["evolutions"]
        self.assertEqual([e["pokedex_id"] for e in evolutions], [1, 2])

    def test_a_family_is_fetched_once_and_then_every_member_is_served_from_the_cache(self):
        self.evolutions(1)
        self.assertEqual(self.get_mock.call_count, 2)
        self.evolutions(1)
        self.assertEqual(self.get_mock.call_count, 2)
        self.evolutions(2)
        self.assertEqual(self.get_mock.call_count, 2)
        self.evolutions(3)
        self.assertEqual(self.get_mock.call_count, 2)

    def test_unknown_pokemon_is_404_without_calling_pokeapi(self):
        self.assertEqual(self.evolutions(9999).status_code, 404)
        self.get_mock.assert_not_called()

    def test_failures_are_503_with_a_reason_and_are_not_cached(self):
        cases = (
            (requests.Timeout(), "timeout"),
            (requests.ConnectionError(), "network"),
            (pokeapi_response(status=429), "rate_limited"),
            (pokeapi_response(status=500), "service_error"),
            (pokeapi_response(status=404), "not_found"),
            (pokeapi_response(bad_json=True), "service_error"),
            (pokeapi_response(body=["unexpected"]), "service_error"),
            (pokeapi_response(body={"evolution_chain": {"url": "https://pokeapi.co/api/v2/evolution-chain/oops/"}}), "service_error"),
        )
        for outcome, reason in cases:
            self.get_mock.side_effect = [outcome]
            response = self.evolutions()
            self.assertEqual(response.status_code, 503, reason)
            self.assertEqual(response.json()["reason"], reason)
            self.assertTrue(response.json()["detail"])
        self.get_mock.side_effect = self.fake_pokeapi
        self.assertEqual(self.evolutions().status_code, 200)

    def test_a_chain_in_an_unexpected_shape_is_a_503(self):
        self.chains[1] = {"id": 1, "chain": {"species": {}}}
        response = self.evolutions()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["reason"], "service_error")

    def test_a_broken_cache_does_not_stop_the_request(self):
        with mock.patch.object(pokeapi.cache, "get", side_effect=ConnectionError("redis down")), \
             mock.patch.object(pokeapi.cache, "set", side_effect=ConnectionError("redis down")):
            response = self.evolutions()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["evolutions"]), 3)

    def test_no_login_is_needed_and_only_get_is_allowed(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        self.assertEqual(self.evolutions().status_code, 200)
        _, client = self.make_user("a@example.com", "Trainer1")
        self.assertEqual(client.post("/api/v1/pokemon/1/evolutions/").status_code, 405)
