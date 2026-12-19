import { useEffect } from 'react'
import { Link } from 'react-router'
import useGet, { remember } from '../hooks/useGet'

// A small right-pointing arrow drawn between a Pokémon and the one it evolves into.
function Arrow() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="h-5 w-5 shrink-0 text-slate-400" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 12h14" />
      <path d="m13 6 6 6-6 6" />
    </svg>
  )
}

// One Pokémon in the family: its picture in a circle. The one whose page we are on gets a colored ring
// and is not a link; every other one links to its own page. The name is the picture's alt text and tooltip.
function Member({ member, current }) {
  const picture = <img src={member.image} alt={member.name} title={member.name} loading="lazy" className="h-full w-full object-contain" />
  const circle = 'grid h-16 w-16 shrink-0 place-items-center rounded-full bg-white p-1.5 sm:h-20 sm:w-20'
  if (current) {
    return <span aria-current="page" className={`${circle} ring-4 ring-sky-400`}>{picture}</span>
  }
  return (
    <Link to={`/pokemon/${member.pokedex_id}`} className={`${circle} ring-1 ring-slate-200 transition hover:ring-2 hover:ring-sky-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500`}>
      {picture}
    </Link>
  )
}

// The evolution family of the Pokémon on the details page, as a row of pictures:
// Bulbasaur › Ivysaur › Venusaur, or Eevee › its eight evolutions. GET /api/v1/pokemon/{id}/evolutions/
// gives the family in drawing order with a `depth` for each (0 = first form, 1 = what it evolves into...).
// An arrow is drawn only where a Pokémon evolves straight from the one before it (its depth is one more),
// so a branching family like Wurmple reads "Wurmple › Silcoon › Beautifly   Cascoon › Dustox".
// Nothing is shown while loading, when the Pokémon doesn't evolve (the list is empty) or if the lookup
// fails: the rest of the page doesn't depend on it. Used by pages/PokemonDetail.jsx.
export default function EvolutionChain({ id }) {
  // cache + keepPrevious: moving within a family keeps the row on screen and, below, reuses the answer.
  const { data } = useGet(`/v1/pokemon/${id}/evolutions/`, undefined, { keepPrevious: true, cache: true })
  const family = data?.evolutions

  // Every member of a family gets this same answer, so save it for all of them. Going from Bulbasaur to
  // Ivysaur to Venusaur then makes one /evolutions/ request in total, not three.
  useEffect(() => {
    family?.forEach((member) => remember(`/v1/pokemon/${member.pokedex_id}/evolutions/`, data))
  }, [data, family])
  if (!family || family.length === 0) return null

  return (
    <nav aria-label="Evolution family" className="mt-6">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-3">
        {family.map((member, i) => {
          const evolvesFromPrevious = i > 0 && member.depth === family[i - 1].depth + 1
          return (
            <li key={member.pokedex_id} className={`flex items-center gap-2 ${i > 0 && !evolvesFromPrevious ? 'ml-6' : ''}`}>
              {evolvesFromPrevious && <Arrow />}
              <Member member={member} current={member.pokedex_id === id} />
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
