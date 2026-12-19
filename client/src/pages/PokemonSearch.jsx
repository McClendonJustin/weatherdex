import { useEffect } from 'react'
import { Link, useSearchParams } from 'react-router'
import ErrorMessage from '../components/ErrorMessage'
import Spinner from '../components/Spinner'
import TypeBadge from '../components/TypeBadge'
import useGet from '../hooks/useGet'
import { btn } from '../lib/styles'

const PAGE_SIZE = 20

// One search result: a linked card with the picture, name, number and type badges.
function ResultCard({ pokemon }) {
  return (
    <Link
      to={`/pokemon/${pokemon.pokedex_id}`}
      className="group block rounded-xl bg-white p-3 text-center shadow-sm ring-1 ring-slate-200 transition hover:ring-sky-300"
    >
      <img
        src={pokemon.image}
        alt={pokemon.name}
        loading="lazy"
        className="mx-auto h-28 w-full object-contain transition group-hover:scale-105"
      />
      <div className="mt-1 text-sm font-semibold">{pokemon.name}</div>
      <div className="text-[11px] text-slate-400">No. {pokemon.pokedex_id}</div>
      <div className="mt-1.5 flex justify-center gap-1">
        {pokemon.types.map((type) => (
          <TypeBadge key={type} type={type} />
        ))}
      </div>
    </Link>
  )
}

// The grid of result cards.
function ResultGrid({ items }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
      {items.map((p) => (
        <ResultCard key={p.pokedex_id} pokemon={p} />
      ))}
    </div>
  )
}

// The Pokémon search page. The header search sends people here as /pokemon?q=...; the page number is
// ?page=. GET /api/v1/pokemon/?search=&page= returns 20 per page. A search with no match is still a
// 200 that carries a message and suggestions; a page past the end is a 404.
export default function PokemonSearch() {
  const [searchParams] = useSearchParams()
  const q = (searchParams.get('q') || '').trim()
  const page = Math.max(1, Number(searchParams.get('page')) || 1)
  // keepPrevious: the current results stay on screen (dimmed) while the next page loads, so paging
  // doesn't swap the whole page for a spinner.
  const { data, error, loading } = useGet('/v1/pokemon/', { search: q, page }, { keepPrevious: true })

  // Back to the top when the page or the search changes (the old content stays on screen now, so the
  // browser no longer ends up at the top by itself).
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [q, page])

  // Builds the address of another page of the same search.
  const pageLink = (n) => `/pokemon?q=${encodeURIComponent(q)}&page=${n}`

  // The spinner is only for the very first load, when there is nothing to show yet.
  if (loading && !data) return <Spinner />

  if (error) {
    const pastEnd = error.response?.status === 404
    return (
      <main className="mx-auto max-w-6xl px-4 py-8">
        {pastEnd ? (
          <div className="rounded-2xl bg-white p-8 text-center shadow-sm ring-1 ring-slate-200">
            <h1 className="text-xl font-bold">That page doesn’t exist</h1>
            <Link to={pageLink(1)} className={`${btn.primary} mt-4`}>Back to the first page</Link>
          </div>
        ) : (
          <ErrorMessage>Couldn’t load Pokémon right now. Please try again.</ErrorMessage>
        )}
      </main>
    )
  }

  const pages = Math.max(1, Math.ceil(data.count / PAGE_SIZE))

  return (
    <main className={`mx-auto max-w-6xl px-4 py-8 transition-opacity ${loading ? 'opacity-50' : ''}`} aria-busy={loading}>
      {data.count > 0 ? (
        <>
          <h1 className="text-2xl font-extrabold">{q ? `Results for “${q}”` : 'Pokédex'}</h1>
          <p className="mb-5 mt-1 text-sm text-slate-500">
            {q ? `${data.count} Pokémon found.` : 'Showing the Pokédex from the start. Search by name or Pokédex number.'}
          </p>
          <ResultGrid items={data.results} />
          {pages > 1 && (
            <nav className="mt-8 flex items-center justify-center gap-3 text-sm" aria-label="Pagination">
              {data.previous && <Link className={btn.secondary} to={pageLink(page - 1)}>← Previous</Link>}
              <span className="text-slate-500">Page {page} of {pages}</span>
              {data.next && <Link className={btn.secondary} to={pageLink(page + 1)}>Next →</Link>}
            </nav>
          )}
        </>
      ) : (
        <>
          <div className="rounded-2xl bg-white p-8 text-center shadow-sm ring-1 ring-slate-200">
            <div className="text-4xl">🔍</div>
            <h1 className="mt-3 text-xl font-bold">No Pokémon found for “{q}”</h1>
            <p className="mt-1 text-sm text-slate-500">Check the spelling, or try a Pokédex number. Here are some to start with:</p>
          </div>
          <div className="mt-6">
            <ResultGrid items={data.suggestions} />
          </div>
        </>
      )}
    </main>
  )
}
