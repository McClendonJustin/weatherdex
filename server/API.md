# API reference

Every endpoint of the Weatherdex API, read from `urls.py`, `views.py` and `serializers.py`. For how
the pieces fit together see [`README.md`](README.md); for sign-in see
[`../docs/AUTHENTICATION.md`](../docs/AUTHENTICATION.md).

## Conventions

- **Base path:** every route starts with `/api/v1/`.
- **Format:** JSON in and out. The browsable API page is disabled.
- **Authentication:** protected routes need `Authorization: Token <key>`, where the key comes from register or login. Without a valid token they answer **401**.
- **Public routes** ignore any token sent, so a stale token can't cause a 401 on them.
- **Ownership:** roster, teams and expeditions are limited to the signed-in trainer. Someone else's id is a **404**, the same as an id that doesn't exist.
- **Updates use `PATCH`** (send only the fields to change). There is no `PUT`.
- **Errors:** `{"detail": "message"}` for general problems, `{"field": ["message", ...]}` for validation problems on specific fields.

### Status codes used

| Code | Meaning here |
|---|---|
| 200 / 201 / 204 | Success / created / deleted (no body) |
| 400 | Invalid input (validation, a full team, a bad slot, an unknown city) |
| 401 | Missing or invalid token, or wrong login credentials |
| 403 | Deleting a staff account through `DELETE auth/me/` |
| 404 | Not found, or belongs to another trainer |
| 409 | The request is valid but the record's state blocks it: changing a past expedition, or asking for recommendations on an expedition with no weather |
| 429 | Too many requests (production only, from Nginx): login/register, creating or refreshing expeditions, and the live PokéAPI lookups are limited per IP address |
| 503 | An outside service (weather, geocoder, PokéAPI) could not be reached or answered badly |

Example values in the JSON below are illustrative.

### List shapes differ on purpose

The Pokémon list is paginated (`count`, `next`, `previous`, `results`), 20 per page, because the
catalog is large. Roster and teams are short personal lists, returned as plain arrays. Expeditions
return `{"upcoming": [...], "past": [...]}`.

## Endpoint summary

| Area | Method and path | Auth | Purpose |
|---|---|---|---|
| Accounts | `POST auth/register/` | Public | Create an account |
| | `POST auth/login/` | Public | Sign in |
| | `POST auth/logout/` | Token | Delete the token |
| | `GET auth/me/` | Token | Current user |
| | `PATCH auth/me/` | Token | Change trainer name and/or password |
| | `DELETE auth/me/` | Token | Delete the account |
| Pokémon | `GET pokemon/` | Public | Search, paginated |
| | `GET pokemon/<id>/` | Public | Details |
| | `GET pokemon/<id>/stats/` | Public | Height and weight (live from PokéAPI) |
| | `GET pokemon/<id>/evolutions/` | Public | Evolution family (live from PokéAPI) |
| Roster | `GET`, `POST roster/` | Token | List, add |
| | `GET`, `PATCH`, `DELETE roster/<id>/` | Token | Read, change moves, remove |
| Teams | `GET`, `POST teams/` | Token | List, create |
| | `GET`, `PATCH`, `DELETE teams/<id>/` | Token | Read, rename or favorite, delete |
| | `POST teams/<id>/members/` | Token | Add a member |
| | `DELETE teams/<id>/members/<member_id>/` | Token | Remove a member |
| | `POST teams/<id>/swap/` | Token | Swap two slots |
| Expeditions | `GET`, `POST expeditions/` | Token | List, create |
| | `GET`, `PATCH`, `DELETE expeditions/<id>/` | Token | Read, change, delete |
| | `POST expeditions/<id>/weather/` | Token | Fetch the weather again |
| | `GET expeditions/<id>/recommendations/` | Token | Best favorite and generated teams |
| | `GET expeditions/feed/` | Public | Five most recent completed expeditions |

---

## Accounts

### `POST auth/register/`

Request: `{"email", "trainer_name", "password", "password_confirm"}`.
Response **201**: `{"token": "<key>", "user": {...}}`.

Validation (400 with field errors): email valid and unique ignoring case; trainer name 5 to 50 characters,
letters, numbers, `-` and `_` only, unique ignoring case; password at least 8 characters, matching
`password_confirm`, and passing Django's password validators.

### `POST auth/login/`

Request: `{"username": "<email or trainer name>", "password"}`. Both fields are required (400 if not).
Response **200**: `{"token", "user"}`. Wrong credentials: **401** `{"detail": "Invalid username or password."}`.

The `user` object, here and in `GET auth/me/`:

```json
{
  "email": "ash@example.com",
  "trainer_name": "Ash0001",
  "rosters": [ /* roster entries, see Roster */ ],
  "teams":   [ /* teams, see Teams */ ]
}
```

### `POST auth/logout/`

Token required. Deletes the user's token. **204**.

### `GET auth/me/`

Token required. Returns the `user` object. **200**.

### `PATCH auth/me/`

Token required. Send `trainer_name`, and/or both `current_password` and `new_password`.

- Sending only one of the two password fields is a 400.
- Both changes are validated first and saved together, so a bad name can't leave the password changed.
- A password change **deletes all of the user's tokens and returns a new one**: response `{"detail", "user", "token"}`. A name-only change returns `{"detail", "user"}` and keeps the token.
- Email can't be changed.

### `DELETE auth/me/`

Token required. Body `{"password": "<current password>"}`. Deletes the account and everything it owns
(roster, teams, expeditions, token). **204**. Wrong password: 400. Staff or superuser accounts: **403**.

---

## Pokémon (public)

### `GET pokemon/?search=<text>&page=<n>`

20 per page, always in Pokédex order. A numeric `search` matches that Pokédex number; other text
matches names containing it, ignoring case; blank returns everything. A page past the end is a 404.

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {"pokedex_id": 25, "name": "Pikachu", "types": ["electric"], "image": "https://assets.pokemon.com/..."}
  ]
}
```

If a search matches nothing, `results` is empty and the response also includes `message` and
`suggestions` (the first 20 Pokémon).

### `GET pokemon/<id>/`

`{"pokedex_id", "name", "genus", "types", "description", "image", "image_full"}`, or 404.

### `GET pokemon/<id>/stats/`

Fetched live from PokéAPI and cached in Redis for 7 days. **200**: `{"pokedex_id", "height_m", "weight_kg"}`.
404 if the Pokémon isn't in our table (PokéAPI is not called). **503** `{"detail", "reason"}` if PokéAPI
can't be reached or answers badly.

### `GET pokemon/<id>/evolutions/`

The evolution family, cached for 30 days. **200**:
`{"evolutions": [{"pokedex_id", "name", "image", "depth"}, ...]}` in drawing order (`depth` 0 is the
first form, 1 what it evolves into, and so on). A Pokémon that doesn't evolve gets an empty list.
Members missing from our table are left out. 404 and 503 as for stats.

---

## Roster (token)

Roster entry shape:

```json
{
  "id": 7,
  "pokedex_id": 25,
  "pokemon": {"pokedex_id": 25, "name": "Pikachu", "types": ["electric"], "image": "..."},
  "move_fast_type": "electric",
  "move_charged_type": "electric",
  "teams": [1, 3]
}
```

`teams` lists the ids of the teams this entry is on (read-only). Move types are one of the 18 Pokémon
types, or null.

| Request | Behavior |
|---|---|
| `GET roster/` | Plain array of your entries, ordered by id |
| `POST roster/` | Body `{"pokedex_id", "move_fast_type", "move_charged_type"}`. **201** with the entry. Unknown `pokedex_id` is a 400. Duplicates of a species are allowed |
| `GET roster/<id>/` | One entry, or 404 |
| `PATCH roster/<id>/` | Change move types. Sending a **different** `pokedex_id` is a 400 ("delete this entry and add the Pokémon you want"); resending the same one is fine |
| `DELETE roster/<id>/` | **204**. Also removes that entry from any team |

---

## Teams (token)

Team shape:

```json
{
  "id": 3,
  "team_name": "Rain Squad",
  "is_favorite": true,
  "complete": true,
  "members": [
    {"id": 11, "roster": 7, "slot": 1, "pokedex_id": 25, "pokemon": {...},
     "move_fast_type": "electric", "move_charged_type": "electric"}
  ]
}
```

`complete` is read-only and computed live: true when the team has 6 members, or every Pokémon the
trainer owns if they own fewer than 6 (and at least one).

| Request | Behavior |
|---|---|
| `GET teams/` | Plain array, favorites first, then by id |
| `POST teams/` | Body `{"team_name", "is_favorite", "members": [{"roster": <id>, "slot": 1}, ...]}`; `members` is optional. The team and its members are saved together or not at all. At most 6 members, no repeated slot or roster entry, slots 1 to 6, and each `roster` must be one of **your** entries. **201** |
| `GET teams/<id>/` | One team, or 404 |
| `PATCH teams/<id>/` | Rename or favorite. Members can't be changed here (400): use the members routes |
| `DELETE teams/<id>/` | **204**. Expeditions that used the team are kept with no team |
| `POST teams/<id>/members/` | Body `{"roster": <id>, "slot": <1-6>}`. **201** with the member. 400 if the team already has 6, the slot is outside 1 to 6, or the roster entry or slot is already on the team |
| `DELETE teams/<id>/members/<member_id>/` | **204** |
| `POST teams/<id>/swap/` | Body `{"slot_a": 1, "slot_b": 4}`: two different positive integers, both currently occupied. **200** with the whole team; otherwise 400. Done in one database transaction |

The website has no slot-swap control yet; the endpoint is available through the API.

---

## Expeditions (token)

Expedition shape (owner's view):

```json
{
  "id": 5,
  "trainer_name": "Ash0001",
  "time": "2026-12-26T14:00:00-06:00",
  "city": "Nashville",
  "state": "Tennessee",
  "weather_condition": "rainy",
  "team": 3,
  "team_source": "favorite",
  "team_complete": true,
  "latitude": 36.16,
  "longitude": -86.78,
  "timezone_name": "America/Chicago"
}
```

- **`time`** is sent and shown as the **local time at the destination**. On input send it without a UTC offset (`2026-12-26T14:00` or `...T14:00:00`); strings with an offset or `Z` are rejected. It is stored in UTC and converted back on output.
- **Client-writable fields:** `time`, `city`, `state`, `team`, `team_source`. **Set by the server:** `weather_condition`, `latitude`, `longitude`, `timezone_name`.
- **`weather_condition`** is one of `clear`, `partly_cloudy`, `cloudy`, `rainy`, `snow`, `windy`, `fog`, or null when the forecast could not be fetched.
- **`team_source`** is `generated`, `favorite` or `custom`. A team requires a `team_source`, a `team_source` requires a team, and clearing the team clears the source.
- **`team_complete`** is computed live; null when there is no team or the expedition is in the past.

### `GET expeditions/`

`{"upcoming": [...], "past": [...]}`. Upcoming are in time order; past are newest first and limited so that
upcoming plus past never exceeds 5 shown (with no upcoming expeditions, 5 past ones).

### `POST expeditions/`

In order: validate the fields (a team that isn't yours is refused as "does not exist", and a newly chosen
team must be complete); geocode the city and state; convert the local time to UTC and check the window;
fetch the weather; save.

- Unknown city or state: **400** `{"city": ["We couldn't find ..."]}`.
- Geocoder unreachable: **503** and nothing is saved.
- Time in the past or more than 7 days ahead: **400** `{"time": [...]}`.
- Forecast unreachable: the expedition **is still saved** with `weather_condition` null, and the **201** response includes `weather_status`: `{"status": "unavailable", "reason", "message"}` (or `{"status": "ok", ...}` on success).

### `GET`, `PATCH`, `DELETE expeditions/<id>/`

- **PATCH** changes only the fields sent. Past expeditions get **409** (they can only be viewed or deleted). If the city or state changes the place is geocoded again (400 if unknown, 503 with nothing saved if the geocoder is down). If the time or place changed, the weather is fetched again; if that fails the change is still saved and the **old weather is cleared**, so a stale forecast is never attached to a new time or place. The response then also carries `weather_status`, `prompt_new_team_recommendation` and `boosted_types`.
- **DELETE** returns 204; past expeditions can be deleted.

### `POST expeditions/<id>/weather/`

Fetches the forecast again for an upcoming expedition. **200** with the expedition plus
`weather_status`, `prompt_new_team_recommendation` (true) and `boosted_types`. On failure nothing changes
and the answer is **503** with `weather_status` explaining why. Past expedition: **409**.

### `GET expeditions/<id>/recommendations/`

A preview; nothing is saved. Needs an upcoming expedition (**409** if past) that has weather (**409** with
`weather_status` reason `no_weather` if not: refresh the weather first).

```json
{
  "expedition_id": 5,
  "weather_condition": "rainy",
  "boosted_types": ["water", "electric", "bug"],
  "favorite":  { "source": "favorite",  "team_id": 3, "team_name": "Rain Squad", "total_score": 9,
                 "complete": true, "members": [ ... ], "notice": null },
  "generated": { "source": "generated", "team_id": null, "team_name": null, "total_score": 11,
                 "complete": true, "members": [ ... ], "notice": null }
}
```

Each member: `{"slot", "roster_id", "pokedex_id", "name", "image", "score", "move_fast_type", "move_charged_type"}`.
How scoring works:

- A roster Pokémon scores **one point for each of its two move types (fast, charged) that the weather boosts**, so 0, 1 or 2. A team's score is the sum.
- **Favorite:** among your favorite teams, complete ones are preferred; the highest total wins, ties go to the lower team id. If none is complete, the best incomplete one is shown with a `notice` and `complete: false`. No favorites: an empty candidate with a notice.
- **Generated:** built from your whole roster, ranked by score (ties go to the older entry). Different species are preferred, and repeats are used only if needed to reach the team size. With fewer than 6 Pokémon the team is partial and carries a notice.

### `GET expeditions/feed/` (public)

The 5 most recently completed expeditions (planned time already passed), newest first, from trainers who
have a trainer name. Never includes upcoming expeditions or coordinates, and is not cached.

```json
[
  {"id": 12, "trainer_name": "MistyFan", "time": "2026-12-20T10:00:00-05:00",
   "city": "Orlando", "state": "Florida", "weather_condition": "clear",
   "team_name": "Sunny Six", "team_source": "generated",
   "team_pokemon": [{"slot": 1, "pokedex_id": 4, "name": "Charmander", "types": ["fire"], "image": "..."}]}
]
```

`team_name` is null and `team_pokemon` empty when the expedition has no team. `team_pokemon` shows the
team's *current* members, not a snapshot from when the expedition happened.

## Weather conditions and boosted types

| Condition | Boosted move types |
|---|---|
| `clear` | fire, grass, ground |
| `partly_cloudy` | normal, rock |
| `cloudy` | fairy, fighting, poison |
| `rainy` | water, electric, bug |
| `snow` | ice, steel |
| `windy` | dragon, flying, psychic |
| `fog` | dark, ghost |
