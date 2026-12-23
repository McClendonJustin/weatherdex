# Weatherdex

Weatherdex helps Pokémon GO players decide which Pokémon to bring on an outing. You keep a **roster**
of the Pokémon you own, group them into **teams** of up to six, and plan an **expedition**: a US city
plus a date and time up to seven days away. Weatherdex looks up the forecast for that place and time,
works out which Pokémon move types that weather boosts in Pokémon GO, and recommends the team that
gets the most out of it.

It exists because Pokémon GO boosts different move types in different weather, and working out your
best team by hand for every outing is tedious. This is a personal project for Code Platoon's software
engineering program.

- **Live site:** https://weatherdex.duckdns.org
- **Video presentation:** https://drive.google.com/file/d/1ksRrvly_3wdGY7mg68bVgFYuE5XtLgYS/view?usp=drive_link

## Documentation

This README covers what the app does, how to run it and how to deploy it. The rest of the
documentation goes deeper:

| Document | What it covers |
|---|---|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | The big picture: system diagram, what talks to what, design choices |
| [`docs/AUTHENTICATION.md`](docs/AUTHENTICATION.md) | The sign-in flow, tokens, ownership rules, what it touches, and its known limits |
| [`docs/TESTING.md`](docs/TESTING.md) | The 141 backend tests, how to run them, and what isn't covered |
| [`server/README.md`](server/README.md) | The Django apps, data model and how a request is handled |
| [`server/API.md`](server/API.md) | Every endpoint with request and response shapes |
| [`server/EXTERNAL_SERVICES.md`](server/EXTERNAL_SERVICES.md) | Open-Meteo, PokéAPI, the Redis cache and what happens when they fail |
| [`client/README.md`](client/README.md) | The React app: routes, data hooks and browser state |

## What you can do

**Without an account**
- Search the whole Pokédex (all 1,025 Pokémon) by name or number.
- Open a Pokémon to see its category, types, description, artwork, height and weight, and its evolution family (click any picture to jump to it).
- See the home page feed: the five most recently completed expeditions from all trainers (city and
  state only).

**With an account** (register with an email, a trainer name and a password; log in with either)
- Keep a **roster**: add Pokémon (duplicates are allowed), choose a fast and a charged move type for
  each, change the moves later, or remove one.
- Build **teams** of up to 6 roster Pokémon, rename them, mark favorites, add or remove members, or
  delete a team.
- Plan **expeditions**: pick a US city and state and a local time. The app fetches the weather,
  shows which types it boosts, and recommends your best favorite team and a generated team. Choose
  one, or pick your own.
- Edit your **profile**: change your trainer name or password, or delete your account and everything
  it owns.

## External APIs

Weatherdex uses two third-party APIs. **Neither needs an API key**, so there are no API secrets to
store. Django calls both from the server with the Python `requests` library, and Redis remembers the
answers.

| API | What it does in this app | Cached in Redis |
|---|---|---|
| **Open-Meteo Geocoding** (open-meteo.com) | Turns "Nashville, Tennessee" into coordinates and a timezone when you create or edit an expedition. | A found city for 30 days (a city that wasn't found is never cached). |
| **Open-Meteo Forecast** (open-meteo.com) | Gives the hourly forecast for those coordinates. The app turns the weather code and wind speed at your expedition time into one Pokémon GO weather condition. | 30 minutes. |
| **PokéAPI** (pokeapi.co) | Two jobs. **Once, at setup:** the `import_pokemon` command copies every Pokémon's name, types, category and description into our PostgreSQL database (so search and recommendations don't need the internet). **Live, on every Pokémon page:** `GET /api/v1/pokemon/<id>/stats/` asks PokéAPI for the Pokémon's height and weight, and `GET /api/v1/pokemon/<id>/evolutions/` asks it for the Pokémon's evolution family. | Height and weight for 7 days; evolution families for 30 days. |

The idea behind the split: store what the app searches and filters on, and fetch live what it only
displays. The Pokémon artwork is not an API. The browser loads each picture straight from
Pokémon.com's image files, and none are stored here.

If Redis is down, the app still works: it logs a warning and asks the outside services directly. If
PokéAPI is down, only the height and weight line and the evolution pictures on a Pokémon page are missing.

## How the pieces fit together

| Piece | Its job in Weatherdex |
|---|---|
| **React 19** and **Vite** | The web pages you see. Vite builds the site and runs the development server. |
| **Tailwind CSS** | Styling. |
| **axios** | Sends requests from the React pages to the API and attaches your login token. |
| **Django 6** and **Django REST Framework** | The API: accounts, roster, teams, expeditions, recommendations. Replies are JSON. |
| **PostgreSQL 17** | The database: users, rosters, teams, expeditions and the 1,025 Pokémon. |
| **psycopg 3** | The driver that lets Django talk to PostgreSQL. |
| **Redis 8** | A fast memory (a "cache") for answers from Open-Meteo and PokéAPI, so repeated lookups take milliseconds instead of a network trip. |
| **requests** | The Python library Django uses to call the outside APIs. |
| **Gunicorn** | Runs Django in production. Django's own development server isn't safe for real traffic. |
| **Nginx** | Production's public front door: handles HTTPS (and redirects plain HTTP to it), serves the built React site, forwards `/api` and `/admin` to Django, and limits how fast login and similar requests can be repeated. |
| **Certbot** and **Let's Encrypt** | Production only: Let's Encrypt issues the free HTTPS certificate, and Certbot fetches it and renews it automatically before it expires. |
| **Docker Compose** | Starts all of the above together, each in its own container. |

**What happens when you open an expedition.** The React page asks the API (`GET /api/v1/expeditions/5/`)
with your token. In development, Vite forwards the request to Django; in production, Nginx does.
Django checks the token, reads the expedition from PostgreSQL, and sends back JSON. When Django needs
weather it asks Redis first, and only goes to Open-Meteo if Redis doesn't have it.

**How weather becomes a recommendation.** The forecast is turned into one of seven conditions. Each
boosts some move types:

| Condition | Boosted move types |
|---|---|
| Clear | fire, grass, ground |
| Partly Cloudy | normal, rock |
| Cloudy | fairy, fighting, poison |
| Rainy | water, electric, bug |
| Snow | ice, steel |
| Windy | dragon, flying, psychic |
| Fog | dark, ghost |

Each roster Pokémon scores 0 to 2: one point for each of its two move types (fast and charged) that
the weather boosts. A team's score is the sum of its members (at most 12). The app suggests your best
*complete* favorite team and a *generated* team built from your whole roster. A team is complete
with 6 members, or with every Pokémon you own if you own fewer than 6.

## Folder layout

```
weatherdex/
├── client/                    # The React app. Open this to change what users see.
│   └── src/
│       ├── pages/             # One file per screen (Home, Roster, Teams, Expeditions, Profile, ...)
│       ├── components/        # Reusable pieces (tiles, badges, dialogs, recommendation cards)
│       ├── auth/              # Who is logged in, shared across the app
│       ├── api/client.js      # The axios setup: base address /api and the login token
│       ├── hooks/             # Small helpers for loading data and running actions
│       └── lib/               # Formatting and lookup helpers
├── server/                    # The Django API and everything Docker needs. Run Docker commands here.
│   ├── task_api/              # Django project: settings.py, root urls.py, shared test helpers
│   ├── users_app/             # Accounts: register, login, logout, profile
│   ├── pokemon_app/           # The Pokémon table, search, PokéAPI import and the live stats and evolutions calls
│   ├── roster_app/            # The Pokémon a trainer owns, with move types
│   ├── teams_app/             # Teams, members and slots
│   ├── expeditions_app/       # Expeditions, weather lookups, the recommender, the public feed
│   ├── nginx/                 # Production web server: Dockerfile and default.conf
│   ├── docker-compose.yml     # Development stack: database, Redis, Django
│   ├── docker-compose.prod.yml# Production stack: adds Nginx and the built React site
│   ├── entrypoint.sh          # Production start-up: migrate, collect static files, run Gunicorn
│   └── .env.example           # Template for your secrets file (copy it to .env)
├── .claude/                   # Claude Code setup (see "Claude Code setup" below)
├── .mcp.json                  # Claude Code MCP server setup
└── README.md
```

## Run it locally

This runs the database, Redis and the API in Docker, and the React site on your computer.

**You need:**
- **Docker** with Docker Compose v2. Check with `docker compose version`.
- **Node.js 24** and npm, for the React development server. Node 24 is the version the production
  build uses.
- **Git**, and `openssl` (or any other way to make a long random string).

You do not need Python or PostgreSQL installed. They run inside Docker.

### 1. The API (terminal 1)

```bash
git clone https://github.com/McClendonJustin/weatherdex.git
cd weatherdex/server
cp .env.example .env
```

Open the new `server/.env` and fill in the blanks (see [Environment variables](#environment-variables)).
At minimum:
- `SECRET_KEY`: make one with `openssl rand -hex 32` and paste the result in.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: choose any values.
- `DEBUG=True` is handy locally, because it makes the Django admin site look styled. Never use it on
  a public server.

Leave the other lines as they are. `.env` holds secrets, is ignored by git and is never copied into
the Docker image.

Start everything. The first run downloads and builds images, so it takes a few minutes:

```bash
docker compose up -d --build
```

Check that it's running. You should see `db` marked healthy and `redis` and `backend` running:

```bash
docker compose ps
```

The development stack doesn't create the tables for you. Create them, then load the Pokémon:

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py loaddata pokemon
```

- `migrate` builds the database tables (a "migration" is a saved set of table changes). Success
  ends with lines like `Applying users_app.0001_initial... OK`.
- `loaddata pokemon` loads the first 151 Pokémon from a file in the repo. It's instant and needs no
  internet.

Optional extras:

```bash
# Load the other Pokémon (#152 to #1025) from PokéAPI. Takes a few minutes; safe to re-run if interrupted.
docker compose exec backend python manage.py import_pokemon

# Create four demo trainers and eight completed expeditions, so the home page feed has something to show.
docker compose exec backend python manage.py seed_demo

# Create a login for the Django admin site at http://localhost:8000/admin/
docker compose exec backend python manage.py createsuperuser
```

Check the API: open http://localhost:8000/api/v1/pokemon/ or run
`curl http://localhost:8000/api/v1/pokemon/`. You should get JSON starting with `{"count":151,`
(or `1025` after `import_pokemon`).

### 2. The React site (terminal 2)

```bash
cd weatherdex/client
npm install
npm run dev
```

Open http://localhost:5173. Vite forwards every request that starts with `/api` to Django on port
8000, so the browser only ever talks to one address. Register an account from "Sign in / Sign up"
and you're in. To point the front end at a different backend, set `VITE_PROXY_TARGET` before
`npm run dev`.

### Stopping

```bash
docker compose down        # stops the containers and keeps your data
docker compose down -v     # also DELETES the database (use it to start over)
```

## Environment variables

All settings come from `server/.env`. The template is [`server/.env.example`](server/.env.example),
which lists every variable with no real values. Django reads exactly these:

| Variable | What it's for |
|---|---|
| `SECRET_KEY` | Django's secret key: a long random string used to sign things. The app refuses to start without it. Wrap it in single quotes if it contains `$` or `#`. |
| `DEBUG` | Debug mode is on only when this is exactly `True`. Keep it `False` (or empty) on any public server. The production Compose file forces it off regardless. |
| `POSTGRES_DB` | Name of the database. |
| `POSTGRES_USER` | Database user name. |
| `POSTGRES_PASSWORD` | Database password. |
| `DB_HOST` | Where Django finds the database. Inside Docker this is the service name, `db`. |
| `DB_PORT` | The database port inside Docker, `5432`. |
| `REDIS_URL` | Where Django finds Redis, for example `redis://redis:6379/1`. Optional: without it the app uses a simple in-memory cache. |
| `ALLOWED_HOSTS` | Comma-separated host names the server answers to. Defaults to `localhost,127.0.0.1`. On a real server, add your domain or server address. |
| `CORS_ALLOWED_ORIGINS` | Comma-separated addresses a browser page may call the API from when the page is served from a *different* address than the API (this is called CORS). Defaults to the Vite server, `http://localhost:5173`. Normally you never touch it: both the Vite proxy and production Nginx keep the site and the API on one address. |

The database container reads `POSTGRES_*` only the first time it creates its data. If you change them
later, run `docker compose down -v` to start the database fresh (this deletes local data).

## Common commands

Run Docker commands from `server/`, and npm commands from `client/`.

| Task | Command |
|---|---|
| Start the API stack | `docker compose up -d --build` |
| Watch the API's log | `docker compose logs -f backend` |
| Run all backend tests (141) | `docker compose exec -T backend python manage.py test` |
| Run one app's tests | `docker compose exec -T backend python manage.py test teams_app` |
| Apply new migrations | `docker compose exec backend python manage.py migrate` |
| Create migrations after changing a model | `docker compose exec backend python manage.py makemigrations` |
| Remove the demo trainers later | `docker compose exec backend python manage.py seed_demo --clear` |
| Lint the front end | `npm run lint` (in `client/`) |
| Build the front end | `npm run build` (in `client/`; output goes to `client/dist`) |

The backend tests use a separate temporary database and an in-memory cache, and replace the outside
APIs with fixed answers, so they never touch your data, Redis or the internet.

## The API at a glance

Every path starts with `/api/v1/`. Requests and replies are JSON. Protected routes need the token
from login or register, sent as `Authorization: Token <token>`. Trainers only ever see and change
their own roster, teams and expeditions: someone else's id gives a 404.

| Area | Method and path | What it does |
|---|---|---|
| **Accounts** | `POST auth/register/` | Create an account. Returns a token and the user (201). |
| | `POST auth/login/` | Log in with trainer name or email. Returns a token. |
| | `POST auth/logout/` | Delete your token (204). |
| | `GET`, `PATCH`, `DELETE auth/me/` | Read your profile, change your name or password, or delete your account. |
| **Pokémon** (public) | `GET pokemon/?search=&page=` | Search, 20 per page. |
| | `GET pokemon/<id>/` | One Pokémon's details. |
| | `GET pokemon/<id>/stats/` | Height and weight, fetched live from PokéAPI. |
| | `GET pokemon/<id>/evolutions/` | The evolution family in drawing order (empty if it doesn't evolve), fetched live from PokéAPI. |
| **Roster** | `GET`, `POST roster/` | List your roster, add a Pokémon. |
| | `GET`, `PATCH`, `DELETE roster/<id>/` | Read, change the move types of, or remove an entry. |
| **Teams** | `GET`, `POST teams/` | List your teams, create one. |
| | `GET`, `PATCH`, `DELETE teams/<id>/` | Read, rename or favorite, or delete a team. |
| | `POST teams/<id>/members/` | Add a roster Pokémon to a slot. |
| | `DELETE teams/<id>/members/<member_id>/` | Remove a member. |
| | `POST teams/<id>/swap/` | Swap two slots (available in the API; the website has no swap control yet). |
| **Expeditions** | `GET`, `POST expeditions/` | List yours (upcoming and past), create one. |
| | `GET`, `PATCH`, `DELETE expeditions/<id>/` | Read, change or delete one. |
| | `POST expeditions/<id>/weather/` | Fetch the weather again. |
| | `GET expeditions/<id>/recommendations/` | Your best favorite and generated teams for that weather. |
| | `GET expeditions/feed/` (public) | The five most recently completed expeditions. |

A few choices worth knowing about:
- **Status codes.** 200 and 201 for success, 204 for deletes, 400 for bad input, 401 when not logged
  in, 404 for missing or not-yours, **409** when the request makes sense but the record's state
  blocks it (changing a past expedition, or asking for recommendations before weather exists),
  **429** when you repeat a request too fast, and **503** when an outside weather or Pokémon service
  is down. Errors look like `{"detail": "..."}`; form problems look like `{"field": ["message"]}`.
- **Updates use `PATCH` only** (send just the fields you want to change). There is no `PUT`.
- **List shapes differ on purpose.** The Pokémon list is paginated (`count`, `next`, `previous`,
  `results`) because the catalog is large. Your roster and teams are short personal lists, so they
  come back as plain arrays, and expeditions come back as `{upcoming, past}`.
- **`pokemon` and `roster` are used as collective nouns** in the URLs, so there is no `pokemons`.
- **A roster entry's Pokémon can't be changed.** Delete the entry and add the one you want.

## Deployment

The production stack is `server/docker-compose.prod.yml`. Compared with development: only Nginx is
reachable from outside (ports 80 and 443); the database, Redis and Gunicorn publish no ports; the
source folder isn't mounted; `DEBUG` is forced off; and every service restarts after a crash or
reboot. Nginx serves the built React site and forwards `/api` and `/admin` to Django, so the site and
API share one address. Port 80 only redirects to HTTPS on port 443.

### What you need before the first deploy
- An AWS EC2 server (Ubuntu) with Docker and Docker Compose installed.
- An **Elastic IP** (a fixed public address) attached to the server, so the address survives restarts.
- A free **DuckDNS** name (here `weatherdex.duckdns.org`) pointing at that Elastic IP. Check it with
  `nslookup weatherdex.duckdns.org`.
- The server's security group open for **80** and **443** from anywhere, and SSH (22) from your own
  address only.

### First deploy
```bash
git clone https://github.com/McClendonJustin/weatherdex.git
cd weatherdex/server
cp .env.example .env          # then fill it in with NEW secrets generated on the server
```

In the server's `.env`, set `ALLOWED_HOSTS` to include your domain, for example
`ALLOWED_HOSTS=localhost,127.0.0.1,weatherdex.duckdns.org`. Make fresh secrets there; never copy the
ones from your development `.env`. Then get the HTTPS certificate. Nginx can't start without one,
and Certbot needs Nginx running to prove you own the domain, so the first time you start Nginx with a
throwaway placeholder certificate and then swap in the real one:

```bash
# 1. Make a placeholder certificate so Nginx can start
docker compose -f docker-compose.prod.yml run --rm --entrypoint sh certbot -c \
  'mkdir -p /etc/letsencrypt/live/weatherdex && openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
   -keyout /etc/letsencrypt/live/weatherdex/privkey.pem \
   -out /etc/letsencrypt/live/weatherdex/fullchain.pem -subj "/CN=localhost"'

# 2. Start everything
docker compose -f docker-compose.prod.yml up -d --build

# 3. Remove the placeholder, then ask Let's Encrypt for the real certificate.
#    (Add --staging for a practice run first: it makes a fake certificate and uses up no real limits.)
docker compose -f docker-compose.prod.yml run --rm --entrypoint sh certbot -c 'rm -rf /etc/letsencrypt/live/weatherdex'
docker compose -f docker-compose.prod.yml run --rm certbot certonly \
  --webroot -w /var/www/certbot -d weatherdex.duckdns.org \
  --email YOUR_EMAIL --agree-tos --no-eff-email --cert-name weatherdex

# 4. Make Nginx load the real certificate, then load the Pokémon
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload
docker compose -f docker-compose.prod.yml exec backend python manage.py loaddata pokemon
docker compose -f docker-compose.prod.yml exec backend python manage.py import_pokemon
```

Replace `YOUR_EMAIL` with your own address; Let's Encrypt only uses it for expiry warnings. If you
used `--staging`, run the `certonly` command again without it and add `--force-renewal`.

### Certificate renewal
Let's Encrypt certificates last 90 days. The `certbot-renew` container checks twice a day and renews
once fewer than 30 days remain, and Nginx reloads itself every 6 hours to pick up the new files, so
nothing needs doing by hand. To check:
- `docker compose -f docker-compose.prod.yml run --rm certbot certificates` shows the expiry date.
- `docker compose -f docker-compose.prod.yml run --rm certbot renew --dry-run` tests renewal end to
  end without changing anything.
- Don't delete the `letsencrypt` Docker volume; it holds the certificate and the renewal settings.

### Everyday notes
- The container's start-up script applies migrations and gathers the admin's static files by itself,
  so there is no separate `migrate` step in production.
- To update: `git pull`, then `docker compose -f docker-compose.prod.yml up -d --build`. The Nginx
  settings and the React build are baked into the Nginx image, so a rebuild is what puts a front-end
  change live. If you change `.env`, also run
  `docker compose -f docker-compose.prod.yml up -d --force-recreate backend` so Django rereads it.
- Quick health check: `curl https://weatherdex.duckdns.org/api/v1/pokemon/` should return JSON, and
  `curl -I http://weatherdex.duckdns.org/` should answer `301` with a `Location` that starts with
  `https://`.

## Security notes

- **Secrets** live only in `server/.env`, which git ignores and Docker never copies into an image.
  Both external APIs are keyless.
- **Logins** use a token (Django REST Framework's token authentication). The browser keeps it in
  `localStorage`. Tokens don't expire on their own: logging out deletes the token, and changing your
  password replaces it. Passwords are stored as hashes by Django, never as plain text, and must pass
  Django's password checks.
- **Your data is yours.** Every roster, team and expedition request is limited to the logged-in
  trainer.
- **Rate limits (production, in Nginx).** Login and register share about 10 requests a minute per
  IP address; creating an expedition and refreshing its weather share about 30 a minute; and the
  live PokéAPI lookups (`pokemon/<id>/stats/` and `pokemon/<id>/evolutions/`, sharing one allowance)
  allow about 120 a minute (with a burst of 40), so nobody can hammer PokéAPI through this server.
  Each Pokémon page makes one of each lookup, and the limit counts a request even when Redis already
  had the answer. Beyond that the answer is `429 Too Many Requests` with a short JSON message.
  Development doesn't go through Nginx, so it has no limits.
- **HTTPS.** Production uses a free Let's Encrypt certificate. Plain-HTTP requests are redirected to
  HTTPS, only TLS 1.2 and 1.3 are accepted, and Django sends a `Strict-Transport-Security` (HSTS)
  header, which tells browsers to use HTTPS only for this site. It also marks the admin's cookies as
  HTTPS-only and trusts Nginx's `X-Forwarded-Proto` header to know a request arrived securely. These
  switch on whenever `DEBUG` is off, so development over plain `http://localhost` is unaffected. That
  matters most because login tokens and passwords travel in requests.
- **Production hardening.** `DEBUG` is off, the database and Redis aren't reachable from outside,
  Nginx answers 404 for hidden files such as `.env` and `.git`, and request bodies are capped at 1 MB.

## Troubleshooting and making changes

- **The backend stops right away, saying `The SECRET_KEY environment variable is not set`.** The
  `server/.env` file is missing or `SECRET_KEY` is empty. Run `docker compose logs backend` to see it.
- **A port is already in use** (8000 for the API, 5433 for the database viewer, 5173 for Vite). Stop
  whatever is using it, or change the left-hand number of the port in `docker-compose.yml`.
- **The Pokédex is empty or the API says a table doesn't exist.** You skipped `migrate` or
  `loaddata pokemon` (step 1).
- **Database login fails after you edited `POSTGRES_*`.** The database only reads those the first
  time it starts. Run `docker compose down -v` and start again.
- **Adding an API endpoint.** Put the view in an app's `views.py`, the route in that app's `urls.py`
  (the apps are mounted in `server/task_api/urls.py`), and a test in that app's `tests.py`.
- **Where React calls the backend.** `client/src/api/client.js` sets the base address `/api` and
  adds the token. Pages call it like `api.get('/v1/pokemon/25/')`.

## Claude Code setup

The project includes its own Claude Code configuration:

| File | What it is |
|---|---|
| `.claude/skills/readme-writer/SKILL.md` | A skill with this project's rules for writing plain-English READMEs. This README was written with it. |
| `.claude/agents/api-auditor.md` | A read-only agent that reviews the API's URLs, methods, status codes, JSON shapes and login/ownership rules against REST conventions. |
| `.claude/agents/qa-agent.md` | An agent that uses the Playwright browser tools to check pages and layouts. |
| `.mcp.json` | The MCP server setup: Playwright, with no secrets in it. |
| `.claude/settings.json` | Permissions: running the backend test command is allowed without asking, and reading any `.env` file is denied. |

## Credits and data

- Weather data by [Open-Meteo.com](https://open-meteo.com).
- Pokémon data from [PokéAPI](https://pokeapi.co).
- Pokémon names and images belong to their owners. Weatherdex is a student project and isn't
  affiliated with Niantic or The Pokémon Company.
