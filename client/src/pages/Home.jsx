import { Link } from 'react-router'
import { useAuth } from '../auth/useAuth'
import ErrorMessage from '../components/ErrorMessage'
import FeedCard from '../components/FeedCard'
import HomeExpeditions from '../components/HomeExpeditions'
import OnboardingSteps from '../components/OnboardingSteps'
import Spinner from '../components/Spinner'
import useGet from '../hooks/useGet'

// The three short explainers under the hero (static text, no API).
const STEPS = [
  ['1', '📚', 'Build your roster', 'Add the Pokémon you own and set each one’s fast and charged move type.'],
  ['2', '🌦️', 'Plan an expedition', 'Pick a US city and a time in the next 7 days. We fetch the forecast.'],
  ['3', '🏆', 'Get a team', 'We score your Pokémon against the weather’s boosted types and recommend the best six.'],
]

// The home page. Signed-out visitors get the hero, the three steps and the public community feed
// (GET /api/v1/expeditions/feed/). Signed-in trainers get a short greeting above the same feed;
// the getting-started steps (OnboardingSteps) and their own upcoming and previous expeditions
// (HomeExpeditions) show between the greeting and the feed.
export default function Home() {
  const { user } = useAuth()
  const { data: feed, error, loading } = useGet('/v1/expeditions/feed/')

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      {user ? (
        <section className="rounded-3xl bg-gradient-to-br from-sky-600 via-sky-500 to-indigo-600 px-6 py-8 text-white shadow-lg sm:px-10">
          <p className="text-sm font-semibold uppercase tracking-widest text-sky-100">Welcome back</p>
          <h1 className="mt-1 text-2xl font-extrabold sm:text-3xl">Hi, {user.trainer_name}!</h1>
          <p className="mt-2 max-w-xl text-sky-50">Ready to plan your next expedition? Check the roster you’ve built, then pick a team for the weather.</p>
        </section>
      ) : (
        <>
          <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-sky-600 via-sky-500 to-indigo-600 px-6 py-12 text-white shadow-lg sm:px-12">
            <p className="text-sm font-semibold uppercase tracking-widest text-sky-100">Pokémon GO weather planner</p>
            <h1 className="mt-2 max-w-2xl text-3xl font-extrabold leading-tight sm:text-5xl">
              Pick the right team for the sky above you.
            </h1>
            <p className="mt-4 max-w-xl text-sky-50">
              Plan an expedition to any US city, see the forecast, and get a team recommended from the Pokémon you own,
              matched to the move types the weather boosts.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/sign-in" state={{ tab: 'up' }} className="rounded-lg bg-white px-5 py-3 text-sm font-bold text-sky-700 shadow hover:bg-sky-50">
                Create your free account
              </Link>
              <Link to="/sign-in" className="rounded-lg bg-sky-700/40 px-5 py-3 text-sm font-semibold text-white ring-1 ring-white/40 hover:bg-sky-700/60">
                Sign in
              </Link>
            </div>
          </section>

          <section className="mt-10 grid gap-4 sm:grid-cols-3">
            {STEPS.map(([n, icon, title, text]) => (
              <div key={n} className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
                <div className="flex items-center gap-3">
                  <span className="grid h-9 w-9 place-items-center rounded-full bg-sky-100 text-lg">{icon}</span>
                  <span className="text-xs font-bold uppercase tracking-wide text-slate-400">Step {n}</span>
                </div>
                <h3 className="mt-3 font-bold">{title}</h3>
                <p className="mt-1 text-sm text-slate-600">{text}</p>
              </div>
            ))}
          </section>
        </>
      )}

      {user && <OnboardingSteps />}
      {user && <HomeExpeditions />}

      <section className="mt-12">
        <div className="mb-4">
          <h2 className="text-xl font-bold">Recent community expeditions</h2>
          <p className="text-sm text-slate-500">See what other trainers brought along.</p>
        </div>
        {loading && <Spinner />}
        {error && <ErrorMessage>Couldn’t load the community feed right now.</ErrorMessage>}
        {feed && feed.length === 0 && (
          <p className="rounded-xl bg-white p-6 text-center text-slate-500 ring-1 ring-slate-200">
            No completed expeditions yet. Be the first!
          </p>
        )}
        {feed && (
          <div className="space-y-4">
            {feed.map((item) => (
              <FeedCard key={item.id} item={item} />
            ))}
          </div>
        )}
      </section>
    </main>
  )
}
