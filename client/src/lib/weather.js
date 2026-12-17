// How each weather condition from the API (weather_condition) looks, plus the move types it boosts.
// The keys match the backend's values exactly.
export const WEATHER = {
  clear: { icon: '☀️', label: 'Clear', chip: 'bg-amber-100 text-amber-800', boosted: ['fire', 'grass', 'ground'] },
  partly_cloudy: { icon: '⛅', label: 'Partly Cloudy', chip: 'bg-sky-100 text-sky-800', boosted: ['normal', 'rock'] },
  cloudy: { icon: '☁️', label: 'Cloudy', chip: 'bg-slate-200 text-slate-700', boosted: ['fairy', 'fighting', 'poison'] },
  rainy: { icon: '🌧️', label: 'Rainy', chip: 'bg-blue-100 text-blue-800', boosted: ['water', 'electric', 'bug'] },
  snow: { icon: '❄️', label: 'Snow', chip: 'bg-cyan-100 text-cyan-800', boosted: ['ice', 'steel'] },
  windy: { icon: '💨', label: 'Windy', chip: 'bg-teal-100 text-teal-800', boosted: ['dragon', 'flying', 'psychic'] },
  fog: { icon: '🌫️', label: 'Fog', chip: 'bg-zinc-200 text-zinc-700', boosted: ['dark', 'ghost'] },
}
