// Says whether a team is ready for an expedition. `missing` is how many more Pokémon it needs (0 = complete).
export default function CompleteChip({ complete, missing }) {
  return complete ? (
    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-700">✓ Complete</span>
  ) : (
    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-700">Needs {missing} more</span>
  )
}
