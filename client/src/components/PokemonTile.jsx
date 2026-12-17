import { Link } from 'react-router'

// One Pokémon as a small card: picture, name and Pokédex number. It is a link when given `to`, a
// button when given `onClick` (used in pickers), and a plain card otherwise. `children` shows under
// the number (move-type dots, score bars). `onRemove` adds a small ✕ in the corner. `disabled` greys
// it out. size="sm" is the compact version used in rows of six.
export default function PokemonTile({ pokemon, size = 'md', to, onClick, onRemove, disabled = false, children }) {
  const small = size === 'sm'
  const classes = `relative block w-full rounded-xl bg-white p-2 text-center shadow-sm ring-1 ring-slate-200 transition hover:ring-sky-300 ${disabled ? 'pointer-events-none opacity-40' : ''}`
  const body = (
    <>
      <img
        src={pokemon.image}
        alt={pokemon.name}
        loading="lazy"
        className={`mx-auto w-full object-contain ${small ? 'h-20' : 'h-28'}`}
      />
      <div className={`mt-1 truncate font-semibold text-slate-800 ${small ? 'text-xs' : 'text-sm'}`}>{pokemon.name}</div>
      <div className="text-[11px] text-slate-400">No. {pokemon.pokedex_id}</div>
      {children}
    </>
  )

  if (to) {
    return <Link to={to} className={classes}>{body}</Link>
  }
  if (onClick) {
    return (
      <button type="button" onClick={onClick} disabled={disabled} className={classes}>
        {body}
      </button>
    )
  }
  return (
    <div className={classes}>
      {body}
      {onRemove && (
        <button
          type="button"
          onClick={onRemove}
          aria-label={`Remove ${pokemon.name} from the team`}
          className="absolute right-1.5 top-1.5 grid h-6 w-6 place-items-center rounded-full bg-white/90 text-sm font-bold text-rose-600 shadow ring-1 ring-rose-200 hover:bg-rose-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500"
        >
          ✕
        </button>
      )}
    </div>
  )
}
