import PokemonTile from './PokemonTile'
import SourceChip from './SourceChip'
import WeatherHero from './WeatherHero'
import { formatWhen } from '../lib/format'

// One completed expedition in the public community feed: a weather-colored block on top (where, when
// and the weather, see WeatherHero) and below it on white who went, their team and the team's pictures.
// Trainer and team names are user-typed, so they are rendered as plain text (React escapes them).
export default function FeedCard({ item }) {
  return (
    <article className="rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      <WeatherHero
        condition={item.weather_condition}
        boosted={false}
        rounded="rounded-t-2xl"
        eyebrow={<h3>{item.city}, {item.state} · {formatWhen(item.time)}</h3>}
      />

      <div className="p-4">
        <p className="mb-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-slate-500">
          <span>by <span className="font-medium text-slate-700">{item.trainer_name}</span></span>
          {item.team_name && (
            <>
              <span aria-hidden="true">·</span>
              <span>Team: <span className="font-medium text-slate-700">{item.team_name}</span></span>
              <SourceChip source={item.team_source} />
            </>
          )}
        </p>

        {item.team_pokemon.length ? (
          <div className="grid grid-cols-3 gap-2 sm:gap-3 md:grid-cols-6">
            {item.team_pokemon.map((p) => (
              <PokemonTile key={p.slot} pokemon={p} size="sm" to={`/pokemon/${p.pokedex_id}`} />
            ))}
          </div>
        ) : (
          <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-500">No team was chosen for this expedition.</p>
        )}
      </div>
    </article>
  )
}
