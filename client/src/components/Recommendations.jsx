import { useState } from 'react'
import { Link } from 'react-router'
import api from '../api/client'
import ConfirmDialog from './ConfirmDialog'
import ErrorMessage from './ErrorMessage'
import Modal from './Modal'
import Spinner from './Spinner'
import TeamGrid from './TeamGrid'
import useAction from '../hooks/useAction'
import useGet from '../hooks/useGet'
import { WEATHER } from '../lib/weather'
import { btn, inputCls } from '../lib/styles'

// The recommendation API's flat member ({ roster_id, name, image, pokedex_id, ... }) reshaped into the
// { id, slot, pokemon, move types } shape that TeamGrid already knows how to draw.
const toGridMembers = (members) =>
  members.map((m) => ({
    id: m.roster_id,
    slot: m.slot,
    pokemon: { pokedex_id: m.pokedex_id, name: m.name, image: m.image },
    move_fast_type: m.move_fast_type,
    move_charged_type: m.move_charged_type,
  }))

// One recommended team: its label, name, total score out of 12, the six Pokémon with score bars,
// and a "Use this team" button (or a "Current team" tag). `disabled` greys the button out.
function CandidateCard({ kind, title, name, candidate, boosted, isCurrent, onUse }) {
  const generated = kind === 'generated'
  return (
    <article className={`rounded-2xl p-4 ring-1 ${generated ? 'bg-violet-50/60 ring-violet-200' : 'bg-amber-50/60 ring-amber-200'}`}>
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className={`text-xs font-bold uppercase tracking-wide ${generated ? 'text-violet-600' : 'text-amber-600'}`}>{title}</p>
          <h3 className="text-lg font-bold">{name}</h3>
        </div>
        <div className="text-right">
          <div className="text-2xl font-extrabold leading-none">
            {candidate.total_score}
            <span className="text-sm font-semibold text-slate-400"> / 12</span>
          </div>
          <div className="text-xs text-slate-500">weather score</div>
        </div>
      </div>
      <TeamGrid members={toGridMembers(candidate.members)} size="sm" boosted={boosted} />
      {candidate.notice && <p className="mt-3 rounded-lg bg-white/70 p-2 text-xs text-slate-600">{candidate.notice}</p>}
      <div className="mt-4 flex justify-end">
        {isCurrent ? (
          <span className="rounded-lg bg-emerald-100 px-4 py-2 text-sm font-semibold text-emerald-700">✓ Current team</span>
        ) : (
          <button className={`${btn.primary} disabled:cursor-not-allowed`} disabled={!candidate.complete} onClick={onUse}>Use this team</button>
        )}
      </div>
    </article>
  )
}

// The "Recommended for <weather>" section: GET /api/v1/expeditions/{id}/recommendations/ gives the best
// favorite team and the best generated team. Choosing a favorite PATCHes the expedition's team. Choosing
// the generated team first saves it as a real team (POST /api/v1/teams/), then PATCHes the expedition.
// `onChosen` is called with the updated expedition so the page can show the new team; `currentTeamId`
// marks the card that is already the expedition's team.
export default function Recommendations({ expeditionId, condition, currentTeamId, onChosen }) {
  const { data, error, loading } = useGet(`/v1/expeditions/${expeditionId}/recommendations/`)
  const { busy, message, setMessage, run } = useAction()
  const [confirming, setConfirming] = useState(null) // 'favorite' or 'generated' while a dialog is open
  const [generatedName, setGeneratedName] = useState('')

  const weather = WEATHER[condition]

  if (loading) return <Spinner label="Finding your best teams…" />
  if (error) {
    return <ErrorMessage>Couldn’t load team recommendations right now. Please try again.</ErrorMessage>
  }

  const { favorite, generated, boosted_types: boosted } = data
  const hasFavorite = favorite.members.length > 0
  const hasGenerated = generated.members.length > 0
  const defaultName = `${weather?.label ?? 'Weather'} Team`

  const open = (kind) => {
    setMessage('')
    setGeneratedName(defaultName)
    setConfirming(kind)
  }

  // PATCH the expedition with the chosen team and where it came from.
  const chooseFavorite = () =>
    run(async () => {
      const res = await api.patch(`/v1/expeditions/${expeditionId}/`, { team: favorite.team_id, team_source: 'favorite' })
      onChosen(res.data, `“${favorite.team_name || 'Team'}” chosen`)
      setConfirming(null)
    })

  // Save the generated members as a new team, then put that team on the expedition.
  const chooseGenerated = () =>
    run(async () => {
      const created = await api.post('/v1/teams/', {
        team_name: generatedName.trim() || defaultName,
        members: generated.members.map((m) => ({ roster: m.roster_id, slot: m.slot })),
      })
      const res = await api.patch(`/v1/expeditions/${expeditionId}/`, { team: created.data.id, team_source: 'generated' })
      onChosen(res.data, 'Team saved and chosen')
      setConfirming(null)
    })

  return (
    <section>
      <div className="mb-3">
        <h2 className="text-lg font-bold">Recommended for {weather ? weather.label.toLowerCase() : ''} weather</h2>
        <p className="text-sm text-slate-500">
          Each Pokémon scores up to 2 (green bars): one for each of its move types the weather boosts. A team scores up to 12.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {hasFavorite ? (
          <CandidateCard
            kind="favorite"
            title="From your favorites"
            name={favorite.team_name || 'Favorite team'}
            candidate={favorite}
            boosted={boosted}
            isCurrent={currentTeamId === favorite.team_id}
            onUse={() => open('favorite')}
          />
        ) : (
          <div className="grid place-items-center rounded-2xl border-2 border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
            <div>
              <div className="text-3xl">⭐</div>
              <b className="mt-2 block text-slate-700">{favorite.notice || 'You have no favorite teams yet.'}</b>
              Favorite a complete team and it will be compared here.
              <div className="mt-3"><Link to="/teams" className={btn.secondary}>Go to my teams</Link></div>
            </div>
          </div>
        )}

        {hasGenerated ? (
          <CandidateCard
            kind="generated"
            title="Best from your roster"
            name={defaultName}
            candidate={generated}
            boosted={boosted}
            isCurrent={false}
            onUse={() => open('generated')}
          />
        ) : (
          <div className="grid place-items-center rounded-2xl border-2 border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
            <div>
              <div className="text-3xl">🎒</div>
              <b className="mt-2 block text-slate-700">{generated.notice || 'Add Pokémon to your roster to get a recommended team.'}</b>
              <div className="mt-3"><Link to="/pokemon" className={btn.secondary}>Find Pokémon</Link></div>
            </div>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirming === 'favorite'}
        title={`Use “${favorite.team_name || 'this team'}”?`}
        confirmText="Use this team"
        busy={busy}
        onConfirm={chooseFavorite}
        onCancel={() => setConfirming(null)}
      >
        This team will go on the expedition.
        {message && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}
      </ConfirmDialog>

      <Modal open={confirming === 'generated'} onClose={() => setConfirming(null)}>
        <form
          className="p-6"
          onSubmit={(e) => {
            e.preventDefault()
            chooseGenerated()
          }}
        >
          <h2 className="text-lg font-bold">Use this generated team?</h2>
          <p className="mt-2 text-sm text-slate-600">It will be saved to your Teams so you can find or change it later. Name it if you like:</p>
          <input className={`${inputCls} mt-3`} aria-label="Team name" maxLength={50} value={generatedName} onChange={(e) => setGeneratedName(e.target.value)} />
          {message && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}
          <div className="mt-6 flex justify-end gap-3">
            <button type="button" className={btn.secondary} onClick={() => setConfirming(null)} disabled={busy}>Cancel</button>
            <button className={btn.primary} disabled={busy}>{busy ? 'Saving…' : 'Save and use'}</button>
          </div>
        </form>
      </Modal>
    </section>
  )
}
