import PokemonTile from './PokemonTile'
import SourceChip from './SourceChip'
import WeatherChip from './WeatherChip'
import { formatWhen } from '../lib/format'

// One completed expedition in the public community feed: where, when, who, the weather and the team.
// Trainer and team names are user-typed, so they are rendered as plain text (React escapes them).
export default function FeedCard({ item }) {
  return (
    <article className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-bold text-slate-900">
            {item.city}, {item.state}
          </h3>
          <p className="text-sm text-slate-500">
            {formatWhen(item.time)} · by <span className="font-medium text-slate-700">{item.trainer_name}</span>
            {item.team_name && (
              <>
                {' '}· Team: <span className="font-medium text-slate-700">{item.team_name}</span>
              </>
            )}{' '}
            <SourceChip source={item.team_source} />
          </p>
        </div>
        <WeatherChip condition={item.weather_condition} />
      </div>

      {item.team_pokemon.length ? (
        <div className="grid grid-cols-3 gap-2 sm:gap-3 md:grid-cols-6">
          {item.team_pokemon.map((p) => (
            <PokemonTile key={p.slot} pokemon={p} size="sm" to={`/pokemon/${p.pokedex_id}`} />
          ))}
        </div>
      ) : (
        <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-500">No team was chosen for this expedition.</p>
      )}
    </article>
  )
}
