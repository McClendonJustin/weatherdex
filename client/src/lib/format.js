// Turns an expedition time from the API, like "2026-12-14T09:00:00-08:00", into "Mon, Dec 14 · 9:00 AM".
// The time is already the LOCAL time at the expedition's city, so we read its digits as they are and
// deliberately do not convert them to the browser's timezone (that would shift the hour).
export function formatWhen(iso) {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso || '')
  if (!match) return ''
  const [, year, month, day, hour, minute] = match.map(Number)
  const moment = new Date(Date.UTC(year, month - 1, day, hour, minute))
  const date = moment.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' })
  const time = moment.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' })
  return `${date} · ${time}`
}

// Turns a height in metres from the API (0.4) into "0.4 m (1′04″)": metric first, then feet and inches for
// readers used to those. We round the TOTAL inches first so a value like 11.8 inches becomes 1′00″, not 0′12″.
export function formatHeight(metres) {
  const totalInches = Math.round(metres * 39.3701)
  const feet = Math.floor(totalInches / 12)
  const inches = String(totalInches % 12).padStart(2, '0')
  return `${metres.toFixed(1)} m (${feet}′${inches}″)`
}

// Turns a weight in kilograms from the API (6) into "6.0 kg (13.2 lb)".
export function formatWeight(kilograms) {
  return `${kilograms.toFixed(1)} kg (${(kilograms * 2.20462).toFixed(1)} lb)`
}
