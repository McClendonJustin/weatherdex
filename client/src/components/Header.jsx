import { useRef, useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router'
import { useAuth } from '../auth/useAuth'
import { btn, inputCls } from '../lib/styles'
import { pokedexNumberFromQuery } from '../lib/pokedex'
import WeatherBoostsModal from './WeatherBoostsModal'

// One top-bar link; NavLink tells us whether its page is the current one so we can highlight it.
function NavItem({ to, children }) {
  return (
    <NavLink
      to={to}
      end={to === '/'}
      className={({ isActive }) =>
        `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-sky-50 text-sky-700' : 'text-slate-600 hover:bg-slate-100'}`
      }
    >
      {children}
    </NavLink>
  )
}

// The sticky top bar on every page: logo, the signed-in links, the Pokémon search and the user menu
// (or a sign-in button). Ported from the mockups' header().
export default function Header() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const menuRef = useRef(null)
  // Whether the weather-boosts chart pop-up (WeatherBoostsModal) is showing.
  const [boostsOpen, setBoostsOpen] = useState(false)

  // A Pokédex number (1 to 1025) goes straight to that Pokémon's page. Anything else sends the user to
  // /pokemon?q=..., which the search page reads. Either way the box is emptied once the search has
  // been sent, ready for the next one.
  const onSearch = (e) => {
    e.preventDefault()
    const q = query.trim()
    setQuery('')
    const number = pokedexNumberFromQuery(q)
    if (number) {
      navigate(`/pokemon/${number}`)
      return
    }
    navigate(q ? `/pokemon?q=${encodeURIComponent(q)}` : '/pokemon')
  }

  const closeMenu = () => {
    if (menuRef.current) menuRef.current.open = false
  }

  // Go home first, then log out, so a protected page's route guard doesn't redirect to /sign-in instead.
  const onSignOut = async () => {
    closeMenu()
    navigate('/')
    await logout()
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
        <Link to="/" className="text-xl font-extrabold tracking-tight text-sky-700">
          ⛈️ Weatherdex
        </Link>

        {/* The page links (signed-in only) and the Boosts button share one row with the same small gap, so
            Boosts sits as far from Expeditions as the links sit from each other. Boosts is a button, not a
            page link, which is why it stays outside the <nav>. */}
        <div className="flex flex-wrap items-center gap-1">
          {user && (
            <nav className="flex items-center gap-1">
              <NavItem to="/">Home</NavItem>
              <NavItem to="/roster">Roster</NavItem>
              <NavItem to="/teams">Teams</NavItem>
              <NavItem to="/expeditions">Expeditions</NavItem>
            </nav>
          )}

          {/* Opens the weather-boosts chart. Shown to everyone, since the chart is public information. */}
          <button
            type="button"
            onClick={() => setBoostsOpen(true)}
            aria-label="Weather boost chart"
            title="Which types each weather boosts"
            className="whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
          >
            ⚡ Boosts
          </button>
          <WeatherBoostsModal open={boostsOpen} onClose={() => setBoostsOpen(false)} />
        </div>

        <form onSubmit={onSearch} role="search" className="order-last flex w-full gap-2 md:order-none md:ml-auto md:w-80">
          <label className="sr-only" htmlFor="header-search">Search Pokémon</label>
          <input
            id="header-search"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Name or number…"
            className={`${inputCls} min-w-0 flex-1`}
          />
          <button className={btn.secondary}>Search</button>
        </form>

        {user ? (
          <details ref={menuRef} className="relative">
            {/* Only the trainer's initial is shown: a trainer name can be up to 50 characters with no spaces, which
                would not fit in the header. The full name is in the menu below and in the tooltip. */}
            <summary
              aria-label={`Account menu for ${user.trainer_name}`}
              title={user.trainer_name}
              className="grid h-9 w-9 cursor-pointer list-none place-items-center rounded-full bg-sky-600 text-sm font-semibold text-white hover:bg-sky-700"
            >
              {user.trainer_name[0].toUpperCase()}
            </summary>
            <div className="absolute right-0 mt-2 w-44 overflow-hidden rounded-xl bg-white text-sm shadow-lg ring-1 ring-slate-200">
              {/* truncate keeps a very long name on one line inside the menu. */}
              <div className="border-b border-slate-100 px-4 py-2">
                <p className="text-xs text-slate-500">Signed in as</p>
                <p className="truncate font-semibold text-slate-800">{user.trainer_name}</p>
              </div>
              <Link to="/profile" onClick={closeMenu} className="block px-4 py-2 hover:bg-slate-50">
                Profile
              </Link>
              <button onClick={onSignOut} className="block w-full px-4 py-2 text-left text-rose-700 hover:bg-rose-50">
                Sign out
              </button>
            </div>
          </details>
        ) : (
          <Link to="/sign-in" className={btn.primary}>
            Sign in / Sign up
          </Link>
        )}
      </div>
    </header>
  )
}
