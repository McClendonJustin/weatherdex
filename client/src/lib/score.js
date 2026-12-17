// How many of a Pokémon's move types the weather boosts: 0, 1 or 2 (one point per boosted move type).
// Mirrors the server's scoring so the bars on screen match the totals the API sends.
export function scoreOf(fast, charged, boosted) {
  return (boosted.includes(fast) ? 1 : 0) + (boosted.includes(charged) ? 1 : 0)
}
