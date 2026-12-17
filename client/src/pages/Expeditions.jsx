import { useState } from 'react'
import { Link } from 'react-router'
import api from '../api/client'
import ConfirmDialog from '../components/ConfirmDialog'
import ErrorMessage from '../components/ErrorMessage'
import ExpeditionCard from '../components/ExpeditionCard'
import Spinner from '../components/Spinner'
import useAction from '../hooks/useAction'
import useGet from '../hooks/useGet'
import { formatWhen } from '../lib/format'
import { btn } from '../lib/styles'
import { useToast } from '../toast/useToast'

// One titled group of expedition cards ("Upcoming" or "Previous") with a dashed box when it is empty.
function Section({ title, items, empty, renderCard }) {
  return (
    <section className="mt-8">
      <h2 className="mb-3 text-lg font-bold">{title}</h2>
      <div className="space-y-4">
        {items.length ? (
          items.map(renderCard)
        ) : (
          <div className="rounded-2xl border-2 border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">{empty}</div>
        )}
      </div>
    </section>
  )
}

// The trainer's expeditions: GET /api/v1/expeditions/ gives { upcoming, past }, and GET /api/v1/teams/
// supplies the team members (an expedition only carries its team's id). The red ✕ buttons stay hidden
// until "Delete an expedition" switches delete mode on; a click opens a confirmation, then DELETE.
export default function Expeditions() {
  const { data, error, loading, setData } = useGet('/v1/expeditions/')
  const { data: teams } = useGet('/v1/teams/')
  const toast = useToast()
  const { busy, message, run } = useAction()
  const [deleteMode, setDeleteMode] = useState(false)
  const [toDelete, setToDelete] = useState(null)

  if (loading) return <Spinner label="Loading your expeditions…" />
  if (error) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8">
        <ErrorMessage>Couldn’t load your expeditions right now. Please try again.</ErrorMessage>
      </main>
    )
  }

  const teamById = new Map((teams ?? []).map((t) => [t.id, t]))

  // DELETE /api/v1/expeditions/{id}/ then drop the card from the page without refetching.
  const confirmDelete = () =>
    run(async () => {
      await api.delete(`/v1/expeditions/${toDelete.id}/`)
      setData((d) => ({
        upcoming: d.upcoming.filter((e) => e.id !== toDelete.id),
        past: d.past.filter((e) => e.id !== toDelete.id),
      }))
      toast('Expedition deleted')
    }).then(() => setToDelete(null))

  const card = (past) => (e) => (
    <ExpeditionCard
      key={e.id}
      expedition={e}
      team={e.team ? teamById.get(e.team) : null}
      past={past}
      deleteMode={deleteMode}
      onDelete={() => setToDelete(e)}
    />
  )

  const nothing = data.upcoming.length === 0 && data.past.length === 0

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold">My expeditions</h1>
          <p className="text-sm text-slate-500">Times are shown in each expedition’s own timezone.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/expeditions/new" className={btn.primary}>+ New expedition</Link>
          {!nothing && (
            <button className={deleteMode ? btn.secondary : btn.danger} onClick={() => setDeleteMode((on) => !on)}>
              {deleteMode ? 'Done deleting' : '− Delete an expedition'}
            </button>
          )}
        </div>
      </div>

      {deleteMode && (
        <div className="mt-4 rounded-xl bg-rose-50 p-3 text-sm font-medium text-rose-800 ring-1 ring-rose-200">
          Delete mode is on. Click the red ✕ on the expedition you want to delete.
        </div>
      )}

      {nothing ? (
        <div className="mt-8 rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
          <div className="text-4xl">🧭</div>
          <h2 className="mt-3 text-lg font-bold">No expeditions yet</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Pick a US city and a time in the next 7 days. We’ll fetch the forecast and recommend a team for the weather.
          </p>
          <Link to="/expeditions/new" className={`${btn.primary} mt-5`}>Plan your first expedition</Link>
        </div>
      ) : (
        <>
          <Section title="Upcoming" items={data.upcoming} empty="No upcoming expeditions. Plan one!" renderCard={card(false)} />
          <Section title="Previous" items={data.past} empty="Nothing here yet." renderCard={card(true)} />
        </>
      )}

      <ConfirmDialog
        open={toDelete !== null}
        title="Delete this expedition?"
        confirmText="Yes, delete it"
        cancelText="No, keep it"
        tone="danger"
        busy={busy}
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      >
        {toDelete && (
          <>
            <b>{toDelete.city}, {toDelete.state}</b>
            <br />
            {formatWhen(toDelete.time)}
            <br />
            <span className="text-slate-500">This can’t be undone.</span>
            {message && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}
          </>
        )}
      </ConfirmDialog>
    </main>
  )
}
