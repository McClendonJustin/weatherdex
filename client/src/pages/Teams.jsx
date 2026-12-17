import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import api from '../api/client'
import CompleteChip from '../components/CompleteChip'
import ErrorMessage from '../components/ErrorMessage'
import FavoriteButton from '../components/FavoriteButton'
import Modal from '../components/Modal'
import Spinner from '../components/Spinner'
import TeamGrid, { TEAM_SIZE } from '../components/TeamGrid'
import useAction from '../hooks/useAction'
import useGet from '../hooks/useGet'
import { btn, inputCls } from '../lib/styles'
import { useToast } from '../toast/useToast'

// The colored left edge of each team card. A Team has no color field, so the front end cycles through these.
const ACCENTS = ['border-l-rose-400', 'border-l-emerald-400', 'border-l-sky-400', 'border-l-violet-400', 'border-l-amber-400', 'border-l-teal-400']

// Favorites first, then oldest first (the same order the API uses).
const sortTeams = (teams) => [...teams].sort((a, b) => Number(b.is_favorite) - Number(a.is_favorite) || a.id - b.id)

// The trainer's teams: GET /api/v1/teams/ (members and a live `complete` flag come with each team) and
// GET /api/v1/roster/ (only to know how many Pokémon make a full team: six, or fewer if you own fewer).
export default function Teams() {
  const { data: teams, error, loading, setData } = useGet('/v1/teams/')
  const { data: roster } = useGet('/v1/roster/')
  const navigate = useNavigate()
  const toast = useToast()
  const { busy, message, setMessage, run } = useAction()
  const [creating, setCreating] = useState(false)
  const [newName, setNewName] = useState('')

  if (loading) return <Spinner label="Loading your teams…" />
  if (error) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8">
        <ErrorMessage>Couldn’t load your teams right now. Please try again.</ErrorMessage>
      </main>
    )
  }

  const fullSize = Math.min(TEAM_SIZE, roster ? roster.length : TEAM_SIZE)

  // PATCH /api/v1/teams/{id}/ with is_favorite: flips the star and re-sorts the list right away.
  const toggleFavorite = (team) =>
    run(async () => {
      const res = await api.patch(`/v1/teams/${team.id}/`, { is_favorite: !team.is_favorite })
      setData((list) => sortTeams(list.map((t) => (t.id === team.id ? res.data : t))))
      toast(res.data.is_favorite ? `“${res.data.team_name || 'Team'}” is now a favorite` : `“${res.data.team_name || 'Team'}” removed from favorites`)
    })

  // POST /api/v1/teams/ creates an empty team, then we open it so Pokémon can be added.
  const createTeam = (e) => {
    e.preventDefault()
    run(async () => {
      const res = await api.post('/v1/teams/', { team_name: newName.trim() || 'New team' })
      toast('Team created')
      navigate(`/teams/${res.data.id}`)
    })
  }

  const openCreate = () => {
    setNewName('')
    setMessage('')
    setCreating(true)
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold">My teams</h1>
          <p className="text-sm text-slate-500">Favorites are shown first.</p>
        </div>
        <button className={btn.primary} onClick={openCreate}>+ New team</button>
      </div>

      <div className="mt-4 rounded-xl bg-sky-50 p-4 text-sm text-sky-900 ring-1 ring-sky-100">
        <b>What’s a complete team?</b> Six Pokémon, or every Pokémon you own if you have fewer than six. An expedition
        can only use a complete team.
      </div>

      {message && !creating && <div className="mt-4"><ErrorMessage>{message}</ErrorMessage></div>}

      {teams.length === 0 ? (
        <div className="mt-6 rounded-2xl bg-white p-10 text-center shadow-sm ring-1 ring-slate-200">
          <div className="text-4xl">🛡️</div>
          <h2 className="mt-3 text-lg font-bold">No teams yet</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Create a team from the Pokémon on your roster. A complete one can be used on an expedition.
          </p>
          <button className={`${btn.primary} mt-5`} onClick={openCreate}>Create your first team</button>
        </div>
      ) : (
        <div className="mt-6 space-y-4">
          {teams.map((team, i) => (
            <article
              key={team.id}
              className={`rounded-2xl border-l-8 bg-white p-4 shadow-sm ring-1 ring-slate-200 ${ACCENTS[i % ACCENTS.length]}`}
            >
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-lg font-bold">{team.team_name || `Team ${team.id}`}</h2>
                  <CompleteChip complete={team.complete} missing={Math.max(0, fullSize - team.members.length)} />
                </div>
                <div className="flex items-center gap-2">
                  <FavoriteButton on={team.is_favorite} onClick={() => toggleFavorite(team)} disabled={busy} />
                  <Link to={`/teams/${team.id}`} className={`${btn.secondary} !px-3 !py-1 !text-xs`}>Edit team</Link>
                </div>
              </div>
              <TeamGrid members={team.members} size="sm" />
            </article>
          ))}
        </div>
      )}

      <Modal open={creating} onClose={() => setCreating(false)}>
        <form onSubmit={createTeam} className="p-6">
          <h2 className="text-lg font-bold text-slate-900">New team</h2>
          <p className="mt-1 text-sm text-slate-500">Give it a name. You can change it later and add Pokémon next.</p>
          <label htmlFor="new-team-name" className="mt-4 mb-1 block text-sm font-medium text-slate-700">Team name</label>
          <input
            id="new-team-name"
            className={inputCls}
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            maxLength={50}
            placeholder="New team"
          />
          {message && creating && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}
          <div className="mt-6 flex justify-end gap-3">
            <button type="button" className={btn.secondary} onClick={() => setCreating(false)} disabled={busy}>Cancel</button>
            <button className={btn.primary} disabled={busy}>{busy ? 'Creating…' : 'Create team'}</button>
          </div>
        </form>
      </Modal>
    </main>
  )
}
