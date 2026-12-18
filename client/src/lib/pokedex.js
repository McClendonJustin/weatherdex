// Facts about the Pokédex itself. The database holds every Pokémon from #1 to #1025.
export const MAX_POKEDEX_ID = 1025

// Reads text typed into the search box as a Pokédex number. Returns the number when the text is a
// whole number from 1 to 1025 (a leading # is fine, and so are leading zeros: "#25", "007"), and
// null for anything else, which then gets searched by name as usual. Used by the header search
// (components/Header.jsx) to jump straight to a Pokémon's page.
export function pokedexNumberFromQuery(text) {
  const match = /^#?(\d{1,4})$/.exec(text.trim())
  if (!match) return null
  const number = Number(match[1])
  return number >= 1 && number <= MAX_POKEDEX_ID ? number : null
}
