# Client (React app)

The Weatherdex front end: a single-page React 19 app built with Vite and styled with Tailwind CSS. It
holds no business rules of its own. It fetches from the Django API, shows the result, and sends the
trainer's changes back. Scoring, weather mapping, completeness and ownership all live on the server.

Related documents: [architecture overview](../docs/ARCHITECTURE.md),
[authentication flow](../docs/AUTHENTICATION.md), [API reference](../server/API.md),
[testing](../docs/TESTING.md).

## Stack

| Tool | Version (`package.json`) | Role |
|---|---|---|
| React | ^19.3.1 | UI |
| React Router (`react-router`) | ^8.5.5 | Page URLs and navigation |
| axios | ^1.22.0 | HTTP requests to the API |
| Tailwind CSS (via `@tailwindcss/vite`) | ^4.3.5 | Styling |
| Vite | ^8.4.3 | Dev server and production build |
| oxlint | ^1.97.0 | Linting |

## Running it

From `client/` (the API stack must be running; see the [root README](../README.md#run-it-locally)):

```bash
npm install
npm run dev      # http://localhost:5173
npm run lint
npm run build    # output in client/dist
```

In development, Vite forwards any request starting with `/api` to Django on `http://localhost:8000`
(`vite.config.js`), so the browser only talks to one address and CORS never comes up. Set
`VITE_PROXY_TARGET` to point the proxy at a different backend. In production, Nginx serves the built
files and forwards `/api` itself.

## Folder map

```
client/
├── index.html
├── vite.config.js          Plugins (React, Tailwind) and the /api proxy
├── public/                 favicon.svg
└── src/
    ├── main.jsx            Entry: BrowserRouter > AuthProvider > ToastProvider > App
    ├── App.jsx             The route table
    ├── api/client.js       The one axios instance (token header, 401 handling)
    ├── auth/               AuthContext (state), useAuth (hook), RequireAuth (route guard)
    ├── hooks/              useGet (load data), useAction (run a change)
    ├── toast/              ToastProvider and useToast (short on-screen messages)
    ├── pages/              One file per screen
    ├── components/         Reusable pieces (tiles, badges, dialogs, cards, header and footer)
    └── lib/                Plain helpers: error parsing, time formatting, types, weather, scoring, states
```

## Routes

Defined in `src/App.jsx`. Everything renders inside `Layout` (header and footer).

| Path | Page | Needs sign-in | Data it loads |
|---|---|---|---|
| `/` | `Home` | No | `GET expeditions/feed/`; signed-in users also see their own expeditions |
| `/sign-in` | `SignIn` | No | Calls register or login through `AuthContext` |
| `/pokemon` | `PokemonSearch` | No | `GET pokemon/?search=&page=` |
| `/pokemon/:id` | `PokemonDetail` | No | `GET pokemon/<id>/`, `.../stats/`, `.../evolutions/`; signed-in users get a roster panel |
| `/roster` | `Roster` | Yes | `GET roster/` (filtered in the browser) |
| `/teams` | `Teams` | Yes | `GET teams/`, `GET roster/` |
| `/teams/:id` | `TeamDetail` | Yes | `GET teams/<id>/`, `GET roster/` |
| `/expeditions` | `Expeditions` | Yes | `GET expeditions/`, `GET teams/` |
| `/expeditions/new` | `ExpeditionNew` | Yes | `POST expeditions/` |
| `/expeditions/:id` | `ExpeditionDetail` | Yes | `GET expeditions/<id>/`, `.../recommendations/`, `GET teams/` |
| `/profile` | `Profile` | Yes | `PATCH` and `DELETE auth/me/` |
| `*` | `NotFound` | No | None |

All paths above are under `/api/v1/` on the server. "Needs sign-in" means the route is inside
`RequireAuth`, which redirects visitors without a user to `/sign-in`. This is a convenience for the
visitor; the server checks the token on every request regardless.

## How data flows

```mermaid
flowchart LR
    Page[Page component] -->|reads| G[useGet]
    Page -->|changes| A[useAction]
    G --> X[axios instance]
    A --> X
    X -->|Authorization: Token| API[(Django API)]
    X -->|401 with a token| E[unauthorized event]
    E --> AC[AuthContext clears the user]
```

### `api/client.js`

One axios instance for the whole app, with base URL `/api`. A request interceptor adds
`Authorization: Token <key>` from `localStorage` (key `weatherdex_token`). A response interceptor treats a
**401 on a request that carried a token** as "session ended": it removes the token and dispatches a
`weatherdex:unauthorized` event that `AuthContext` listens for. The full story is in
[`AUTHENTICATION.md`](../docs/AUTHENTICATION.md).

### `hooks/useGet.js` (reading)

`useGet(url, params, options)` returns `{ data, error, loading, reload, refresh, setData }`.

| Piece | Behavior |
|---|---|
| `loading` | True while the answer on hand belongs to a different request than the current one |
| `reload()` | Fetches again and shows the loading state |
| `refresh()` | Fetches again in the background, keeping the current data on screen |
| `setData(fn)` | Updates the data on screen locally, for example after a change the page already knows the result of |
| `keepPrevious: true` | While the next answer loads, keep showing the last one (the page dims) instead of replacing it with a spinner. Used for search paging and Pokémon-to-Pokémon navigation |
| `cache: true` | Remembers each answer for the rest of the visit, in memory, so going back to a Pokémon already seen makes no request. A page reload clears it. Used for Pokémon data, which never changes |

### `hooks/useAction.js` (changing)

`run(async () => { ...api calls... })` marks the page busy while it works, catches a failed request, turns
Django's error into a readable `message`, and always un-busies afterwards. It resolves to `true` if the
action worked and `false` if it failed. Pages disable buttons while `busy` and show `message` in an
`ErrorMessage`.

### `lib/errors.js`

`parseApiError(error)` turns an axios error into `{ fields, message }`. Django REST Framework sends field
problems as `{ field: ["message"] }` and other problems as `{ detail: "message" }`; no response at all
becomes "Could not reach the server." Forms show `fields` beside inputs and `message` as a banner.

## State that lives in the browser

| What | Where | Notes |
|---|---|---|
| The login token | `localStorage`, key `weatherdex_token` | Set on sign-in, register and password change; removed on logout and on a 401 |
| Who is signed in | React state in `AuthProvider` | Rebuilt on page load by calling `GET auth/me/` when a token is saved |
| "Hide the getting-started steps" | `localStorage`, key `weatherdex_hide_steps_<trainer>` | Client only; Profile can bring the steps back |
| Remembered Pokémon answers | A module-level `Map` in `useGet.js` | Only for `cache: true` requests; lost on reload |

Everything else comes from the server on demand.

## Components and helpers worth knowing

| File | What it does |
|---|---|
| `components/Layout.jsx`, `Header.jsx`, `Footer.jsx` | The frame on every page. The header has the links, the Pokémon search box (a Pokédex number goes straight to that Pokémon) and the user menu |
| `RosterPanel.jsx` | Add a Pokémon to the roster, or edit or remove an entry, from a Pokémon's page |
| `TeamGrid.jsx`, `MemberEditModal.jsx` | The six team slots and editing a member's moves |
| `Recommendations.jsx`, `ScoreBars.jsx`, `WeatherHero.jsx`, `WeatherBoostsModal.jsx` | The expedition page's weather, boosted types and recommended teams |
| `EvolutionChain.jsx` | The evolution family on a Pokémon page; each picture links to that Pokémon |
| `ConfirmDialog.jsx`, `Modal.jsx` | Confirmation before deleting, and the base dialog |
| `lib/format.js` | Shows an expedition's local time as the API sends it, **without** converting to the browser's timezone, which would shift the hour |
| `lib/score.js` | Mirrors the server's scoring (one point per boosted move type) so bars on screen match the totals the API sends |
| `lib/weather.js`, `lib/types.js` | How each weather condition and each of the 18 types looks; keys match the backend's values |
| `lib/states.js` | The 50 US states for the new-expedition form (the server expects the full state name) |

## Tests

There are no automated front-end tests. See [`TESTING.md`](../docs/TESTING.md) for what is checked
(`npm run lint`, `npm run build`, and the on-request browser QA agent) and what isn't.
