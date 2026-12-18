import PokemonTile from './PokemonTile'
import SourceChip from './SourceChip'
import WeatherHero from './WeatherHero'
import { formatWhen } from '../lib/format'

// One completed expedition in the public community feed: a weather-colored block on top (where, when,
// who, and the weather, see WeatherHero) and the team below on white.
// Trainer and team names are user-typed, so they are rendered as plain text (React escapes them).
export default function FeedCard({ item }) {
  return (
    <article className="rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      <WeatherHero
        condition={item.weather_condition}
        boosted={false}
        rounded="rounded-t-2xl"
        eyebrow={<h3>{item.city}, {item.state} · {formatWhen(item.time)} · by {item.trainer_name}</h3>}
      />

      <div className="p-4">
        {item.team_name && (
          <p className="mb-3 flex flex-wrap items-center gap-2 text-sm text-slate-500">
            Team: <span className="font-medium text-slate-700">{item.team_name}</span>
            <SourceChip source={item.team_source} />
          </p>
        )}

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
