# Architecture overview

A one-page map of Weatherdex: what the parts are, how they talk to each other, and why a few key
choices were made. Start here, then follow the links for depth.

| Document | What it covers |
|---|---|
| [`README.md`](../README.md) | What the app does, how to run it locally, how to deploy it |
| **This file** | The big picture |
| [`AUTHENTICATION.md`](AUTHENTICATION.md) | Sign-in, tokens, ownership, and what they touch |
| [`TESTING.md`](TESTING.md) | What is tested and how to run it |
| [`server/README.md`](../server/README.md) | The Django apps, data model and request path |
| [`server/API.md`](../server/API.md) | Every endpoint |
| [`server/EXTERNAL_SERVICES.md`](../server/EXTERNAL_SERVICES.md) | Open-Meteo, PokéAPI and the Redis cache |
| [`client/README.md`](../client/README.md) | The React app |

## System diagram

```mermaid
flowchart LR
    U([Browser]) -->|HTTPS| N[Nginx]
    N -->|static files and index.html| R[Built React app]
    N -->|/api and /admin| G[Gunicorn + Django REST Framework]
    G --> P[(PostgreSQL)]
    G --> C[(Redis cache)]
    G -->|geocoding, forecast| OM[Open-Meteo]
    G -->|height, weight, evolutions| PA[PokéAPI]
    U -.->|artwork images| PC[assets.pokemon.com]
```

This is the production layout. In development there is no Nginx: Vite serves the React app on port
5173 and forwards any `/api` request to Django on port 8000, and Django runs under `runserver`.

## Who talks to whom

| From | To | Why | Notes |
|---|---|---|---|
| Browser | Nginx | Everything | Production only; HTTPS, with HTTP redirected |
| Nginx | Django (Gunicorn) | `/api/...` and `/admin/...` | Adds `X-Forwarded-Proto`; applies rate limits |
| React | Django | All data | One axios instance, base `/api`, sends `Authorization: Token <key>` |
| Django | PostgreSQL | Users, tokens, roster, teams, expeditions, the Pokémon table | The only permanent store |
| Django | Redis | Remembering answers from outside APIs | Optional: without it, calls go straight to the outside service |
| Django | Open-Meteo | City coordinates and the hourly forecast | No API key |
| Django | PokéAPI | A Pokémon's height, weight and evolution family | No API key |
| Browser | assets.pokemon.com | Pokémon artwork | Loaded directly by the browser; nothing stored here |

## The deployable pieces

Production runs as Docker containers from `server/docker-compose.prod.yml`:

| Container | Image / build | Role |
|---|---|---|
| `nginx` | Built from `server/nginx/Dockerfile`, which also compiles `client/` | Public entry point (ports 80 and 443) |
| `backend` | `server/Dockerfile` | Gunicorn (3 workers) running Django; `entrypoint.sh` runs `migrate` and `collectstatic` first |
| `db` | `postgres:17-alpine` | Data, kept in the `pgdata` volume |
| `redis` | `redis:8-alpine` | Cache only: nothing saved to disk, capped at 128 MB, least-recently-used entries dropped first |
| `certbot-renew` | `certbot/certbot` | Renews the Let's Encrypt certificate |

Only Nginx publishes ports. The database, Redis and backend are reachable only from the other
containers. Development (`server/docker-compose.yml`) runs `db`, `redis` and `backend`, with the
database also published on `127.0.0.1:5433` for a database viewer.

## Key design choices and why

| Choice | Reason |
|---|---|
| **Token authentication for the API** | Django REST Framework's built-in token authentication is the only authentication class. The token travels in a header rather than a cookie, so API calls need no CSRF handling. The admin site keeps Django's normal session login. Trade-offs, including that tokens never expire, are in [`AUTHENTICATION.md`](AUTHENTICATION.md). |
| **Secure by default** | `IsAuthenticated` is the default permission for every endpoint; public endpoints must opt out explicitly. |
| **Ownership enforced in queries** | Views look records up with `user=request.user`, so another trainer's id is a 404, not a 403. |
| **Pokémon stored in our database; height, weight and evolutions fetched live** | Search, the roster and the recommender need names and types without a network call, so those are copied once. Height, weight and evolutions are only displayed, so they are fetched when needed and cached. |
| **Pokémon loaded from a fixture** | `import_pokemon` fills a development database from PokéAPI; the result is exported to `pokemon_app/fixtures/pokemon.json`, and `loaddata pokemon` loads that file anywhere else without touching the network. |
| **Cache only external calls** | Redis holds geocoding, forecast and PokéAPI answers. The app's own data is always read live from PostgreSQL, so nothing can go stale. The cache failing never breaks a request. |
| **Recommender is pure Python** | `expeditions_app/recommender.py` takes plain dicts and does no database access, so the scoring can be tested without a database. |
| **Times stored in UTC, shown in local time** | An expedition stores UTC plus the place's timezone name; the API converts to the place's local time on output. |
| **Failures are explicit** | An outside service being down gives a 503 with a plain-language message; a past expedition being edited gives a 409. See [`server/API.md`](../server/API.md). |
| **Nginx rate limits** | Login/register, expedition creation and the live PokéAPI lookups each have a per-IP limit in production. |

## Request path, end to end

Example: the signed-in user opens an expedition at `/expeditions/5`.

1. React Router matches the route; `RequireAuth` confirms there is a user.
2. The page calls `useGet('/v1/expeditions/5/')`, which uses the shared axios instance and adds the token header.
3. Nginx (or Vite's proxy in development) forwards `GET /api/v1/expeditions/5/` to Django.
4. `task_api/urls.py` hands it to `expeditions_app/urls.py`, which routes it to `ExpeditionDetail`.
5. `TokenAuthentication` finds the token in PostgreSQL and sets `request.user`.
6. The view loads the expedition with `pk=5` and `user=request.user` (404 if it isn't theirs).
7. `ExpeditionSerializer` turns it into JSON, converting the time to the place's local time.
8. The page renders the result. Refreshing weather or recommendations are separate requests that may use Redis and the outside services.
