# PokéPlanner backend

The REST API behind PokéPlanner, an app for Pokémon GO players. A trainer keeps a **roster** of
Pokémon, builds **teams** of up to six, and plans an **expedition** to a US city. The app checks
the weather there at that time, works out which move types the weather boosts, and recommends the
team that benefits most.

The React front end (not built yet) lives in `../client`.

## What it's made of

| Piece | Used for |
|---|---|
| Django 6.1 + Django REST Framework | The API. Token authentication. |
| PostgreSQL 17 | All app data. |
| Redis 8 | Caches weather lookups. Optional: if Redis is down the API still works, just slower. |
| Open-Meteo | Geocoding (city to coordinates) and the hourly forecast. No API key needed. |
| PokeAPI | One-time source for the Pokémon data (names, types, descriptions). Not called while the app runs. |
| Gunicorn + Nginx | Production web server and front door. |
| Docker Compose | Runs all of the above. |

## How the app works

- **Accounts.** A trainer registers with an email, a trainer name and a password, and logs in with
  either the email or the trainer name. Email can't be changed later; trainer name and password can.
- **Pokémon table.** All 1,025 Pokémon live in the database (loaded once, see below). Pokémon
  images are not stored: the API returns links to Pokémon.com's image files.
- **Roster.** Each entry is one Pokémon the trainer owns, with a *fast* and a *charged* move type.
  The same species can be added more than once with different moves.
- **Teams.** Up to 6 roster entries in slots 1 to 6, optionally marked as favorites. A team is
  **complete** when it has 6 members, or every Pokémon the trainer owns if they own fewer than 6.
- **Expeditions.** A city, a state, and a local time between now and 7 days ahead. The API finds
  the city, converts the local time to UTC, fetches the forecast, and stores one weather condition.
  An expedition can only use a complete team.
- **Feed.** A public list of the 5 most recent *completed* expeditions (city and state only, never
  coordinates, never upcoming ones).

### Weather

Open-Meteo's weather code and wind speed become one condition, checked in this order, with the
move types it boosts:

| Condition | When | Boosted move types |
|---|---|---|
| Snow | snow codes | ice, steel |
| Rainy | drizzle, rain, showers, thunderstorm | water, electric, bug |
| Fog | fog codes | dark, ghost |
| Windy | wind 27 km/h or more | dragon, flying, psychic |
| Cloudy | overcast | fairy, fighting, poison |
| Partly Cloudy | mainly clear or partly cloudy | normal, rock |
| Clear | clear sky | fire, grass, ground |

### Recommendations

`GET /api/v1/expeditions/<id>/recommendations/` returns up to two candidate teams, never null.
Nothing is saved; the trainer chooses one and saves it through the teams endpoints.

- **Score.** Each team member scores 0 to 2: one point for each of its two move types that the
  weather boosts. A team's score is the sum (maximum 12).
- **Favorite candidate.** The best-scoring *complete* favorite team (ties go to the lower team id).
  If none are complete, the best-scoring incomplete favorite is returned with a notice. With no
  favorites it returns an empty candidate with the notice "You have no favorite teams yet."
- **Generated candidate.** The best-scoring roster entry of each species first, then the next best
  entries (duplicates) only if needed to reach 6. With fewer than 6 Pokémon owned it returns a
  partial team with a notice.
- It answers 409 if the expedition has no weather yet ("Refresh the weather first") and 403 for a
  past expedition.

## Running it for development

You need Docker and Docker Compose. Run everything from this `server/` folder.

1. Create your settings file and fill in every value (see the table below):
   ```
   cp .env.example .env
   ```
   `.env` holds secrets and is never committed or copied into the Docker image.
2. Start the stack:
   ```
   docker compose up -d --build
   ```
   The API is at http://localhost:8000. The database is available to local tools on
   `127.0.0.1:5433` only. The source folder is mounted, so code changes reload automatically.
3. Create the tables (development doesn't do this for you):
   ```
   docker compose exec backend python manage.py migrate
   ```
4. Load the Pokémon (see the next section), then optionally create an admin login:
   ```
   docker compose exec backend python manage.py createsuperuser
   ```
   The admin site is at http://localhost:8000/admin/.

### Environment variables

| Variable | Meaning |
|---|---|
| `SECRET_KEY` | Django's secret key: a long random string. The app refuses to start without it. |
| `DEBUG` | Debug mode is on only when this is exactly `True`. Keep it `False` anywhere public. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database name, user and password. The database container is created with them and the backend connects with them. |
| `DB_HOST`, `DB_PORT` | Where the backend finds the database. Inside Docker: `db` and `5432`. |
| `REDIS_URL` | Where the backend finds Redis, e.g. `redis://redis:6379/1`. If unset, a simple in-process cache is used instead. |
| `ALLOWED_HOSTS` | Comma-separated host names the server answers to (your domain or server IP). Anything else gets a 400. |
| `CORS_ALLOWED_ORIGINS` | Comma-separated addresses the front end is served from. Defaults to the Vite dev server, `http://localhost:5173`. |

## Loading the data

The Pokémon table starts empty and is reference data, loaded once:

```
docker compose exec backend python manage.py loaddata pokemon
docker compose exec backend python manage.py import_pokemon
```

- `loaddata pokemon` loads the first 151 from a fixture in the repo (instant, no internet needed).
- `import_pokemon` fetches the rest (up to #1025) from PokeAPI. It takes a few minutes, skips
  Pokémon already stored, and can simply be run again if it's interrupted or something fails.
  `--limit N` imports only the first N.

### Demo data

`seed_demo` creates four demo trainers with rosters, teams and eight completed expeditions, so the
public feed has something to show. Run it after the Pokémon are loaded. Running it again replaces
the demo data rather than duplicating it.

```
docker compose exec backend python manage.py seed_demo
```

**To remove the demo data later:** `python manage.py seed_demo --clear`. It deletes only accounts
with an `@seed.invalid` email address, and everything they own. Real accounts are never touched.
The demo accounts have no usable password, so nobody can log in as them.

## Running the tests

```
docker compose exec backend python manage.py test
```

The tests cover accounts and permissions, the roster, teams, the recommender, the weather mapping,
expedition rules, the feed and the demo command. They use a separate temporary database and an
in-memory cache, and the weather services are replaced with fixed answers, so they never touch your
data, Redis or the internet. Add an app name to run only that app, e.g. `... manage.py test teams_app`.

## Running it in production

`docker-compose.prod.yml` is the production version. Differences from development: only Nginx is
reachable from outside (port 80); the database, Redis and Gunicorn publish no ports; the source
folder is not mounted (so `.env` can't be read through the app); `DEBUG` is forced off; and every
service restarts on its own after a crash or a reboot.

```
docker compose -f docker-compose.prod.yml up -d --build
```

When the backend container starts, `entrypoint.sh` applies any new migrations, gathers the admin's
static files, and starts Gunicorn (3 workers). Then load the data as above, adding
`-f docker-compose.prod.yml` to each command. Nginx's settings are in `nginx/default.conf`.

The deployment steps for AWS are in `../utilities/aws-checklist.md`.

Not done yet: **HTTPS**. Until it's added, passwords and tokens travel unencrypted, so don't
use real passwords on a public server before then. Once it is on, set `ALLOWED_HOSTS` and
`CORS_ALLOWED_ORIGINS` to the https addresses.

## API reference

Base address: `http://localhost:8000` in development, port 80 in production. All requests and
responses are JSON. Send the token from login or register as `Authorization: Token <token>`.
A request without a valid token to a protected route gets **401**. Trainers only ever see and
change their own roster, teams and expeditions: someone else's id gives a **404**.

### Accounts

| Method and path | Auth | What it does |
|---|---|---|
| `POST /api/auth/register/` | none | Body: `email`, `trainer_name`, `password`, `password_confirm`. Returns `token` and `user` (201). |
| `POST /api/auth/login/` | none | Body: `username` (trainer name or email) and `password`. Returns `token` and `user`. A wrong login is 401. |
| `POST /api/auth/logout/` | token | Deletes the token (204). |
| `GET /api/auth/me/` | token | The current trainer, including their roster and teams. |
| `PATCH /api/auth/me/` | token | Change `trainer_name`, and/or change the password by sending both `current_password` and `new_password`. All or nothing. |
| `DELETE /api/auth/me/` | token | Permanently deletes the account and everything it owns. Body: `password`. Staff accounts are refused (use the admin). 204. |

Trainer names are 5 or more characters (letters, numbers, `-`, `_`) and unique ignoring case.
Passwords must pass Django's checks (not too common, not all digits, not too similar to the email,
at least 8 characters).

### Pokémon (public)

| Method and path | What it does |
|---|---|
| `GET /api/v1/pokemon/` | 20 per page (`?page=2`). `?search=` matches a Pokédex number exactly if it's all digits, otherwise part of a name (ignoring case). A blank search returns the first page. A search with no match is still 200, with `count` 0, empty `results`, a `message`, and the first 20 Pokémon as `suggestions`. A page past the end is 404. |
| `GET /api/v1/pokemon/<pokedex_id>/` | One Pokémon with its genus, description and a large image link. 404 if unknown. |

Each Pokémon summary has `pokedex_id`, `name`, `types` and `image`.

### Roster

| Method and path | What it does |
|---|---|
| `GET /api/v1/roster/` | The trainer's roster. |
| `POST /api/v1/roster/` | Add a Pokémon: `pokedex_id`, and optionally `move_fast_type` and `move_charged_type`. |
| `GET`, `PATCH`, `DELETE /api/v1/roster/<id>/` | Read, change the move types of, or remove one entry. The species can't be changed (remove and re-add). |

Move types are the 18 lowercase types: normal, fire, water, electric, grass, ice, fighting, poison,
ground, flying, psychic, bug, rock, ghost, dragon, dark, steel, fairy.

### Teams

| Method and path | What it does |
|---|---|
| `GET /api/v1/teams/` | The trainer's teams. Favorites first. Each includes its `members` and a live `complete` flag. |
| `POST /api/v1/teams/` | Create a team: `team_name`, `is_favorite`, and optionally `members` (a list of `{roster, slot}`), saved together in one step or not at all. |
| `GET`, `PATCH`, `DELETE /api/v1/teams/<id>/` | Read, rename/favorite, or delete a team. `members` can't be changed with PATCH. |
| `POST /api/v1/teams/<id>/members/` | Add one member: `roster`, `slot`. At most 6 members, slots 1 to 6, from the trainer's own roster. |
| `DELETE /api/v1/teams/<id>/members/<member_id>/` | Remove one member. |
| `POST /api/v1/teams/<id>/swap/` | Swap two slots: `slot_a`, `slot_b`. |

### Expeditions

| Method and path | What it does |
|---|---|
| `GET /api/v1/expeditions/` | `upcoming` (soonest first) and `past`: the trainer's most recent ones, filled up to 5 total with the upcoming ones counting first. |
| `POST /api/v1/expeditions/` | Create one: `city`, `state` (full US state name), `time` (local to the city, like `2026-12-20T14:00:00`, no UTC offset), and optionally `team` and `team_source` (`generated`, `favorite` or `custom`). Unknown place: 400. Geocoder down: 503 and nothing saved. Forecast down: saved with no weather; `weather_status` explains why. |
| `GET`, `PATCH`, `DELETE /api/v1/expeditions/<id>/` | Read, change or delete. Changing the time or place re-fetches the weather. Past expeditions can only be read or deleted (403 otherwise). |
| `POST /api/v1/expeditions/<id>/weather/` | Re-fetch the weather for an upcoming expedition (503 if it still can't be fetched). |
| `GET /api/v1/expeditions/<id>/recommendations/` | The candidate teams described above. |
| `GET /api/v1/expeditions/feed/` | Public. The 5 most recent completed expeditions. Not cached, so a deleted expedition disappears at once. |

## Caching

Open-Meteo answers are cached in Redis under the prefix `pokeplanner`: a found city for 30 days
(a city that wasn't found is never cached), and an hourly forecast for 30 minutes. A cached
lookup takes about 15 ms instead of about 900 ms. If Redis fails, the API logs a warning, skips the
cache for 30 seconds, and goes straight to Open-Meteo, so requests keep working.

## Project layout

```
server/
  task_api/        Django project: settings, root URLs, shared test helpers (testing.py)
  users_app/       Accounts, login, token, delete profile
  pokemon_app/     The Pokémon table, public search, the import command and the 151-Pokémon fixture
  roster_app/      A trainer's owned Pokémon with their move types
  teams_app/       Teams, members and slots
  expeditions_app/ Expeditions, weather lookups (weather.py), recommender (recommender.py),
                   feed, and the seed_demo command
  nginx/           Nginx settings for production
  entrypoint.sh    Production start-up: migrate, collectstatic, Gunicorn
  docker-compose.yml        Development stack
  docker-compose.prod.yml   Production stack
```

## Security notes

- Secrets live only in `.env`, which is git-ignored and excluded from the Docker image.
- Production sets `DEBUG` off, publishes only port 80, and gives the database a password.
- Not in place yet: HTTPS (see above), and limits on repeated login attempts. Registration is open
  to anyone.
- Tokens don't expire. Logging out deletes the token.
- Names the public sees (trainer names, team names) are plain user-entered text. The front end must
  show them as text, never as HTML.
