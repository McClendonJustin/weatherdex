import { Link } from 'react-router'
import useGet from '../hooks/useGet'
import { MAX_POKEDEX_ID } from '../lib/pokedex'
import { btn } from '../lib/styles'

// One side of the Prev/Next bar: a link to the neighbouring Pokédex entry that shows its picture,
// number and name. It asks for that Pokémon itself (GET /api/v1/pokemon/{id}/), so the bar fills in
// by itself and the rest of the page never waits for it. If the lookup fails the link still works and
// just shows the number.
function Neighbor({ id, direction }) {
  // cache: true shares the remembered answer with the details page, so a Pokémon you have already
  // opened (or walked past) isn't requested again.
  const { data: pokemon } = useGet(`/v1/pokemon/${id}/`, undefined, { cache: true })
  const previous = direction === 'previous'
  const name = pokemon?.name
  return (
    <Link
      to={`/pokemon/${id}`}
      aria-label={`${previous ? 'Previous' : 'Next'} Pokémon: ${name ? `${name}, ` : ''}number ${id}`}
      className={`${btn.secondary} min-w-0 !gap-3 !px-3 !py-1.5 ${previous ? '' : 'flex-row-reverse text-right'}`}
    >
      <span aria-hidden="true" className="text-lg leading-none text-slate-400">{previous ? '←' : '→'}</span>
      {/* The little picture is hidden on very small screens so the name has room to show in full. */}
      {pokemon ? (
        <img src={pokemon.image} alt="" loading="lazy" className="hidden h-9 w-9 shrink-0 object-contain sm:block" />
      ) : (
        <span aria-hidden="true" className="hidden h-9 w-9 shrink-0 animate-pulse rounded-full bg-slate-100 sm:block" />
      )}
      <span className="min-w-0 leading-tight">
        <span className="block text-[11px] font-medium text-slate-400">No. {id}</span>
        <span className="block truncate">{name || '…'}</span>
      </span>
    </Link>
  )
}

// Shown in place of a Neighbor at the ends of the Pokédex (before #1 and after #1025), so the other
// button stays on its own side of the bar.
function Edge({ children }) {
  return (
    <span aria-disabled="true" className="rounded-lg px-3 py-2 text-sm font-medium text-slate-300">
      {children}
    </span>
  )
}

// The Previous / Next bar at the top of a Pokémon's page, for browsing the Pokédex in order. `id` is
// the number of the Pokémon on the page. Used by pages/PokemonDetail.jsx.
export default function PokemonNav({ id }) {
  return (
    <nav aria-label="Browse the Pokédex" className="mb-6 flex items-center justify-between gap-3">
      {id > 1 ? <Neighbor id={id - 1} direction="previous" /> : <Edge>← Start of the Pokédex</Edge>}
      {id < MAX_POKEDEX_ID ? <Neighbor id={id + 1} direction="next" /> : <Edge>End of the Pokédex →</Edge>}
    </nav>
  )
}
