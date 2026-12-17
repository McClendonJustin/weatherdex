// The ☆ / ★ Favorite toggle pill. `on` is whether the team is currently a favorite.
export default function FavoriteButton({ on, onClick, disabled }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ring-1 ${on ? 'bg-amber-50 text-amber-700 ring-amber-300' : 'bg-white text-slate-500 ring-slate-300 hover:bg-slate-50'}`}
    >
      {on ? '★ Favorite' : '☆ Favorite'}
    </button>
  )
}
