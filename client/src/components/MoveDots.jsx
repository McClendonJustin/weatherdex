import { TYPE_COLORS, cap } from '../lib/types'

// One small colored dot for a move type (dashed when it isn't set). Hover shows "Fast: Electric".
function Dot({ type, label }) {
  if (!type) {
    return <span className="h-3.5 w-3.5 rounded-full border border-dashed border-slate-300" title={`${label}: not set`} />
  }
  return <span className="h-3.5 w-3.5 rounded-full ring-1 ring-black/10" style={{ background: TYPE_COLORS[type] }} title={`${label}: ${cap(type)}`} />
}

// The fast and charged move-type dots shown on a team member's tile.
export default function MoveDots({ fast, charged }) {
  return (
    <div className="mt-1 flex items-center justify-center gap-1">
      <Dot type={fast} label="Fast" />
      <Dot type={charged} label="Charged" />
    </div>
  )
}
