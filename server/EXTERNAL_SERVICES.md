# External services and caching

Everything Weatherdex calls outside its own containers, what for, what is cached in Redis and for how
long, and what happens when something is down. Part of the [server docs](README.md); the big picture
is in the [architecture overview](../docs/ARCHITECTURE.md).

**None of these services needs an API key**, so there are no third-party secrets to store. All calls are
made by Django with the Python `requests` library, never by the browser (except artwork, below).

## The services

| Service | Used for | Code | Called |
|---|---|---|---|
| **Open-Meteo Geocoding** (`geocoding-api.open-meteo.com`) | Turning a city and state into coordinates and a timezone | `expeditions_app/weather.py` (`geocode_location`) | When an expedition is created, or its city or state changes |
| **Open-Meteo Forecast** (`api.open-meteo.com`) | The hourly forecast for those coordinates | `expeditions_app/weather.py` (`resolve_weather_condition`) | When an expedition is created, its time or place changes, or weather is refreshed |
| **PokéAPI** (`pokeapi.co`), live | A Pokémon's height, weight and evolution family | `pokemon_app/pokeapi.py` | When a Pokémon page asks for `stats/` or `evolutions/` |
| **PokéAPI**, once | Name, types, category and description of every Pokémon, copied into our database | `pokemon_app/management/commands/import_pokemon.py` | Only when you run `import_pokemon` |
| **assets.pokemon.com** | Official artwork | None on the server | The browser loads the image URLs directly; the server only builds the URL from the Pokédex number |

The split: **store what the app searches and filters on** (names and types are in PostgreSQL, so search,
the roster and the recommender work without a network), and **fetch live what it only displays** (height,
weight, evolutions).

## What Redis caches

Redis holds only answers from outside services. The app's own data (users, roster, teams, expeditions,
the Pokémon table) is always read directly from PostgreSQL, so it can never be stale. The feed is not cached.

| What | Key | Lifetime | Why that long |
|---|---|---|---|
| A city's coordinates and timezone | `geocode:<city>\|<state>` (lowercase, spaces become `_`) | 30 days | Places don't move |
| The hourly forecast for a place | `forecast:<lat>:<lon>` (rounded to 2 decimals, about 1 km) | 30 minutes | Forecasts go stale quickly. One entry serves every time at that place |
| A Pokémon's height and weight | `pokeapi:pokemon:<id>` | 7 days | They never change; PokéAPI asks callers to cache |
| Which evolution chain a Pokémon belongs to | `pokeapi:chain-of:<id>` | 30 days | Evolutions almost never change. Filled for the whole family at once |
| An evolution family | `pokeapi:evolutions:<chain id>` | 30 days | One entry shared by the whole family |

Django adds the prefix `weatherdex:1:` to every key (for example `weatherdex:1:pokeapi:pokemon:25`).
Changing `KEY_PREFIX` in `settings.py` starts a fresh cache, and the old entries expire on their own.

Rules that apply to every cached call:

- **Failures are never cached**, so the next request tries again.
- **"City not found" is never cached.**
- **An empty or unusable forecast is not cached.**

## Redis configuration

- **Development and production** (`docker-compose.yml`, `docker-compose.prod.yml`): `redis:8-alpine` with `--save ""`, `--appendonly no` (nothing is written to disk; a restart means an empty cache), `--maxmemory 128mb` and `--maxmemory-policy allkeys-lru` (when full, the least recently used entries go first).
- **No published ports.** Only the other containers can reach it.
- **Connection:** `REDIS_URL` (the Compose files default it to `redis://redis:6379/1`). Socket connect and read timeouts are 1 second, so a missing or slow Redis fails fast.
- **Without `REDIS_URL`**, such as running outside Docker, Django falls back to a per-process in-memory cache so the app still works. It isn't shared between Gunicorn workers.
- **Tests** replace the cache with an in-memory one, so they never touch Redis.

## When things go wrong

| Failure | What happens |
|---|---|
| **Redis down or slow** | The app keeps working. Reads count as cache misses and writes are skipped. Both modules log a warning and never raise. `weather.py` also switches the cache off for 30 seconds after a failure, per server process (a "circuit breaker"), so requests don't each wait for a connection to fail. |
| **Geocoder unreachable** (creating or moving an expedition) | **503** with a plain-language message, and nothing is saved (there are no coordinates or timezone without it) |
| **Place not found** | **400** on the `city` field |
| **Forecast unreachable** (creating an expedition) | The expedition **is saved** without weather and the response's `weather_status` explains why; the trainer can refresh later with `POST expeditions/<id>/weather/` |
| **Forecast unreachable** (changing time or place) | The change is saved and the old weather is cleared, so a stale forecast isn't attached to the new time or place |
| **Forecast unreachable** (refresh) | 503, nothing changes |
| **No forecast for that time** | The same handling, with reason `no_forecast_data` (the nearest hourly entry must be within 90 minutes of the planned time) |
| **PokéAPI down** (Pokémon page) | `stats/` and `evolutions/` answer **503** with `{"detail", "reason"}`. The page still shows everything from our own database; only the height and weight line and the evolution pictures are missing |
| **PokéAPI says the Pokémon doesn't exist** | Same 503 handling with reason `not_found` |

Failure reasons are short codes (`timeout`, `network`, `rate_limited`, `service_error`, `our_error`,
plus `no_forecast_data` for weather and `not_found` for PokéAPI), each with a message safe to show to a
trainer. Technical details such as status codes are written only to the server log.

### Timeouts and retries

| | Timeout per attempt | Retries |
|---|---|---|
| Open-Meteo (geocoder and forecast) | 5 seconds | One retry after a 0.5 second pause, for timeouts, connection errors, HTTP 429, HTTP 5xx and unreadable JSON. Other 4xx answers are not retried |
| PokéAPI (live lookups) | 5 seconds | None. The page shows "unavailable" and the visitor can reload |
| PokéAPI (`import_pokemon`) | 10 seconds | One retry on temporary failures, with a short pause between Pokémon |

## How weather becomes a condition

`resolve_weather_condition` takes the hourly forecast (`weather_code` and `wind_speed_10m`, in UTC, 8 days
ahead), picks the hour closest to the planned time, and maps it to one of seven Pokémon GO conditions in
this priority order: **Snow, Rainy, Fog, Windy, Cloudy, Partly Cloudy, Clear**. Windy means wind of at
least 27 km/h, and an unrecognized weather code is logged and reported as `our_error`.

## Rate limits on our side (production)

Nginx limits how often one IP address can trigger these outside calls, so this server can't be used to
hammer them: creating an expedition or refreshing weather about 30 a minute, and the live PokéAPI
lookups about 120 a minute (burst of 40). Beyond that the answer is `429`. The limits are defined in
`nginx/default.conf` and do not apply in development.
