// The 18 Pokémon type colors (same as the mockups). Used for type badges now and move-type pickers later.
export const TYPE_COLORS = {
  normal: '#A8A77A', fire: '#EE8130', water: '#6390F0', electric: '#F7D02C', grass: '#7AC74C',
  ice: '#96D9D6', fighting: '#C22E28', poison: '#A33EA1', ground: '#E2BF65', flying: '#A98FF3',
  psychic: '#F95587', bug: '#A6B91A', rock: '#B6A136', ghost: '#735797', dragon: '#6F35FC',
  dark: '#705746', steel: '#B7B7CE', fairy: '#D685AD',
}

export const TYPE_LIST = Object.keys(TYPE_COLORS)

// "electric" -> "Electric"
export const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1)

// Picks dark or white text so a badge is readable on its background color.
export function inkFor(hex) {
  const n = parseInt(hex.slice(1), 16)
  const luminance = 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)
  return luminance > 150 ? '#1e293b' : '#ffffff'
}
