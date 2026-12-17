import { TYPE_COLORS, cap, inkFor } from '../lib/types'

// A small rounded label in a Pokémon type's color ("Electric"). `className` adds size changes.
export default function TypeBadge({ type, className = '' }) {
  const background = TYPE_COLORS[type]
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${className}`}
      style={{ background, color: inkFor(background) }}
    >
      {cap(type)}
    </span>
  )
}
