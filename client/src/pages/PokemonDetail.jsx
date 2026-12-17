import { Link, useParams, useSearchParams } from 'react-router'
import { useAuth } from '../auth/useAuth'
import ErrorMessage from '../components/ErrorMessage'
import RosterPanel from '../components/RosterPanel'
import Spinner from '../components/Spinner'
import TypeBadge from '../components/TypeBadge'
import useGet from '../hooks/useGet'
import { btn } from '../lib/styles'

// The details page for one Pokémon: GET /api/v1/pokemon/{id}/ (public). Signed-out visitors see a
// "sign in to add it" prompt. Signed-in trainers get the roster panel underneath: add it, or (when
// the address has ?roster=<id>, as links from the Roster page do) update or remove that entry.
export default function PokemonDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const [searchParams] = useSearchParams()
  const rosterId = Number(searchParams.get('roster')) || null
  const { data: pokemon, error, loading } = useGet(`/v1/pokemon/${id}/`)

  if (loading) return <Spinner />

  if (error) {
    const notFound = error.response?.status === 404
    return (
      <main className="mx-auto max-w-3xl px-4 py-12 text-center">
        {notFound ? (
          <>
            <h1 className="text-2xl font-bold">No Pokémon with that number</h1>
            <p className="mt-2 text-slate-500">Try searching by name instead.</p>
            <Link to="/pokemon" className={`${btn.primary} mt-6`}>Browse the Pokédex</Link>
          </>
        ) : (
          <ErrorMessage>Couldn’t load this Pokémon right now. Please try again.</ErrorMessage>
        )}
      </main>
    )
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <div className="grid gap-8 md:grid-cols-[minmax(0,320px)_1fr]">
        <div className="rounded-3xl bg-gradient-to-b from-sky-50 to-white p-6 ring-1 ring-slate-200">
          <img src={pokemon.image_full} alt={pokemon.name} className="mx-auto aspect-square w-full max-w-72 object-contain" />
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-400">No. {pokemon.pokedex_id}</p>
          <h1 className="text-4xl font-extrabold">{pokemon.name}</h1>
          <p className="mt-1 text-slate-500">{pokemon.genus || 'Pokémon'}</p>
          <div className="mt-3 flex gap-2">
            {pokemon.types.map((type) => (
              <TypeBadge key={type} type={type} className="px-3 py-1 text-sm" />
            ))}
          </div>
          {pokemon.description && (
            <p className="mt-5 max-w-prose leading-relaxed text-slate-700">{pokemon.description}</p>
          )}

          {!user && (
            <div className="mt-6 rounded-2xl bg-sky-50 p-5 ring-1 ring-sky-100">
              <h2 className="font-bold text-sky-900">Want {pokemon.name} on your team?</h2>
              <p className="mt-1 text-sm text-sky-800">Sign in to add it to your roster and choose its move types.</p>
              <Link to="/sign-in" className={`${btn.primary} mt-3`}>Sign in / Sign up</Link>
            </div>
          )}
        </div>
      </div>

      {user && <RosterPanel pokemon={pokemon} rosterId={rosterId} />}
    </main>
  )
}
