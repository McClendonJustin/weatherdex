import { Link } from 'react-router'
import SourceChip from './SourceChip'
import TeamGrid from './TeamGrid'
import WeatherHero from './WeatherHero'
import { formatWhen } from '../lib/format'

// One of the trainer's own expeditions on the Home and Expeditions pages: a weather-colored block on top (where, when,
// the weather, see WeatherHero) and the team below on white.
// `team` is the full team object (the list API only gives the team's id, so the page looks it up).
// `past` picks the Previous/Upcoming label. `deleteMode` shows the red ✕ in the corner, which calls onDelete.
export default function ExpeditionCard({ expedition, team, past, deleteMode, onDelete }) {
  return (
    <article className={`relative rounded-2xl bg-white shadow-sm ring-1 ${past ? 'ring-slate-200' : 'ring-sky-300'}`}>
      {deleteMode && (
        <button
          type="button"
          onClick={onDelete}
          aria-label={`Delete the expedition to ${expedition.city}, ${expedition.state}`}
          className="absolute -right-2 -top-2 z-10 grid h-8 w-8 place-items-center rounded-full bg-rose-600 text-sm font-bold text-white shadow-lg hover:bg-rose-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500 focus-visible:ring-offset-2"
        >
          ✕
        </button>
      )}

      <WeatherHero
        condition={expedition.weather_condition}
        boosted={false}
        rounded="rounded-t-2xl"
        eyebrow={<h3>{expedition.city}, {expedition.state} · {formatWhen(expedition.time)}</h3>}
        corner={
          <span className="shrink-0 rounded-md bg-black/15 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide">
            {past ? 'Previous' : 'Upcoming'}
          </span>
        }
      />

      <div className="p-4">
        <p className="mb-3 flex flex-wrap items-center gap-2 text-sm text-slate-500">
          Team:{' '}
          {team ? (
            <>
              <span className="font-medium text-slate-700">{team.team_name || `Team ${team.id}`}</span>
              <SourceChip source={expedition.team_source} />
            </>
          ) : (
            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800">No team yet</span>
          )}
        </p>

        {team ? (
          <TeamGrid members={team.members} size="sm" />
        ) : (
          <div className="rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center text-sm text-slate-500">
            {past ? 'No team was chosen for this expedition.' : 'Open the expedition to see recommended teams for this weather.'}
          </div>
        )}

        <div className="mt-3 text-right">
          <Link to={`/expeditions/${expedition.id}`} className="text-sm font-semibold text-sky-700 hover:underline">
            {past ? 'View' : 'Open & choose team'} →
          </Link>
        </div>
      </div>
    </article>
  )
}
