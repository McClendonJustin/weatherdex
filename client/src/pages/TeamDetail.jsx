import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import api from '../api/client'
import ConfirmDialog from '../components/ConfirmDialog'
import ErrorMessage from '../components/ErrorMessage'
import FavoriteButton from '../components/FavoriteButton'
import Modal from '../components/Modal'
import MemberEditModal from '../components/MemberEditModal'
import MoveDots from '../components/MoveDots'
import PokemonTile from '../components/PokemonTile'
import Spinner from '../components/Spinner'
import TeamGrid, { TEAM_SIZE } from '../components/TeamGrid'
import useAction from '../hooks/useAction'
import useGet from '../hooks/useGet'
import { btn, inputCls } from '../lib/styles'
import { useToast } from '../toast/useToast'

// One team: rename it, favorite it, fill or empty its six slots from the roster, copy it or delete it.
// GET /api/v1/teams/{id}/ loads it, and every change is saved to the server as soon as it is made.
export default function TeamDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { data: team, error, loading, refresh, setData } = useGet(`/v1/teams/${id}/`)
  const { data: roster } = useGet('/v1/roster/')
  const { busy, message, run } = useAction()
  const [editingName, setEditingName] = useState(false)
  const [draftName, setDraftName] = useState('')
  const [pickSlot, setPickSlot] = useState(null) // the empty slot the roster picker is filling, or null when closed
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [editing, setEditing] = useState(null) // the team member whose move types are being edited, or null when closed

  if (loading) return <Spinner label="Loading team…" />
  if (error) {
    const notFound = error.response?.status === 404
    return (
      <main className="mx-auto max-w-3xl px-4 py-12 text-center">
        {notFound ? (
          <>
            <h1 className="text-2xl font-bold">Team not found</h1>
            <p className="mt-2 text-slate-500">It may have been deleted.</p>
            <Link to="/teams" className={`${btn.primary} mt-6`}>Back to my teams</Link>
          </>
        ) : (
          <ErrorMessage>Couldn’t load this team right now. Please try again.</ErrorMessage>
        )}
      </main>
    )
  }

  const name = team.team_name || `Team ${team.id}`
  const ownedCount = roster ? roster.length : 0
  const fullSize = Math.min(TEAM_SIZE, ownedCount)
  const missing = Math.max(0, fullSize - team.members.length)
  const onTeam = new Set(team.members.map((m) => m.roster))

  // PATCH /api/v1/teams/{id}/ : the server sends back the updated team, so no refetch is needed.
  const patch = (changes, doneMessage) =>
    run(async () => {
      const res = await api.patch(`/v1/teams/${team.id}/`, changes)
      setData(() => res.data)
      if (doneMessage) toast(doneMessage)
    })

  // Saves the new name and closes the editor, but only if the server accepted it.
  const saveName = async (e) => {
    e.preventDefault()
    const next = draftName.trim()
    if (!next) return
    if (await patch({ team_name: next }, 'Team renamed')) setEditingName(false)
  }

  const startRename = () => {
    setDraftName(team.team_name)
    setEditingName(true)
  }

  // POST /api/v1/teams/{id}/members/ puts a roster entry into the slot that was clicked.
  const addMember = (entry) => {
    const slot = pickSlot
    setPickSlot(null)
    run(async () => {
      await api.post(`/v1/teams/${team.id}/members/`, { roster: entry.id, slot })
      toast(`${entry.pokemon.name} added`)
      refresh()
    })
  }

  // DELETE /api/v1/teams/{id}/members/{member_id}/ empties that slot.
  const removeMember = (member) =>
    run(async () => {
      await api.delete(`/v1/teams/${team.id}/members/${member.id}/`)
      toast(`${member.pokemon.name} removed from the team`)
      refresh()
    })

  // POST /api/v1/teams/ with the same members in one request makes an independent copy.
  const saveCopy = () =>
    run(async () => {
      const copyName = `${name.slice(0, 43)} (copy)`
      const res = await api.post('/v1/teams/', {
        team_name: copyName,
        members: team.members.map((m) => ({ roster: m.roster, slot: m.slot })),
      })
      toast(`Saved a copy: “${copyName}”`)
      navigate(`/teams/${res.data.id}`)
    })

  // DELETE /api/v1/teams/{id}/ : expeditions that used this team keep working but show no team.
  const deleteTeam = () =>
    run(async () => {
      await api.delete(`/v1/teams/${team.id}/`)
      toast('Team deleted')
      navigate('/teams')
    })

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <Link to="/teams" className="text-sm font-medium text-sky-700 hover:underline">← All teams</Link>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        {editingName ? (
          <form onSubmit={saveName} className="flex items-center gap-2">
            <input
              value={draftName}
              onChange={(e) => setDraftName(e.target.value)}
              onKeyDown={(e) => e.key === 'Escape' && setEditingName(false)}
              maxLength={50}
              aria-label="Team name"
              autoFocus
              className={`${inputCls} !w-64 !text-xl !font-bold`}
            />
            <button className={btn.primary} disabled={busy}>Save</button>
          </form>
        ) : (
          <div className="flex items-center gap-2">
            <h1 className="text-3xl font-extrabold">{name}</h1>
            <button
              onClick={startRename}
              aria-label="Rename team"
              className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              ✏️
            </button>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2">
          <FavoriteButton on={team.is_favorite} onClick={() => patch({ is_favorite: !team.is_favorite })} disabled={busy} />
          <button className={btn.secondary} onClick={saveCopy} disabled={busy || team.members.length === 0}>Save as new team</button>
          <button className={btn.danger} onClick={() => setConfirmDelete(true)} disabled={busy}>Delete team</button>
        </div>
      </div>

      <div className="mt-3">
        {team.complete ? (
          <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-700">✓ Complete: ready for expeditions</span>
        ) : (
          <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
            Needs {missing} more Pokémon (you own {ownedCount}, so a full team is {fullSize})
          </span>
        )}
      </div>

      {message && <div className="mt-4"><ErrorMessage>{message}</ErrorMessage></div>}

      <div className="mt-6">
        <TeamGrid members={team.members} onAdd={setPickSlot} onRemove={removeMember} onEdit={setEditing} />
      </div>
      <p className="mt-3 text-xs text-slate-500">Each change is saved as you make it. Click a Pokémon to change its move types.</p>

      <Modal open={pickSlot !== null} onClose={() => setPickSlot(null)} width="44rem">
        <div className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold">Add from your roster</h2>
            <button className={`${btn.secondary} !px-3 !py-1`} onClick={() => setPickSlot(null)}>Close</button>
          </div>
          {roster && roster.length > 0 ? (
            <>
              <p className="mb-3 text-sm text-slate-500">Pokémon already on this team are greyed out.</p>
              <div className="grid max-h-[60vh] grid-cols-2 gap-2 overflow-y-auto sm:grid-cols-3 md:grid-cols-4">
                {roster.map((entry) => (
                  <PokemonTile key={entry.id} pokemon={entry.pokemon} size="sm" disabled={onTeam.has(entry.id)} onClick={() => addMember(entry)}>
                    <MoveDots fast={entry.move_fast_type} charged={entry.move_charged_type} />
                  </PokemonTile>
                ))}
              </div>
            </>
          ) : (
            <p className="py-6 text-center text-sm text-slate-500">
              Your roster is empty. <Link to="/pokemon" className="font-semibold text-sky-700 underline">Find Pokémon to add</Link> first.
            </p>
          )}
        </div>
      </Modal>

      <MemberEditModal member={editing} onClose={() => setEditing(null)} onSaved={refresh} />

      <ConfirmDialog
        open={confirmDelete}
        title={`Delete “${name}”?`}
        confirmText="Delete team"
        tone="danger"
        busy={busy}
        onConfirm={deleteTeam}
        onCancel={() => setConfirmDelete(false)}
      >
        Expeditions that use this team will keep working but will show no team.
      </ConfirmDialog>
    </main>
  )
}
