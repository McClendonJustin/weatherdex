# Testing

What is tested, how to run it, and what is not covered.

## Summary

| Layer | Automated tests | How |
|---|---|---|
| **Backend (Django)** | **141 tests across 6 apps**, all passing at the time of writing (run on 2026-12-23: `Ran 141 tests in 27.785s`, `OK`) | Django's test runner |
| **Front end (React)** | **None.** There is no Vitest, Jest, Testing Library or Cypress in the project | Checked with the linter (`oxlint`) and a production build, plus the on-request browser QA agent described below |

## Running the backend tests

From `server/`, with the development stack running (`docker compose up -d`):

```bash
docker compose exec -T backend python manage.py test            # all 141
docker compose exec -T backend python manage.py test teams_app  # one app
```

The tests need no setup of their own:

- **A temporary database.** Django creates a separate test database and destroys it afterwards, so your real data is never touched. Each test also runs in a transaction that is rolled back.
- **The Pokémon fixture.** Tests load `pokemon_app/fixtures/pokemon.json` (the first 151 Pokémon) so roster entries have real species to point at.
- **An in-memory cache.** Redis is swapped for a throwaway in-memory cache and cleared before every test, so tests never use Redis.
- **No internet.** The geocoder, forecast and PokéAPI calls are replaced with fixed answers (`requests.get` is replaced in the weather and PokéAPI tests), so results don't depend on the outside services.
- **Quiet logs.** Logging is silenced during tests; the app logs warnings on purpose when a lookup fails, and many tests trigger that deliberately.

The shared building blocks (the `APITestCase` base class, a helper that creates a user with a logged-in client) are in `server/task_api/testing.py`.

## What the backend tests cover

| App | Tests | Test classes and what they check |
|---|---|---|
| `expeditions_app` | 54 | **Recommender rules** (scoring, best favorite, best generated, team-complete rule; no database), **weather code mapping** (WMO code and wind to one of seven conditions), **Open-Meteo calls** (geocoding by state, one retry on temporary errors, failure reasons, cache hits and misses, a failing cache), **creating and changing expeditions** (geocoding, 7-day window, time zones, weather failure, ownership), **recommendations** endpoint, the public **feed**, and the `seed_demo` command |
| `pokemon_app` | 32 | **Search** (paging, by number or name, no-match suggestions), **detail**, **stats** and **evolutions** (PokéAPI failures give 503, caching, unknown Pokémon give 404 without calling PokéAPI) |
| `users_app` | 23 | **Register and login** (by email or trainer name, weak passwords, case-insensitive uniqueness, logout), **profile updates** (password and name change, token rotation, atomic failure), **account deletion** (password required, cascade, staff refused), and **access rules** (private endpoints give 401, public endpoints stay public even with a bad token, responses are always JSON) |
| `teams_app` | 14 | Creating teams, adding and removing members, the 6-member limit, slot swapping, foreign roster ids and other trainers' teams |
| `roster_app` | 12 | Roster create, read, update, delete; a Pokémon can't be changed on an existing entry; other trainers' entries give 404 |
| `task_api` | 6 | Settings: HTTPS-related settings switch on when `DEBUG` is anything other than exactly `True` |

Cross-cutting behaviors tested: authentication required on private routes, ownership (another trainer's record is a 404, and a foreign id in a request body looks exactly like a missing one), validation errors, status codes (400, 401, 404, 409, 503), and graceful handling of outside-service and cache failures.

## What is not covered

Stated plainly:

- **No automated front-end tests.** React components, routing, the auth context and the data hooks have no unit or end-to-end tests.
- **No browser-driven test suite is committed.** The project includes a Claude Code `qa-agent` (`.claude/agents/qa-agent.md`) that drives a browser through the Playwright MCP server to check pages and layouts. It runs on request and leaves no repeatable test files in the repository.
- **Nginx and Docker are not tested automatically.** The rate limits, HTTPS redirect and production Compose stack were checked by running them, not by a test suite.
- **The live outside services are never called by tests**, so a change in Open-Meteo's or PokéAPI's real responses would not be caught by the suite.

## Front-end checks

From `client/`:

```bash
npm run lint    # oxlint
npm run build   # a production build; fails on import and syntax errors
```
