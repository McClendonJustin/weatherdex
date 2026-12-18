import { useState } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../auth/useAuth'
import useGet from '../hooks/useGet'
import { setStepsHidden, stepsHidden } from '../lib/onboarding'
import { btn } from '../lib/styles'

// The three things a new trainer does, in order. `done` looks at what the trainer already has
// (roster = their Pokémon, expeditions = { upcoming, past }, teams = their teams) and `to` is the page
// the button opens. The wording matches the three explainers shown to signed-out visitors on Home.
const STEPS = [
  { icon: '📚', title: 'Build your roster', text: 'Add the Pokémon you own and set each one’s fast and charged move type.', to: '/roster', button: 'Open roster', done: ({ roster }) => roster.length > 0 },
  { icon: '🌦️', title: 'Plan an expedition', text: 'Pick a US city and a time in the next 7 days. We fetch the forecast.', to: '/expeditions/new', button: 'Plan one', done: ({ expeditions }) => expeditions.upcoming.length + expeditions.past.length > 0 },
  { icon: '🏆', title: 'Build a team', text: 'Group up to six Pokémon, or let an expedition recommend the best six for its weather.', to: '/teams', button: 'Open teams', done: ({ teams }) => teams.length > 0 },
]

// One step as a small card. `finished` swaps the button for a green check.
function Step({ number, step, finished }) {
  return (
    <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200">
      <div className="flex items-center gap-3">
        <span className="grid h-9 w-9 place-items-center rounded-full bg-sky-100 text-lg">{step.icon}</span>
        <span className="text-xs font-bold uppercase tracking-wide text-slate-400">Step {number}</span>
      </div>
      <h3 className="mt-3 font-bold">{step.title}</h3>
      <p className="mt-1 text-sm text-slate-600">{step.text}</p>
      <div className="mt-3">
        {finished ? (
          <span className="text-sm font-semibold text-emerald-700">✓ Done</span>
        ) : (
          <Link to={step.to} className={`${btn.primary} inline-block`}>{step.button}</Link>
        )}
      </div>
    </div>
  )
}

// The getting-started box on the signed-in Home page. It loads the trainer's roster, expeditions and
// teams (GET /api/v1/roster/, /expeditions/, /teams/) and shows all three steps, with a green check on
// the ones already finished. Once all three are finished the steps fold away into a "You're all set!"
// box with a button to look at them again. "Do not show again" hides it for good in this browser (lib/onboarding.js); the Profile page
// can bring it back. If any of the three requests fails it shows nothing, rather than nagging.
export default function OnboardingSteps() {
  const { user } = useAuth()
  const [hidden, setHidden] = useState(() => stepsHidden(user))
  const [showAll, setShowAll] = useState(false)
  const roster = useGet('/v1/roster/')
  const expeditions = useGet('/v1/expeditions/')
  const teams = useGet('/v1/teams/')

  if (hidden) return null
  if (roster.loading || expeditions.loading || teams.loading) return null
  if (roster.error || expeditions.error || teams.error) return null

  const have = { roster: roster.data, expeditions: expeditions.data, teams: teams.data }
  const finished = STEPS.map((step) => step.done(have))
  const allDone = finished.every(Boolean)

  const hideForGood = () => {
    setStepsHidden(user, true)
    setHidden(true)
  }

  return (
    <section className="mt-8 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-sky-200">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">{allDone ? 'You’re all set!' : 'Getting started'}</h2>
          <p className="text-sm text-slate-500">
            {allDone ? 'Your roster, an expedition and a team are all in place.' : 'A few steps to your first recommended team.'}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {allDone && (
            <button type="button" className={`${btn.secondary} !px-3 !py-1.5 !text-xs`} onClick={() => setShowAll((s) => !s)}>
              {showAll ? 'Hide steps' : 'Show steps'}
            </button>
          )}
          <button type="button" className={`${btn.secondary} !px-3 !py-1.5 !text-xs`} onClick={hideForGood}>
            Do not show again
          </button>
        </div>
      </div>

      {(!allDone || showAll) && (
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          {STEPS.map((step, i) => <Step key={step.title} number={i + 1} step={step} finished={finished[i]} />)}
        </div>
      )}
    </section>
  )
}
