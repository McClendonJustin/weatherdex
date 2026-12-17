import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import api from '../api/client'
import ErrorMessage from '../components/ErrorMessage'
import { parseApiError } from '../lib/errors'
import { US_STATES } from '../lib/states'
import { btn, inputCls } from '../lib/styles'
import { useToast } from '../toast/useToast'

// A date as YYYY-MM-DD in the browser's own timezone (what <input type="date"> uses for min and max).
const isoDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

// Red text under a field when the form or the server has a problem with it.
function FieldError({ children }) {
  return children ? <p className="mt-1 text-xs font-medium text-rose-600">{children}</p> : null
}

// "Plan a new expedition": a city, a state and a local date and time up to 7 days ahead.
// POST /api/v1/expeditions/ with the time as local time WITHOUT a UTC offset ("2026-12-19T14:00"):
// the server finds the city, works out its timezone, converts to UTC and fetches the forecast.
// A team is chosen afterwards on the expedition's own page, because the recommendations need the weather.
export default function ExpeditionNew() {
  const navigate = useNavigate()
  const toast = useToast()
  const [form, setForm] = useState({ city: '', state: '', date: '', time: '' })
  const [errors, setErrors] = useState({})
  const [banner, setBanner] = useState('')
  const [busy, setBusy] = useState(false)

  // The earliest and latest dates the date picker allows (today to 7 days ahead), worked out once on load.
  const [limits] = useState(() => ({
    min: isoDate(new Date()),
    max: isoDate(new Date(Date.now() + 7 * 24 * 60 * 60 * 1000)),
  }))

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setBanner('')

    // Catch empty fields here so the trainer gets a message without waiting for the server.
    const found = {}
    if (!form.city.trim()) found.city = 'Enter a city.'
    if (!form.state) found.state = 'Choose a state.'
    if (!form.date) found.date = 'Choose a date within the next 7 days.'
    if (!form.time) found.time = 'Choose a time.'
    setErrors(found)
    if (Object.keys(found).length) return

    setBusy(true)
    try {
      const res = await api.post('/v1/expeditions/', {
        city: form.city.trim(),
        state: form.state,
        time: `${form.date}T${form.time}`,
      })
      toast('Expedition saved')
      navigate(`/expeditions/${res.data.id}`)
    } catch (err) {
      // Field problems (unknown city, time outside the window) show under that field. Anything else,
      // like the weather or geocoding service being down, shows in the banner at the top.
      const { fields, message } = parseApiError(err)
      const shown = {}
      for (const name of ['city', 'state', 'time']) {
        if (fields[name]) shown[name === 'time' ? 'date' : name] = fields[name]
      }
      setErrors(shown)
      if (!Object.keys(shown).length) setBanner(message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  const ring = (name) => (errors[name] ? '!ring-rose-400' : '')

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <Link to="/expeditions" className="text-sm font-medium text-sky-700 hover:underline">← All expeditions</Link>
      <h1 className="mt-3 text-2xl font-extrabold">Plan a new expedition</h1>

      <div className="mt-6 grid gap-6 md:grid-cols-[1fr_16rem]">
        <form onSubmit={submit} noValidate className="space-y-5 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          {banner && <ErrorMessage>{banner}</ErrorMessage>}

          <fieldset>
            <legend className="mb-2 text-sm font-semibold text-slate-700">Where are you going?</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="city" className="mb-1 block text-xs font-medium text-slate-500">City</label>
                <input id="city" className={`${inputCls} ${ring('city')}`} placeholder="Nashville" autoComplete="off" value={form.city} onChange={set('city')} />
                <FieldError>{errors.city}</FieldError>
              </div>
              <div>
                <label htmlFor="state" className="mb-1 block text-xs font-medium text-slate-500">State</label>
                <select id="state" className={`${inputCls} ${ring('state')}`} value={form.state} onChange={set('state')}>
                  <option value="">Select a state</option>
                  {US_STATES.map((s) => <option key={s}>{s}</option>)}
                </select>
                <FieldError>{errors.state}</FieldError>
              </div>
            </div>
            <p className="mt-1 text-xs text-slate-400">US cities only.</p>
          </fieldset>

          <fieldset>
            <legend className="mb-2 text-sm font-semibold text-slate-700">
              When? <span className="font-normal text-slate-400">(local time at the destination)</span>
            </legend>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="date" className="mb-1 block text-xs font-medium text-slate-500">Date</label>
                <input id="date" type="date" min={limits.min} max={limits.max} className={`${inputCls} ${ring('date')}`} value={form.date} onChange={set('date')} />
                <FieldError>{errors.date}</FieldError>
              </div>
              <div>
                <label htmlFor="time" className="mb-1 block text-xs font-medium text-slate-500">Time</label>
                <input id="time" type="time" className={`${inputCls} ${ring('time')}`} value={form.time} onChange={set('time')} />
                <FieldError>{errors.time}</FieldError>
              </div>
            </div>
            <p className="mt-1 text-xs text-slate-400">Up to 7 days ahead. Forecasts further out aren’t available yet.</p>
          </fieldset>

          <div className="flex gap-3 border-t border-slate-100 pt-5">
            <button className={btn.primary} disabled={busy}>{busy ? 'Finding the forecast…' : 'Save and see the forecast'}</button>
            <Link to="/expeditions" className={btn.secondary}>Cancel</Link>
          </div>
        </form>

        <aside className="space-y-3 text-sm text-slate-600">
          <div className="rounded-2xl bg-sky-50 p-4 ring-1 ring-sky-100">
            <b className="text-sky-900">What happens next</b>
            <ol className="mt-2 list-decimal space-y-1 pl-4">
              <li>We find the city and fetch the forecast.</li>
              <li>You land on the expedition page.</li>
              <li>You pick a recommended team for the weather.</li>
            </ol>
          </div>
        </aside>
      </div>
    </main>
  )
}
