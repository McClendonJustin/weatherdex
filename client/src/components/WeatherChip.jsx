import { WEATHER } from '../lib/weather'

// A colored pill with the weather icon and name. With no condition (an expedition that has no
// forecast yet) it shows a grey "No forecast yet" pill.
export default function WeatherChip({ condition }) {
  const weather = WEATHER[condition]
  if (!weather) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-500">
        No forecast yet
      </span>
    )
  }
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${weather.chip}`}>
      {weather.icon} {weather.label}
    </span>
  )
}
