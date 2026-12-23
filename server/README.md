# Server (Django API)

The backend for Weatherdex: a Django 6 project using Django REST Framework, PostgreSQL and Redis. It
holds the accounts, the Pokémon table, rosters, teams and expeditions, calls the weather and Pokémon
services, and answers the React app with JSON.

New here? Read the [architecture overview](../docs/ARCHITECTURE.md) first. To run the stack, see
the [root README](../README.md#run-it-locally). Related documents:

- [`API.md`](API.md): every endpoint
- [`EXTERNAL_SERVICES.md`](EXTERNAL_SERVICES.md): Open-Meteo, PokéAPI and the Redis cache
- [`../docs/AUTHENTICATION.md`](../docs/AUTHENTICATION.md): the sign-in flow
- [`../docs/TESTING.md`](../docs/TESTING.md): the 141 backend tests

## Layout

```
server/
├── task_api/            Project package (the folder keeps this name): settings, root URLs,
│                        shared field class, shared test helpers
├── users_app/           Accounts: register, login, logout, profile
├── pokemon_app/         The Pokémon table, public search, live PokéAPI lookups, import command
├── roster_app/          The Pokémon a trainer owns, with move types
├── teams_app/           Teams, their members and slots
├── expeditions_app/     Expeditions, weather lookup, the recommender, the public feed
├── nginx/               Production web server (Dockerfile and default.conf)
├── Dockerfile           Backend image (production start by default)
├── entrypoint.sh        Production start: migrate, collectstatic, then Gunicorn
├── docker-compose.yml       Development stack: db, redis, backend (runserver)
├── docker-compose.prod.yml  Production stack: adds Nginx and Certbot, runs Gunicorn
└── requirements.txt     Python dependencies, pinned
```

Each app follows the same pattern: `models.py` (tables), `serializers.py` (JSON in and out, and
validation), `views.py` (the endpoints), `urls.py` (routes), `tests.py`.

## The apps and how they depend on each other

```mermaid
flowchart TD
    users_app --> roster_app
    pokemon_app --> roster_app
    roster_app --> teams_app
    users_app --> teams_app
    teams_app --> expeditions_app
    users_app --> expeditions_app
    expeditions_app -. recommender rules .-> teams_app
```

An arrow means "is imported by". `roster_app` needs both a user and a Pokémon. `teams_app` and
`expeditions_app` each use a few functions from the other: the team-size rule lives in
`expeditions_app/recommender.py` and is used by the team serializer, while an expedition points at a
`Team`. Also, `users_app/serializers.py` embeds the roster and team serializers, so the user
payload returned at sign-in carries the trainer's roster and teams.

| App | Owns | Public or private |
|---|---|---|
| `users_app` | `User` (email login, optional unique trainer name) and auth tokens | Register and login are public; the rest needs a token |
| `pokemon_app` | `Pokemon` (1,025 species, read-only reference data), `PokemonType` | All public |
| `roster_app` | `Roster` (one row per Pokémon a trainer owns, with fast and charged move types) | Private |
| `teams_app` | `Team`, `TeamMember` (a roster entry in a numbered slot) | Private |
| `expeditions_app` | `Expedition`, `WeatherCondition`, `TeamSource`, weather and recommender logic | Private, except the feed |

## Data model

```mermaid
erDiagram
    USER ||--o{ ROSTER : owns
    USER ||--o{ TEAM : owns
    USER ||--o{ EXPEDITION : owns
    POKEMON ||--o{ ROSTER : "is a"
    ROSTER ||--o{ TEAM_MEMBER : "appears as"
    TEAM ||--o{ TEAM_MEMBER : has
    TEAM ||--o{ EXPEDITION : "used on"

    USER {
        string email UK
        string trainer_name UK "nullable, unique ignoring case"
        bool is_staff
    }
    POKEMON {
        int pokedex_id PK
        string name
        string type_primary
        string type_secondary "nullable"
    }
    ROSTER {
        string move_fast_type "nullable"
        string move_charged_type "nullable"
    }
    TEAM {
        string team_name
        bool is_favorite
    }
    TEAM_MEMBER {
        int slot
    }
    EXPEDITION {
        datetime time "stored in UTC"
        string city
        string state
        float latitude
        float longitude
        string timezone_name
        string weather_condition "nullable"
        string team_source "nullable"
    }
```

Rules the database itself enforces (in `models.py`):

- A user's `email` is unique; `trainer_name` is unique **ignoring letter case** (a constraint on `Lower(trainer_name)`).
- A `TeamMember` has a unique pair (`team`, `roster`), so a roster entry can't be on a team twice, and a unique pair (`team`, `slot`), so a slot holds one Pokémon.
- Deleting a **user** cascades to their roster, teams, team members, expeditions and token.
- Deleting a **team** cascades to its members, but expeditions that used it are **kept**: `Expedition.team` is set to empty, and a signal (`clear_team_source_when_team_deleted`) also clears `team_source` so the two stay in step.
- A `Pokemon` that appears on any roster can't be deleted (`on_delete=PROTECT`).
- Duplicates are allowed in a roster (a trainer can own two of the same species).

Rules the serializers and views add: a team holds at most 6 members (slots 1 to 6); an expedition's
team must belong to the same trainer and be *complete* (6 members, or every Pokémon the trainer owns
if fewer than 6); an expedition time can't be in the past or more than 7 days ahead; past
expeditions can be read or deleted but not changed.

## How a request is handled

1. `task_api/urls.py` mounts each app under `/api/v1/` (`auth/` routes from `users_app`, then `pokemon/`, `roster/`, `teams/`, `expeditions/`).
2. The app's `urls.py` picks a class-based view (`APIView`).
3. DRF authenticates (`TokenAuthentication`) and checks permissions (`IsAuthenticated` by default).
4. The view loads data **filtered to `request.user`**, so another trainer's record is a 404.
5. A serializer validates input and builds the JSON response.
6. Errors come back as `{"detail": "..."}` or `{"field": ["message"]}`; see [`API.md`](API.md).

Responses are always JSON; the browsable API page is turned off (`DEFAULT_RENDERER_CLASSES`).

## Management commands

| Command | What it does |
|---|---|
| `python manage.py import_pokemon [--limit N]` | Fills the `Pokemon` table from PokéAPI over the network. Skips Pokémon already stored, so it can be re-run after a failure. Slow (it pauses between requests). |
| `python manage.py loaddata pokemon` | Loads the committed fixture `pokemon_app/fixtures/pokemon.json` (151 Pokémon, #1 to #151) with no network. |
| `python manage.py seed_demo` / `seed_demo --clear` | Creates demo trainers (emails ending `@seed.invalid`) with rosters, teams and completed expeditions so the home feed has content, or removes them again. |

The fixture holds the first 151 Pokémon. The rest (#152 to #1025) come from running `import_pokemon`.
In Docker, prefix commands with `docker compose exec backend`.

## Configuration

Everything comes from environment variables in `server/.env` (template: `.env.example`): `SECRET_KEY`,
`DEBUG`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_HOST`, `DB_PORT`, `REDIS_URL`,
`ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`. The full table is in the
[root README](../README.md#environment-variables). Two behaviors worth knowing:

- The app **refuses to start without `SECRET_KEY`**.
- **HTTPS settings turn on whenever `DEBUG` is not exactly `True`** (secure cookies, HSTS, trusting Nginx's `X-Forwarded-Proto`). The production Compose file forces `DEBUG` off.

## Running and testing

```bash
docker compose up -d --build                            # development stack
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py loaddata pokemon
docker compose exec -T backend python manage.py test    # 141 tests
```

Dependencies are pinned in `requirements.txt`: Django 6.1.4, Django REST Framework 3.18.3,
django-cors-headers, psycopg 3, redis, requests and Gunicorn.
