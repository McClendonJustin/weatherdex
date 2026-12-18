import MoveDots from './MoveDots'
import PokemonTile from './PokemonTile'
import ScoreBars from './ScoreBars'

export const TEAM_SIZE = 6

// A dashed placeholder for a free slot. With onClick it is a "+ Add a Pokémon" button; without,
// it just shows "Empty".
function EmptySlot({ onClick }) {
  const base = 'grid min-h-40 w-full place-items-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-2 text-sm text-slate-400'
  if (!onClick) {
    return <div className={base}>Empty</div>
  }
  return (
    <button type="button" onClick={onClick} className={`${base} cursor-pointer hover:border-sky-400 hover:bg-sky-50 hover:text-sky-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500`}>
      <span className="text-center">
        <span className="block text-2xl leading-none">+</span>
        Add a Pokémon
      </span>
    </button>
  )
}

// The six slots of a team. `members` come from the API (each has a slot 1-6 and a pokemon). Pass
// onAdd(slot) to make empty slots clickable and onRemove(member) to show ✕ buttons; leave both out
// for a read-only row (the Teams list). Pass onEdit(member) to make each Pokémon clickable (the Team page
// opens its move-type pop-up). size="sm" is the compact version. Pass `boosted` (the move types
// the weather boosts) to show each Pokémon's weather score bars under its move-type dots.
export default function TeamGrid({ members, onAdd, onRemove, onEdit, size = 'md', boosted }) {
  const slots = Array.from({ length: TEAM_SIZE }, (_, i) => members.find((m) => m.slot === i + 1) ?? null)
  return (
    <div className="grid grid-cols-3 gap-2 sm:gap-3 md:grid-cols-6">
      {slots.map((member, i) =>
        member ? (
          <PokemonTile
            key={member.id}
            pokemon={member.pokemon}
            size={size}
            onRemove={onRemove ? () => onRemove(member) : undefined}
            onEdit={onEdit ? () => onEdit(member) : undefined}
          >
            <MoveDots fast={member.move_fast_type} charged={member.move_charged_type} />
            {boosted && <ScoreBars fast={member.move_fast_type} charged={member.move_charged_type} boosted={boosted} />}
          </PokemonTile>
        ) : (
          <EmptySlot key={`empty-${i}`} onClick={onAdd ? () => onAdd(i + 1) : undefined} />
        ),
      )}
    </div>
  )
}
