import { NO_FORECAST_HERO, WEATHER } from '../lib/weather'
import TypeBadge from './TypeBadge'
import WeatherIcon from './WeatherIcon'

// The big colored weather block at the top of an expedition: a small-caps line (`eyebrow`, usually the
// place and time), the weather's icon and name, and the move types it boosts, on a background colored
// for that weather (the colors live in lib/weather.js) with a faint giant icon in the corner. `corner`
// is an optional small element at the top right (a label or a button). `rounded` lets the expedition
// card round only the top corners. `boosted={false}` leaves out the boosted-move-type pills (the cards
// in lists don't need them; the expedition's own page does). With no forecast yet it turns grey and
// just says so. Used by ExpeditionCard and FeedCard (the lists) and the Weather panel of pages/ExpeditionDetail.jsx.
export default function WeatherHero({ condition, eyebrow, corner, rounded = 'rounded-2xl', boosted = true }) {
  const weather = WEATHER[condition]
  const look = weather || NO_FORECAST_HERO
  return (
    <div className={`relative overflow-hidden p-5 ${look.hero} ${rounded}`}>
      {weather && (
        <WeatherIcon condition={condition} className={`pointer-events-none absolute -right-6 -top-6 h-44 w-44 ${look.mark}`} />
      )}
      <div className="relative">
        <div className="flex items-start justify-between gap-3">
          <div className={`text-xs font-semibold uppercase tracking-wider ${look.soft}`}>{eyebrow}</div>
          {corner}
        </div>
        <div className="mt-3 flex items-center gap-3">
          {weather && <WeatherIcon condition={condition} className="h-12 w-12 shrink-0" />}
          <div className="text-4xl font-extrabold leading-tight">{weather ? weather.label : 'No forecast yet'}</div>
        </div>
        {weather && boosted && (
          <>
            <div className={`mt-4 text-xs font-semibold uppercase tracking-wider ${look.soft}`}>Boosted move types</div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {weather.boosted.map((type) => (
                <TypeBadge key={type} type={type} className="!px-3 !py-1 !text-sm ring-1 ring-black/15" />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
