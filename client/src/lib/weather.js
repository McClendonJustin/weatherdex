// How each weather condition from the API (weather_condition) looks, plus the move types it boosts.
// The keys match the backend's values exactly.
//   icon / chip  the emoji and colors of the small WeatherChip pill.
//   hero         the background and text color of the big WeatherHero block (components/WeatherHero.jsx),
//                chosen so the text stays readable: dark text on the light colors, white on the dark ones.
//   soft         the quieter text color used for small labels on that background.
//   mark         the color of the faint giant icon in the corner of the hero.
export const WEATHER = {
  clear: { icon: '☀️', label: 'Clear', chip: 'bg-amber-100 text-amber-800', hero: 'bg-orange-400 text-slate-900', soft: 'text-slate-900/80', mark: 'text-orange-800/25', boosted: ['fire', 'grass', 'ground'] },
  partly_cloudy: { icon: '⛅', label: 'Partly Cloudy', chip: 'bg-sky-100 text-sky-800', hero: 'bg-sky-300 text-slate-900', soft: 'text-slate-900/70', mark: 'text-sky-800/25', boosted: ['normal', 'rock'] },
  cloudy: { icon: '☁️', label: 'Cloudy', chip: 'bg-slate-200 text-slate-700', hero: 'bg-slate-600 text-white', soft: 'text-white/75', mark: 'text-white/15', boosted: ['fairy', 'fighting', 'poison'] },
  rainy: { icon: '🌧️', label: 'Rainy', chip: 'bg-blue-100 text-blue-800', hero: 'bg-blue-900 text-white', soft: 'text-white/75', mark: 'text-white/20', boosted: ['water', 'electric', 'bug'] },
  snow: { icon: '❄️', label: 'Snow', chip: 'bg-cyan-100 text-cyan-800', hero: 'bg-indigo-200 text-slate-900', soft: 'text-slate-900/70', mark: 'text-indigo-800/20', boosted: ['ice', 'steel'] },
  windy: { icon: '💨', label: 'Windy', chip: 'bg-teal-100 text-teal-800', hero: 'bg-teal-700 text-white', soft: 'text-white/90', mark: 'text-white/20', boosted: ['dragon', 'flying', 'psychic'] },
  fog: { icon: '🌫️', label: 'Fog', chip: 'bg-zinc-200 text-zinc-700', hero: 'bg-zinc-300 text-zinc-900', soft: 'text-zinc-900/70', mark: 'text-zinc-700/20', boosted: ['dark', 'ghost'] },
}

// The hero look for an expedition that has no forecast yet (the same fields as one WEATHER entry).
export const NO_FORECAST_HERO = { hero: 'bg-slate-200 text-slate-700', soft: 'text-slate-600', mark: 'text-slate-400/30' }
