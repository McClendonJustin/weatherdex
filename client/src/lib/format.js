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
