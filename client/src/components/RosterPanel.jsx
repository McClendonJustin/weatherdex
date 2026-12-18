import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import api from '../api/client'
import useGet from '../hooks/useGet'
import { parseApiError } from '../lib/errors'
import { btn } from '../lib/styles'
import { useToast } from '../toast/useToast'
import ConfirmDialog from './ConfirmDialog'
import ErrorMessage from './ErrorMessage'
import Spinner from './Spinner'
import TypePicker from './TypePicker'

// The form itself. With no `entry` it adds a new roster entry; with an `entry` it edits that one
// (update or remove). The parent gives it a `key`, so it starts fresh whenever the entry changes.
function Editor({ pokemon, entry, copies, teamNames, reload }) {
  const navigate = useNavigate()
  const toast = useToast()
  const [fast, setFast] = useState(entry?.move_fast_type ?? null)
  const [charged, setCharged] = useState(entry?.move_charged_type ?? null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [confirmRemove, setConfirmRemove] = useState(false)
  // Adding a Pokémon the trainer already owns (no entry open): the header box says so instead of the
  // usual "Add ... to your roster" heading and explanation, and links to each copy to edit it.
  const ownsOthers = !entry && copies.length > 0

  // Runs an API call, shows any error, and always un-busies the buttons afterwards.
  const run = async (action) => {
    setBusy(true)
    setMessage('')
    try {
      await action()
    } catch (err) {
      setMessage(parseApiError(err).message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  // POST /api/v1/roster/ : adds this Pokémon (the same species can be added more than once).
  // Afterwards we reload the roster and switch this page to the new entry's "Update" view.
  const add = () =>
    run(async () => {
      const res = await api.post('/v1/roster/', { pokedex_id: pokemon.pokedex_id, move_fast_type: fast, move_charged_type: charged })
      toast(`${pokemon.name} added to your roster`)
      reload()
      navigate(`/pokemon/${pokemon.pokedex_id}?roster=${res.data.id}`, { replace: true })
    })

  // PATCH /api/v1/roster/{id}/ : changes only the move types (the species can't change).
  const update = () =>
    run(async () => {
      await api.patch(`/v1/roster/${entry.id}/`, { move_fast_type: fast, move_charged_type: charged })
      toast('Roster entry updated')
      reload()
    })

  // DELETE /api/v1/roster/{id}/ : the backend also takes it off any teams it was on.
  const remove = () =>
    run(async () => {
      await api.delete(`/v1/roster/${entry.id}/`)
      toast(`${pokemon.name} removed`)
      navigate('/roster')
    })

  return (
    <section className="mt-8 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        {ownsOthers ? (
          <div className="rounded-lg bg-sky-50 p-3 text-sm text-sky-900 ring-1 ring-sky-100">
            <h2 className="sr-only">Add another {pokemon.name} to your roster</h2>
            You already own {copies.length} {pokemon.name}. You can add another, or edit one:{' '}
            {copies.map((c, i) => (
              <span key={c.id}>
                {i > 0 && ', '}
                <Link to={`/pokemon/${pokemon.pokedex_id}?roster=${c.id}`} className="font-semibold underline">
                  #{i + 1}
                </Link>{' '}
                ({[c.move_fast_type, c.move_charged_type].filter(Boolean).join(' / ') || 'no moves set'})
              </span>
            ))}
          </div>
        ) : (
          <div>
            <h2 className="text-lg font-bold">{entry ? `Your ${pokemon.name}` : `Add ${pokemon.name} to your roster`}</h2>
            <p className="text-sm text-slate-500">
              Pick the move type of its fast and charged move. They decide how well it scores in each weather. Optional,
              and you can change them later.
            </p>
          </div>
        )}
        {entry && (
          <p className="text-sm text-slate-500">
            On teams:{' '}
            {entry.teams.length
              ? entry.teams.map((id, i) => (
                  <span key={id}>
                    {i > 0 && ', '}
                    <Link to={`/teams/${id}`} className="font-semibold text-sky-700 hover:underline">
                      {teamNames[id] || `Team ${id}`}
                    </Link>
                  </span>
                ))
              : 'none'}
          </p>
        )}
      </div>

      {message && <div className="mb-4"><ErrorMessage>{message}</ErrorMessage></div>}

      <div className="grid gap-8 md:grid-cols-2">
        <TypePicker label="Fast move type" value={fast} onChange={setFast} />
        <TypePicker label="Charged move type" value={charged} onChange={setCharged} />
      </div>

      <div className="mt-6 flex flex-wrap gap-3 border-t border-slate-100 pt-5">
        {entry ? (
          <>
            <button className={btn.primary} onClick={update} disabled={busy}>Update roster entry</button>
            <button className={btn.danger} onClick={() => setConfirmRemove(true)} disabled={busy}>Remove from roster</button>
          </>
        ) : (
          <button className={btn.primary} onClick={add} disabled={busy}>{busy ? 'Adding…' : 'Add to roster'}</button>
        )}
      </div>

      <ConfirmDialog
        open={confirmRemove}
        title={`Remove ${pokemon.name} from your roster?`}
        confirmText="Remove"
        tone="danger"
        busy={busy}
        onConfirm={remove}
        onCancel={() => setConfirmRemove(false)}
      >
        It will also be taken off any teams it is on. Teams that fall below the required size will be marked
        incomplete.
      </ConfirmDialog>
    </section>
  )
}

// The signed-in part of the Pokémon details page. It loads the trainer's roster (GET /api/v1/roster/)
// and their teams (for the team names), then decides: if the address has ?roster=<id> for one of
// their entries it edits that entry, otherwise it adds a new one.
export default function RosterPanel({ pokemon, rosterId }) {
  const { data: roster, error, loading, reload } = useGet('/v1/roster/')
  const { data: teams } = useGet('/v1/teams/')

  if (loading) return <Spinner label="Loading your roster…" />
  if (error) return <div className="mt-8"><ErrorMessage>Couldn’t load your roster right now.</ErrorMessage></div>

  const copies = roster.filter((e) => e.pokedex_id === pokemon.pokedex_id)
  const entry = rosterId ? copies.find((e) => e.id === rosterId) ?? null : null
  const teamNames = Object.fromEntries((teams ?? []).map((t) => [t.id, t.team_name || `Team ${t.id}`]))

  return <Editor key={entry?.id ?? 'new'} pokemon={pokemon} entry={entry} copies={copies} teamNames={teamNames} reload={reload} />
}
