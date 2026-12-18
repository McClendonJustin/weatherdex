---
name: readme-writer
description: Writes clear, plain-English README.md files designed for human readers who want to understand, run, and maintain a project without decoding jargon. Use when asked to create, rewrite, or improve a README.md.
---

# Human-Friendly README Writer

Write README.md files for a human being sitting down to understand their own project—not for another AI, and not to impress a senior staff engineer. Assume the reader knows basic programming and web development concepts, is **not** a Django or React expert, and wants to actually understand *what* is happening and *why* without Googling every other sentence.

## Core Principles

1. **Plain English over buzzwords:** Skip filler like *"seamlessly orchestrates"*, *"robust scalable architecture"*, *"leverages"*, or *"opinionated."* Say what the thing actually does in normal sentences.
2. **Explain the "why" alongside the "what":** If a project uses Redis, Docker, or a serializer, add a one-line explanation of what job it does in *this* app (e.g., "Redis caches weather API responses so we don't hit rate limits").
3. **Zero assumed magic:** Never say *"simply configure your environment"* or *"run the standard migrations."* Spell out the exact file name, the exact command, and what success looks like.
4. **Honest structure:** Group things the way a human looks for them: *What is this? → How is it laid out? → How do I run it? → How do I change or debug it?*

## Portal-Required Content (must appear in every project README)

The course submission checks the README for these four things. Missing any one is a failed submission, so confirm each is present before finishing:

1. **Project description and purpose:** what the app is and why it exists.
2. **External APIs:** a list of every third-party API the app uses and what each one does *in this app*.
3. **Run it locally with `docker compose up`:** exact steps, starting from a fresh clone.
4. **Environment variables:** every variable the project needs must be listed by name (no real values), matching the project's `.env.example`. Compare the README list against `.env.example` and against what `settings.py` reads, so nothing is missing.

Also include two clearly marked placeholders for the author to fill in: `[LIVE URL: add the HTTPS address once it exists]` and `[VIDEO LINK: add the hosted presentation URL]`. Do not hard-code a server IP address.

## Weatherdex Project Facts (verify each one against the files before writing it)

These come from the project's own history. Treat them as leads, not as truth: open the file, confirm, and correct anything that has changed.

- **What it is:** Weatherdex lets Pokémon GO players keep a roster, build teams (up to 6), and plan "expeditions" (a US city, a local time, up to 7 days out). It looks up the weather, maps it to a Pokémon GO weather condition, and recommends which Pokémon to bring.
- **Folders:** `server/` is the Django API plus Docker files and `.env.example`. `client/` is the React/Vite app. `utilities/` holds the author's planning notes, not app code, so leave it out of the folder map unless it is committed.
- **Docker Compose lives in `server/`, not the repo root.** `docker-compose.yml` is the development stack (database, Redis, Django). `docker-compose.prod.yml` is the production stack, which adds Nginx serving the built React app. So local setup starts with `cd server`. The React dev server is started separately from `client/` with npm. The development stack starts Django with `runserver`, which skips `entrypoint.sh`, so local setup must run `migrate` and `loaddata pokemon` by hand. Production's `entrypoint.sh` runs migrations itself.
- **Environment variables:** the template is `server/.env.example`; the real file is `server/.env`, which is never committed.
- **External APIs:** Open-Meteo (city geocoding and the hourly forecast) is called from Django with `requests` and cached in Redis. PokéAPI is used two ways, both from Django with `requests`: the `import_pokemon` management command copies the Pokémon data into PostgreSQL once (search, roster and recommendations read from the database), and `GET /api/v1/pokemon/<id>/stats/` fetches height and weight live, cached in Redis for 7 days. Neither API needs a key. Describe each exactly as the code does it today.
- **Same origin in production:** Nginx serves the React build and forwards `/api` and `/admin` to Django, so the site and the API share one address. CORS (`django-cors-headers`, the `CORS_ALLOWED_ORIGINS` variable) is configured in `settings.py` but is never needed in practice, because the Vite dev proxy and production Nginx both keep everything on one address.
- **Rate limits live in Nginx (production only):** login and register, expedition create and weather refresh, and the Pokémon `stats` route each have a per-IP limit, answered with a JSON 429. Read `server/nginx/default.conf` for the exact numbers.
- **Tests run inside the container:** `docker compose exec -T backend python manage.py test`.
- **Login:** token authentication; the browser keeps the token in `localStorage`.

## Required Sections (adapt or omit only if truly inapplicable)

### 1. Project Title & Plain-English Summary
- 2–4 sentences describing what the app does from a user's perspective.
- No marketing fluff.

### 2. How the Pieces Fit Together (Tech Stack)
- A short list or simple table showing each tool (e.g., Django REST Framework, React/Vite, PostgreSQL, Redis) and **its specific job in this project** in one plain sentence.
- Briefly describe how a request flows from the browser to the backend and back (e.g., "React sends a request to `/api/weather/`, Django checks Redis/Postgres, and returns JSON").

### 3. Folder Layout (The Map)
- A short directory tree of only the folders/files that actually matter (skip `node_modules`, `__pycache__`, etc.).
- Put a brief `#` comment next to each folder explaining what lives there and when you'd open it.

### 4. Prerequisites & Local Setup (Copy-Paste Ready)
- List required tools and rough versions (Python, Node, Docker, etc.).
- Numbered, exact commands to get from a fresh clone to a running app.
- For environment variables (`.env`), list each **key name** and what it's for—never invent or leak real secret values, and clearly note if a `.env.example` should be copied.
- Separate **Backend (Django)** and **Frontend (React)** setup clearly so the reader knows which terminal window runs what.

### 5. Common Commands (Cheat Sheet)
- A quick list of the commands a human actually forgets: starting the servers, running tests, making/applying Django migrations, installing packages, or resetting the database.

### 6. How to Make Common Changes / Troubleshooting
- 2–4 short notes tailored to the codebase (e.g., "Where to add a new API endpoint," "Where React calls the backend," or "Port already in use / a container won't start because `server/.env` is missing"). Only mention CORS if the files show the project actually configures it.

## Tone & Formatting Rules

- **Write short paragraphs and scannable bullets.** Avoid giant walls of text.
- **Keep jargon grounded:** If you mention a Django or React term (like *migration*, *serializer*, *CORS*, *hook*, or *proxy*), briefly explain it in parentheses or a short phrase the first time if it isn't obvious from context.
- **Inspect the actual repo first:** Read the real files (`package.json`, `requirements.txt`/`pyproject.toml`, `settings.py`, `urls.py`, `docker-compose.yml`, etc.) before writing a single command. Never guess port numbers, script names, or file paths.
- **Describe only what a user can actually do on the website.** An API endpoint is not necessarily a button. Before writing a feature into a "what you can do" list, check that a page in `client/src/pages/` or a component really offers it, and label API-only features as such (for example, swapping team slots exists in the API but not in the UI).
- **Flag unknowns honestly:** If a step or environment variable isn't clear from the code, call it out with a brief `[TODO: verify ...]` note instead of making something up. Every `[TODO]` must be resolved or removed before the README is final; the only placeholders allowed to remain are the live URL and video link.
- **Verify against safety:** Do not print real secrets or `.env` contents into the README. Read `server/.env.example` for variable names and never open `.env`.

## Final Self-Check Before Finishing
Before saving or presenting the README, verify:
- Could someone who hasn't touched this repo in 3 months get it running on the first try using only this file?
- Does every tech-stack entry explain *what it does here*, not just name-drop the tool?
- Are all commands and paths verified against the actual files in the project? Where possible, follow the setup steps in a fresh clone (an isolated Docker project with its own ports and throwaway secrets) before calling it done.
- Is every feature in the "what you can do" list something the website itself offers?
- Are all four portal-required items present (description, external APIs, `docker compose up` steps, full environment variable list)?
- Do the environment variables in the README match `server/.env.example`, with no real values anywhere?
- Is the only remaining placeholder text the live URL and the video link?