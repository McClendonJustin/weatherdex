import { useState } from 'react'
import { Link } from 'react-router'
import ErrorMessage from '../components/ErrorMessage'
import Spinner from '../components/Spinner'
import TypeBadge from '../components/TypeBadge'
import useGet from '../hooks/useGet'
import { btn, inputCls } from '../lib/styles'
import { TYPE_LIST, cap } from '../lib/types'

// Circle colors for duplicate numbers; each species that has duplicates gets the next color in the list
// (written out in full so Tailwind sees the class names). All are dark enough for white numbers.
const DUPE_COLORS = ['bg-rose-600', 'bg-sky-600', 'bg-emerald-600', 'bg-amber-700', 'bg-violet-600', 'bg-teal-700', 'bg-fuchsia-600', 'bg-indigo-600']

// One Pokémon the trainer owns. Clicking opens its details page in "update or remove" mode.
// `dupe` is { number, color } when the trainer owns this species more than once (duplicates are allowed):
// a small colored circle with the number is shown next to the name. It is null for a species owned once.
function RosterCard({ entry, dupe }) {
  const { pokemon } = entry
  const move = (label, type) => (
    <div className="flex items-center justify-between gap-1">
      <dt className="text-slate-500">{label}</dt>
      <dd>{type ? <TypeBadge type={type} /> : <span className="text-slate-400">unset</span>}</dd>
    </div>
  )
  return (
    <Link
      to={`/pokemon/${entry.pokedex_id}?roster=${entry.id}`}
      className="block rounded-xl bg-white p-3 text-center shadow-sm ring-1 ring-slate-200 transition hover:ring-sky-300"
    >
      <img src={pokemon.image} alt={pokemon.name} loading="lazy" className="mx-auto h-28 w-full object-contain" />
      <div className="mt-1 text-sm font-semibold">
        {pokemon.name}
        {dupe && (
          <span
            title={`Copy ${dupe.number} of ${pokemon.name}`}
            aria-label={`Copy ${dupe.number}`}
            className={`ml-1.5 inline-grid h-5 min-w-5 place-items-center rounded-full px-1 align-middle text-[11px] font-bold text-white ${dupe.color}`}
          >
            {dupe.number}
          </span>
        )}
      </div>
      <div className="text-[11px] text-slate-400">No. {entry.pokedex_id}</div>
      <dl className="mt-2 space-y-1 text-left text-[11px]">
        {move('Fast', entry.move_fast_type)}
        {move('Charged', entry.move_charged_type)}
      </dl>
    </Link>
  )
}

// The trainer's roster: GET /api/v1/roster/ returns every entry at once (no paging), so filtering
// by name and by move type happens here in the browser.
export default function Roster() {
  const { data: roster, error, loading } = useGet('/v1/roster/')
  const [nameFilter, setNameFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')

  if (loading) return <Spinner label="Loading your roster…" />
  if (error) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8">
        <ErrorMessage>Couldn’t load your roster right now. Please try again.</ErrorMessage>
      </main>
    )
  }

  // Work out the duplicate circles from the whole roster (not the filtered list, so filtering never
  // renumbers anything): count each species, then give every copy of a species owned more than once
  // its number (1, 2, 3 in roster order) and that species' color. Deleting a copy renumbers the rest
  // on the next load because the roster is fetched again.
  const perSpecies = {}
  for (const e of roster) perSpecies[e.pokedex_id] = (perSpecies[e.pokedex_id] || 0) + 1
  const colorOf = {}
  const copySoFar = {}
  const dupeOf = new Map()
  for (const e of roster) {
    if (perSpecies[e.pokedex_id] < 2) continue
    colorOf[e.pokedex_id] ??= DUPE_COLORS[Object.keys(colorOf).length % DUPE_COLORS.length]
    copySoFar[e.pokedex_id] = (copySoFar[e.pokedex_id] || 0) + 1
    dupeOf.set(e.id, { number: copySoFar[e.pokedex_id], color: colorOf[e.pokedex_id] })
  }

  const shown = roster.filter(
    (e) =>
      (!nameFilter || e.pokemon.name.toLowerCase().includes(nameFilter.toLowerCase())) &&
      (!typeFilter || e.move_fast_type === typeFilter || e.move_charged_type === typeFilter),
  )

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold">
            My roster <span className="text-slate-400">({roster.length})</span>
          </h1>
          <p className="text-sm text-slate-500">Every Pokémon you own, with its fast and charged move type.</p>
        </div>
        <Link to="/pokemon" className={btn.primary}>+ Add Pokémon</Link>
      </div>

      {roster.length === 0 ? (
        <div className="mt-6 rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
          <div className="text-4xl">🎒</div>
          <h2 className="mt-3 text-lg font-bold">Your roster is empty</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Add the Pokémon you own. Once you have some, Weatherdex can recommend teams for any weather.
          </p>
          <Link to="/pokemon" className={`${btn.primary} mt-5`}>Find Pokémon to add</Link>
        </div>
      ) : (
        <>
          <div className="my-5 flex flex-wrap gap-3">
            <div className="w-full sm:w-64">
              <label className="sr-only" htmlFor="filter-name">Filter by name</label>
              <input id="filter-name" className={inputCls} placeholder="Filter by name" value={nameFilter} onChange={(e) => setNameFilter(e.target.value)} />
            </div>
            <div className="w-full sm:w-48">
              <label className="sr-only" htmlFor="filter-type">Filter by move type</label>
              <select id="filter-type" className={inputCls} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
                <option value="">Any move type</option>
                {TYPE_LIST.map((t) => (
                  <option key={t} value={t}>{cap(t)}</option>
                ))}
              </select>
            </div>
          </div>

          {shown.length ? (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
              {shown.map((e) => (
                <RosterCard key={e.id} entry={e} dupe={dupeOf.get(e.id) ?? null} />
              ))}
            </div>
          ) : (
            <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500 ring-1 ring-slate-200">
              No one in your roster matches that filter.
            </div>
          )}
        </>
      )}
    </main>
  )
}
