import { Link } from 'react-router'
import SourceChip from './SourceChip'
import TeamGrid from './TeamGrid'
import WeatherChip from './WeatherChip'
import { formatWhen } from '../lib/format'

// One of the trainer's own expeditions on the list page: where, when, weather, and its team.
// `team` is the full team object (the list API only gives the team's id, so the page looks it up).
// `past` picks the Previous/Upcoming label. `deleteMode` shows the red ✕ in the corner, which calls onDelete.
export default function ExpeditionCard({ expedition, team, past, deleteMode, onDelete }) {
  return (
    <article className={`relative rounded-2xl bg-white p-4 shadow-sm ring-1 ${past ? 'ring-slate-200' : 'ring-sky-300'}`}>
      {deleteMode && (
        <button
          type="button"
          onClick={onDelete}
          aria-label={`Delete the expedition to ${expedition.city}, ${expedition.state}`}
          className="absolute -right-2 -top-2 grid h-8 w-8 place-items-center rounded-full bg-rose-600 text-sm font-bold text-white shadow-lg hover:bg-rose-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500 focus-visible:ring-offset-2"
        >
          ✕
        </button>
      )}

      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className={`rounded-md px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide ${past ? 'bg-slate-100 text-slate-500' : 'bg-sky-100 text-sky-700'}`}>
              {past ? 'Previous' : 'Upcoming'}
            </span>
            <h3 className="font-bold text-slate-900">{expedition.city}, {expedition.state}</h3>
          </div>
          <p className="mt-1 text-sm text-slate-500">{formatWhen(expedition.time)}</p>
        </div>
        <WeatherChip condition={expedition.weather_condition} />
      </div>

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
    </article>
  )
}
