import { Link } from 'react-router'
import ErrorMessage from './ErrorMessage'
import ExpeditionCard from './ExpeditionCard'
import Spinner from './Spinner'
import useGet from '../hooks/useGet'
import { btn } from '../lib/styles'

// The signed-in Home page's own expeditions: all upcoming ones, then the two most recent previous ones.
// GET /api/v1/expeditions/ gives { upcoming, past }; GET /api/v1/teams/ supplies each team's members,
// because an expedition only carries its team's id. Cards link to the expedition's page.
export default function HomeExpeditions() {
  const { data, error, loading } = useGet('/v1/expeditions/')
  const { data: teams } = useGet('/v1/teams/')

  if (loading) return <Spinner label="Loading your expeditions…" />
  if (error) return <ErrorMessage>Couldn’t load your expeditions right now.</ErrorMessage>

  const teamById = new Map((teams ?? []).map((t) => [t.id, t]))
  const card = (past) => (e) => (
    <ExpeditionCard key={e.id} expedition={e} team={e.team ? teamById.get(e.team) : null} past={past} />
  )
  const previous = data.past.slice(0, 2)

  return (
    <>
      <section className="mt-10">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <h2 className="text-xl font-bold">Upcoming</h2>
          <Link to="/expeditions/new" className={btn.primary}>+ Plan a new expedition</Link>
        </div>
        <div className="space-y-4">
          {data.upcoming.length ? (
            data.upcoming.map(card(false))
          ) : (
            <div className="rounded-2xl border-2 border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              No upcoming expeditions. Plan one!
            </div>
          )}
        </div>
      </section>

      {previous.length > 0 && (
        <section className="mt-10">
          <div className="mb-3 flex items-end justify-between">
            <h2 className="text-xl font-bold">Previous</h2>
            <Link to="/expeditions" className="text-sm font-semibold text-sky-700 hover:underline">All expeditions →</Link>
          </div>
          <div className="space-y-4">{previous.map(card(true))}</div>
        </section>
      )}
    </>
  )
}
