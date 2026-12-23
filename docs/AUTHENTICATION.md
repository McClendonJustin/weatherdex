# Authentication flow

How a visitor becomes a signed-in trainer in Weatherdex, what each piece of the system does along the
way, and where to find it in the code. Every file and behavior named here was read in the code, and the
tests that cover it are listed at the end.

**In one sentence:** the browser trades an email or trainer name and a password for a token, stores
the token in `localStorage`, and sends it as an `Authorization` header on every API request; Django
looks the token up in the database to know who is asking.

## What takes part

| Piece | Role | Where |
|---|---|---|
| React `AuthProvider` | Holds `user` and `loading` state, exposes `login`, `register`, `logout` | `client/src/auth/AuthContext.jsx` |
| `useAuth()` | The hook components use to read the user or call those functions | `client/src/auth/useAuth.js` |
| `RequireAuth` | Route guard: shows a spinner while checking, redirects signed-out visitors to `/sign-in` | `client/src/auth/RequireAuth.jsx` |
| axios instance | Attaches the token to requests and reacts to a 401 | `client/src/api/client.js` |
| Account views | `Register`, `LogIn`, `LogOut`, `Me` | `server/users_app/views.py` |
| Serializers | Validate registration, name changes, password changes, account deletion | `server/users_app/serializers.py` |
| `User` model | Custom user whose login identity is the email | `server/users_app/models.py` |
| DRF `TokenAuthentication` | Reads the header, finds the `Token` row, sets `request.user` | `REST_FRAMEWORK` in `server/task_api/settings.py` |
| PostgreSQL | Stores users (hashed passwords) and the `authtoken_token` table | `rest_framework.authtoken` is in `INSTALLED_APPS` |
| Nginx (production) | Rate-limits login and register, terminates HTTPS | `server/nginx/default.conf` |

## The account routes

All under `/api/v1/auth/` (see [`server/API.md`](../server/API.md) for full request and response shapes).

| Route | Auth needed | What it does |
|---|---|---|
| `POST register/` | No | Creates the account and returns `{token, user}` (201) |
| `POST login/` | No | Checks the credentials and returns `{token, user}` (200), or 401 |
| `POST logout/` | Token | Deletes the user's token (204) |
| `GET me/` | Token | Returns the signed-in user |
| `PATCH me/` | Token | Changes trainer name and/or password |
| `DELETE me/` | Token + password in body | Deletes the account and everything it owns |

## Registering

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser (React)
    participant N as Nginx (production)
    participant D as Django / DRF
    participant P as PostgreSQL

    B->>N: POST /api/v1/auth/register/ {email, trainer_name, password, password_confirm}
    N->>D: forwarded (limited to about 10 login/register requests a minute per IP)
    D->>D: RegisterSerializer validates the email, trainer name and password
    D->>P: insert user (password stored as a hash)
    D->>P: insert token
    D-->>B: 201 {token, user}
    B->>B: localStorage.setItem("weatherdex_token", token); user state set
```

What `RegisterSerializer` (`server/users_app/serializers.py`) enforces:

- **Email:** must be a valid address, stored lowercased, and unique ignoring letter case.
- **Trainer name:** required, at least 5 characters, only letters, numbers, `-` and `_`, at most 50 characters, and unique ignoring letter case. It is stored as typed. A database constraint (`unique_trainer_name_ignore_case`, on `Lower(trainer_name)`) backs up the serializer's check.
- **Password:** at least 8 characters, must match `password_confirm`, and must pass the four validators in `AUTH_PASSWORD_VALIDATORS` (not too similar to the email or name, minimum length, not a common password, not all digits).
- Passwords are hashed by Django (`set_password`); the plain text is never stored. `password` and `password_confirm` are write-only, so they never appear in a response.

## Signing in

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser (React)
    participant D as Django / DRF
    participant P as PostgreSQL

    B->>D: POST /api/v1/auth/login/ {username: "<email or trainer name>", password}
    D->>P: find the user by email (case-insensitive) or trainer name (case-insensitive)
    D->>D: authenticate(email, password) checks the hash
    alt valid
        D->>P: get or create the user's token
        D-->>B: 200 {token, user}
        B->>B: store the token, set the user
    else unknown user or wrong password
        D-->>B: 401 {"detail": "Invalid username or password."}
    end
```

Details worth knowing:

- The field is named `username` in the request, but it can hold either the email or the trainer name. `_resolve_login_email` turns a trainer name into the matching email, because Django's `authenticate` uses the email as the username (`USERNAME_FIELD = 'email'`).
- Unknown user and wrong password give the **same** message, so the response doesn't reveal which accounts exist.
- A missing field gives a 400 instead.

## Making an authenticated request

```mermaid
sequenceDiagram
    autonumber
    participant C as Page component
    participant X as axios (api/client.js)
    participant D as Django / DRF
    participant P as PostgreSQL

    C->>X: api.get("/v1/roster/")
    X->>X: request interceptor adds  Authorization: Token <key>
    X->>D: GET /api/v1/roster/
    D->>P: look up the token, load its user
    alt token found
        D->>D: view runs with request.user set; queries are filtered to that user
        D-->>X: 200 JSON
    else no token or unknown token
        D-->>X: 401
    end
    X-->>C: response (or error)
```

- **Client side:** one axios instance (`baseURL: '/api'`) is used by the whole app. A request interceptor reads `weatherdex_token` from `localStorage` and, if present, sets `Authorization: Token <key>`.
- **Server side:** `REST_FRAMEWORK` in `settings.py` sets `TokenAuthentication` as the only authentication class and `IsAuthenticated` as the default permission. An endpoint is open only if its view explicitly says so, so a forgotten setting cannot leave an endpoint public.
- **Public endpoints** (Pokémon search, details, stats, evolutions, and the expedition feed) set `authentication_classes = []` and `AllowAny`. Because no authentication runs, any token sent to them is ignored, so a stale token can never cause a 401 on a public page. Register and login do the same.

### Ownership: you only see your own data

Being signed in is not enough to read a record; it has to be yours.

- **Roster, teams, expeditions:** every view loads records with the user in the lookup, for example `get_object_or_404(Roster, pk=pk, user=request.user)`. Someone else's id is therefore a **404**, the same as an id that doesn't exist, so ids can't be probed.
- **Related ids in a request body** (a roster entry added to a team, a team chosen for an expedition) go through `OwnedPrimaryKeyRelatedField` (`server/task_api/fields.py`), which only accepts the requesting trainer's own records. Anyone else's id gets the same "does not exist" error.
- **Lists** are filtered by `user=request.user` (for example `Roster.objects.filter(user=request.user)`), and a new record is always saved with `user=request.user`, never with a user id from the request.

## Opening the site with a saved token

`AuthProvider` starts with `loading = true` whenever a token is saved. On the first render it calls `GET /api/v1/auth/me/`:

- success: `user` is set and the app renders as signed in;
- failure: the saved token is removed and the visitor is treated as signed out.

While `loading` is true, `RequireAuth` shows a spinner, so a reload on `/roster` doesn't flash the sign-in page. After the check, a signed-out visitor is redirected to `/sign-in` and the page they wanted is remembered in the router state.

**Protected routes** (inside `RequireAuth` in `client/src/App.jsx`): `/roster`, `/teams`, `/teams/:id`, `/expeditions`, `/expeditions/new`, `/expeditions/:id`, `/profile`. **Open routes:** `/`, `/sign-in`, `/pokemon`, `/pokemon/:id`.

`RequireAuth` is a convenience for the visitor, not the security boundary: the real check is on the server for every request.

## When a token stops working

The axios response interceptor handles this centrally. If a request **that carried a token** comes back 401, it removes the token from `localStorage` and fires a `weatherdex:unauthorized` event; `AuthProvider` listens for it and clears the user, which sends protected pages to `/sign-in`. A 401 from a wrong password on the login form carried no token, so it does not trigger this and the form just shows the error.

## Signing out

`logout()` sends `POST /api/v1/auth/logout/`, which deletes the user's token row. The browser then removes the saved token and clears the user whether or not that request succeeded, so a failed request can't leave someone stuck signed in on screen. After logout the old token no longer works anywhere.

## Changing a password (token rotation)

`PATCH /api/v1/auth/me/` with `current_password` and `new_password`:

1. The current password is checked and the new one must pass the same validators as registration.
2. In one database transaction, the password is saved, **every existing token for the user is deleted**, and a new one is created.
3. The response includes the new `token`; `Profile.jsx` stores it, so this browser stays signed in while any other device or stolen token stops working.

A trainer-name change and a password change can be sent together; both are validated before either is saved, so a bad name can't leave the password changed. Email can't be changed (it is the login identity).

## Deleting an account

`DELETE /api/v1/auth/me/` requires the current password in the body. Staff and superuser accounts are refused with a 403 (they are managed in the Django admin). Deleting the user cascades to their token, roster, teams, team members and expeditions, so the email and trainer name can be registered again.

## Other things authentication touches

| Thing | How it relates |
|---|---|
| **Django admin** (`/admin/`) | Uses Django's normal **session cookie** login, separate from the API tokens. Only staff accounts can sign in there. In production the session and CSRF cookies are marked HTTPS-only. |
| **CORS** | `django-cors-headers` is installed, and `CORS_ALLOWED_ORIGINS` lists the addresses allowed to call the API from a browser (default `http://localhost:5173`). In normal use the browser only talks to one address: the Vite dev proxy (development) or Nginx (production) forwards `/api`, so CORS isn't exercised. |
| **HTTPS** | Production serves everything over HTTPS (Let's Encrypt), redirects HTTP to HTTPS, and sends an HSTS header. Tokens and passwords travel in requests, so this matters. These switch on when `DEBUG` is off. |
| **Rate limiting** | Nginx allows about 10 login or register requests a minute per IP (burst of 5), answering 429 beyond that. Development doesn't go through Nginx, so it has no limit. |
| **Redis** | Not involved. Tokens live in PostgreSQL. |

## Known limitations

Stated plainly so they can be judged:

- **Tokens don't expire.** A token is valid until logout or a password change. DRF's built-in token model has no expiry and the project doesn't add one.
- **One token per user, shared across devices.** Login returns the user's existing token if there is one, so every device holds the same token, and logging out on one device ends the session on all of them.
- **The token is kept in `localStorage`.** Any script running on the page could read it, so the client never inserts raw HTML (a search of `client/src` finds no `innerHTML` or `dangerouslySetInnerHTML`). The alternative (an HttpOnly cookie) would need CSRF protection for the API.
- **No password reset.** There is no forgot-password flow: `EMAIL_BACKEND` is the console backend, which prints emails instead of sending them.
- **No lockout after failed logins.** Brute-force protection is the Nginx rate limit only, which applies in production.

## Tests that cover this

In `server/users_app/tests.py`: registering then logging in by email and by trainer name, wrong password rejected, weak passwords rejected, trainer name and email unique ignoring case, logout invalidating the token, password change rotating the token (and a failed change keeping it), account deletion (including staff refusal and re-registering the same email), private endpoints returning 401 without a token, public endpoints staying public (even with a bad token), and responses always being JSON. Ownership (another trainer's record giving 404) is tested in the roster, teams and expeditions test files.
