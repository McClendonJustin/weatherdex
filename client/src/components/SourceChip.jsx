// Says where an expedition's team came from: the API's team_source is generated, favorite or custom.
const SOURCES = {
  generated: { text: 'Generated', cls: 'bg-violet-100 text-violet-700' },
  favorite: { text: 'From favorites', cls: 'bg-amber-100 text-amber-700' },
  custom: { text: 'Custom', cls: 'bg-slate-100 text-slate-600' },
}

export default function SourceChip({ source }) {
  const found = SOURCES[source]
  if (!found) return null
  return <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${found.cls}`}>{found.text}</span>
}
