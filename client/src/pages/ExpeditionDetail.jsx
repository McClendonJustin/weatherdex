import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import api from '../api/client'
import CompleteChip from '../components/CompleteChip'
import ConfirmDialog from '../components/ConfirmDialog'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import Recommendations from '../components/Recommendations'
import SourceChip from '../components/SourceChip'
import Spinner from '../components/Spinner'
import TeamGrid from '../components/TeamGrid'
import TypeBadge from '../components/TypeBadge'
import useAction from '../hooks/useAction'
import useGet from '../hooks/useGet'
import { parseApiError } from '../lib/errors'
import { formatWhen } from '../lib/format'
import { scoreOf } from '../lib/score'
import { US_STATES } from '../lib/states'
import { btn, inputCls } from '../lib/styles'
import { WEATHER } from '../lib/weather'
import { useToast } from '../toast/useToast'

// A date as YYYY-MM-DD in the browser's own timezone (for the date picker's min and max).
const isoDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

// A titled white box used for the Weather and Team sections. `right` is an optional button in the corner.
function Panel({ title, right, children }) {
  return (
    <section className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-bold">{title}</h2>
        {right}
      </div>
      {children}
    </section>
  )
}

// One expedition: the forecast, the team that is going, and (for an upcoming one) recommended teams.
// GET /api/v1/expeditions/{id}/ loads it. Weather refresh, edit place/time, choosing a team and delete
// are all requests to the same expedition. A past expedition is read-only (the server refuses changes).
export default function ExpeditionDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { data: expedition, error, loading, setData } = useGet(`/v1/expeditions/${id}/`)
  const { data: teams, refresh: refreshTeams } = useGet('/v1/teams/')
  const { busy, message, setMessage, run } = useAction()
  const [now] = useState(() => Date.now()) // when the page opened, to tell upcoming from past
  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState({ city: '', state: '', date: '', time: '' })
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState(null) // { tone: 'ok' | 'warn', text } after refreshing or editing
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [savedOpen, setSavedOpen] = useState(false)
  const [limits] = useState(() => ({
    min: isoDate(new Date()),
    max: isoDate(new Date(Date.now() + 7 * 24 * 60 * 60 * 1000)),
  }))

  if (loading) return <Spinner label="Loading expedition…" />
  if (error) {
    const notFound = error.response?.status === 404
    return (
      <main className="mx-auto max-w-3xl px-4 py-12 text-center">
        {notFound ? (
          <>
            <h1 className="text-2xl font-bold">Expedition not found</h1>
            <p className="mt-2 text-slate-500">It may have been deleted.</p>
            <Link to="/expeditions" className={`${btn.primary} mt-6`}>Back to my expeditions</Link>
          </>
        ) : (
          <ErrorMessage>Couldn’t load this expedition right now. Please try again.</ErrorMessage>
        )}
      </main>
    )
  }

  const past = Date.parse(expedition.time) < now
  const weather = WEATHER[expedition.weather_condition]
  const boosted = weather ? weather.boosted : null
  const team = expedition.team && teams ? teams.find((t) => t.id === expedition.team) : null

  // Put a freshly updated expedition (from a PATCH or weather refresh) on the page.
  const applyExpedition = (updated) => setData(() => updated)

  // Called by Recommendations and the saved-teams picker after a team was put on the expedition.
  const teamChosen = (updated, text) => {
    applyExpedition(updated)
    refreshTeams()
    toast(text)
  }

  // POST …/weather/ fetches the forecast again. A 503 means the weather service is still unavailable.
  const refreshWeather = () =>
    run(async () => {
      try {
        const res = await api.post(`/v1/expeditions/${expedition.id}/weather/`)
        applyExpedition(res.data)
        setNotice(null)
        toast('Forecast refreshed')
      } catch (err) {
        const text = err.response?.data?.weather_status?.message
        if (err.response?.status !== 503 || !text) throw err
        setNotice({ tone: 'warn', text })
      }
    })

  // Opens the edit form filled with the current place and local date/time (read straight from the
  // time string, which is already local to the expedition's city).
  const startEdit = () => {
    setForm({ city: expedition.city, state: expedition.state, date: expedition.time.slice(0, 10), time: expedition.time.slice(11, 16) })
    setFormError('')
    setEditing(true)
  }

  const setField = (name) => (e) => setForm((f) => ({ ...f, [name]: e.target.value }))

  // PATCH the expedition with the edited place and time. The server geocodes again if the place changed
  // and fetches a new forecast if the place or time changed, and says how that went in weather_status.
  const saveEdit = async (e) => {
    e.preventDefault()
    setFormError('')
    if (!form.city.trim() || !form.date || !form.time) {
      setFormError('Fill in the city, date and time.')
      return
    }
    let saved = false
    await run(async () => {
      try {
        const res = await api.patch(`/v1/expeditions/${expedition.id}/`, {
          city: form.city.trim(),
          state: form.state,
          time: `${form.date}T${form.time}`,
        })
        applyExpedition(res.data)
        if (res.data.weather_status) {
          if (res.data.weather_status.status === 'ok') {
            setNotice({ tone: 'ok', text: `Forecast updated: ${WEATHER[res.data.weather_condition]?.label ?? 'new weather'}. Check the recommended teams below.` })
          } else {
            setNotice({ tone: 'warn', text: `Your change was saved, but we couldn’t get the new forecast. ${res.data.weather_status.message || ''}` })
          }
        }
        toast('Expedition updated')
        saved = true
      } catch (err) {
        // Show field problems (unknown city, time out of range) right inside the form.
        const { fields, message: msg } = parseApiError(err)
        const text = [...Object.values(fields), msg].filter(Boolean).join(' ')
        setFormError(text || 'Something went wrong. Please try again.')
      }
    })
    if (saved) setEditing(false)
  }

  // PATCH to use one of the trainer's saved teams ("custom" source).
  const chooseSavedTeam = (t) => {
    setSavedOpen(false)
    run(async () => {
      const res = await api.patch(`/v1/expeditions/${expedition.id}/`, { team: t.id, team_source: 'custom' })
      teamChosen(res.data, `“${t.team_name || 'Team'}” chosen`)
    })
  }

  // DELETE the expedition, then go back to the list.
  const deleteExpedition = () =>
    run(async () => {
      await api.delete(`/v1/expeditions/${expedition.id}/`)
      toast('Expedition deleted')
      navigate('/expeditions')
    })

  const noForecast = !past && !weather

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <Link to="/expeditions" className="text-sm font-medium text-sky-700 hover:underline">← All expeditions</Link>

      <div className="mt-3 flex flex-wrap items-start justify-between gap-3">
        <div>
          <span className={`rounded-md px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide ${past ? 'bg-slate-100 text-slate-500' : 'bg-sky-100 text-sky-700'}`}>
            {past ? 'Previous' : 'Upcoming'}
          </span>
          <h1 className="mt-1 text-3xl font-extrabold">{expedition.city}, {expedition.state}</h1>
          <p className="text-slate-500">{formatWhen(expedition.time)}</p>
        </div>
        <div className="flex gap-2">
          {!past && <button className={btn.secondary} onClick={startEdit} disabled={busy}>Edit place &amp; time</button>}
          <button className={btn.danger} onClick={() => { setMessage(''); setConfirmDelete(true) }} disabled={busy}>Delete expedition</button>
        </div>
      </div>

      {past && (
        <div className="mt-4 rounded-xl bg-slate-100 p-3 text-sm text-slate-600">Past expeditions can only be viewed or deleted.</div>
      )}

      {editing && (
        <form onSubmit={saveEdit} noValidate className="mt-4 grid gap-3 rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200 sm:grid-cols-4">
          <div>
            <label htmlFor="edit-city" className="mb-1 block text-xs font-medium text-slate-500">City</label>
            <input id="edit-city" className={inputCls} value={form.city} onChange={setField('city')} />
          </div>
          <div>
            <label htmlFor="edit-state" className="mb-1 block text-xs font-medium text-slate-500">State</label>
            <select id="edit-state" className={inputCls} value={form.state} onChange={setField('state')}>
              {US_STATES.map((s) => <option key={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="edit-date" className="mb-1 block text-xs font-medium text-slate-500">Date</label>
            <input id="edit-date" type="date" min={limits.min} max={limits.max} className={inputCls} value={form.date} onChange={setField('date')} />
          </div>
          <div>
            <label htmlFor="edit-time" className="mb-1 block text-xs font-medium text-slate-500">Time (local)</label>
            <input id="edit-time" type="time" className={inputCls} value={form.time} onChange={setField('time')} />
          </div>
          {formError && <div className="sm:col-span-4"><ErrorMessage>{formError}</ErrorMessage></div>}
          <div className="flex flex-wrap gap-2 sm:col-span-4">
            <button className={btn.primary} disabled={busy}>{busy ? 'Updating…' : 'Update expedition'}</button>
            <button type="button" className={btn.secondary} onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
            <span className="self-center text-xs text-slate-500">Changing the place or time fetches a new forecast.</span>
          </div>
        </form>
      )}

      {notice && (
        <div
          role="status"
          className={`mt-4 rounded-xl p-3 text-sm font-medium ring-1 ${notice.tone === 'ok' ? 'bg-emerald-50 text-emerald-800 ring-emerald-200' : 'bg-amber-50 text-amber-900 ring-amber-200'}`}
        >
          {notice.text}
        </div>
      )}
      {message && !confirmDelete && <div className="mt-4"><ErrorMessage>{message}</ErrorMessage></div>}

      <div className="mt-6 space-y-6">
        <Panel
          title="Weather"
          right={!past && weather && <button className={`${btn.secondary} !px-3 !py-1 !text-xs`} onClick={refreshWeather} disabled={busy}>↻ Refresh weather</button>}
        >
          {weather ? (
            <div className="flex flex-wrap items-center gap-x-8 gap-y-3">
              <div className="flex items-center gap-3">
                <span className="text-5xl">{weather.icon}</span>
                <div>
                  <div className="text-2xl font-extrabold">{weather.label}</div>
                  <div className="text-xs text-slate-500">Forecast for {formatWhen(expedition.time)}</div>
                </div>
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Boosted move types</div>
                <div className="flex gap-1.5">
                  {weather.boosted.map((t) => <TypeBadge key={t} type={t} className="!px-3 !py-1 !text-sm" />)}
                </div>
              </div>
            </div>
          ) : past ? (
            <p className="text-sm text-slate-500">No forecast was saved for this expedition.</p>
          ) : (
            <div role="alert" className="rounded-xl bg-amber-50 p-4 text-sm text-amber-900 ring-1 ring-amber-200">
              <b>We couldn’t get the forecast.</b> Your expedition is saved; try again in a moment.
              <div className="mt-3"><button className={btn.primary} onClick={refreshWeather} disabled={busy}>{busy ? 'Trying…' : 'Try again'}</button></div>
            </div>
          )}
        </Panel>

        <Panel
          title={past ? 'Team that went' : 'Your team'}
          right={!past && !noForecast && <button className={`${btn.secondary} !px-3 !py-1 !text-xs`} onClick={() => setSavedOpen(true)} disabled={busy}>Choose from my saved teams</button>}
        >
          {expedition.team ? (
            team ? (
              <>
                <div className="mb-3 flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{team.team_name || `Team ${team.id}`}</span>
                  <SourceChip source={expedition.team_source} />
                  {expedition.team_complete === false && (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800">No longer complete: pick or fix a team</span>
                  )}
                </div>
                <TeamGrid members={team.members} size="sm" boosted={!past && boosted ? boosted : undefined} />
              </>
            ) : (
              <Spinner label="Loading team…" />
            )
          ) : (
            <div className="rounded-xl border-2 border-dashed border-amber-300 bg-amber-50 p-5 text-center text-sm text-amber-900">
              {past ? 'No team was chosen for this expedition.' : noForecast ? 'Once the forecast loads you’ll get recommendations.' : 'No team chosen yet. Pick one of the recommendations below.'}
            </div>
          )}
        </Panel>

        {!past && weather && (
          <Recommendations
            key={`${expedition.weather_condition}|${expedition.time}`}
            expeditionId={expedition.id}
            condition={expedition.weather_condition}
            currentTeamId={expedition.team}
            onChosen={teamChosen}
          />
        )}
      </div>

      <Modal open={savedOpen} onClose={() => setSavedOpen(false)} width="36rem">
        <div className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold">My saved teams</h2>
            <button className={`${btn.secondary} !px-3 !py-1`} onClick={() => setSavedOpen(false)}>Close</button>
          </div>
          {teams && teams.length ? (
            <div className="max-h-[60vh] space-y-2 overflow-y-auto">
              {teams.map((t) => (
                <div key={t.id} className={`flex flex-wrap items-center justify-between gap-2 rounded-xl p-3 ring-1 ring-slate-200 ${t.complete ? '' : 'bg-slate-50'}`}>
                  <div>
                    <div className="flex flex-wrap items-center gap-2 font-semibold">
                      {t.team_name || `Team ${t.id}`} <CompleteChip complete={t.complete} missing={Math.max(0, 6 - t.members.length)} />
                    </div>
                    <div className="mt-1 flex gap-1">
                      {t.members.map((m) => <img key={m.id} className="h-9 w-9 object-contain" alt={m.pokemon.name} src={m.pokemon.image} />)}
                    </div>
                  </div>
                  <div className="text-right text-sm">
                    {boosted && (
                      <div className="font-bold">
                        {t.members.reduce((sum, m) => sum + scoreOf(m.move_fast_type, m.move_charged_type, boosted), 0)}
                        <span className="font-normal text-slate-400"> / 12</span>
                      </div>
                    )}
                    <button className={`${btn.primary} mt-1 !px-3 !py-1 !text-xs disabled:cursor-not-allowed disabled:opacity-40`} disabled={!t.complete} onClick={() => chooseSavedTeam(t)}>Use</button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-sm text-slate-500">
              You have no saved teams yet. <Link to="/teams" className="font-semibold text-sky-700 underline">Create one</Link>.
            </p>
          )}
          <p className="mt-3 text-xs text-slate-500">Only complete teams can be used on an expedition.</p>
        </div>
      </Modal>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete this expedition?"
        confirmText="Yes, delete it"
        cancelText="No, keep it"
        tone="danger"
        busy={busy}
        onConfirm={deleteExpedition}
        onCancel={() => setConfirmDelete(false)}
      >
        <b>{expedition.city}, {expedition.state}</b>
        <br />
        {formatWhen(expedition.time)}
        {message && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}
      </ConfirmDialog>
    </main>
  )
}
