import { useEffect, useRef, useState } from 'react'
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
//
// How it changes with the screen width (lg = 1024px, 680px are the two breakpoints):
//   1024px and up   everything on one row.
//   680px to 1023px  row 1: logo, links, Boosts and the account bubble. Row 2: the search box.
//   under 680px      row 1: logo and a menu (hamburger) button, plus "Sign in" when signed out.
//                    Row 2: the search box. The links, Boosts and the account items open from the menu button.
// The `order-*` classes below put the pieces in the right order for each width.
export default function Header() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const menuRef = useRef(null)
  // Whether the weather-boosts chart pop-up (WeatherBoostsModal) is showing.
  const [boostsOpen, setBoostsOpen] = useState(false)
  // Whether the small-screen menu panel (links, Boosts, account) is open. Wider screens ignore it.
  const [menuOpen, setMenuOpen] = useState(false)

  // Lets the Escape key close the small-screen menu while it is open.
  useEffect(() => {
    if (!menuOpen) return
    const onKey = (e) => {
      if (e.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [menuOpen])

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

  // Closes the account dropdown (wide screens) and the small-screen menu panel.
  const closeMenu = () => {
    if (menuRef.current) menuRef.current.open = false
    setMenuOpen(false)
  }

  // Go home first, then log out, so a protected page's route guard doesn't redirect to /sign-in instead.
  const onSignOut = async () => {
    closeMenu()
    navigate('/')
    await logout()
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3 min-[680px]:gap-x-5">
        <Link to="/" className="order-1 text-xl font-extrabold tracking-tight text-sky-700">
          ⛈️ Weatherdex
        </Link>

        {/* The menu button, shown only under 680px. It opens and closes the panel below. When signed out, the
            "Sign in" button next to it already takes the free space on the right, so only signed-in users get ml-auto. */}
        <button
          type="button"
          onClick={() => setMenuOpen((open) => !open)}
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={menuOpen}
          aria-controls="site-menu"
          className={`order-3 grid h-9 w-9 place-items-center rounded-lg text-slate-700 hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 min-[680px]:hidden ${user ? 'ml-auto' : ''}`}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true" className="h-5 w-5">
            {menuOpen ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
          </svg>
        </button>

        {/* The page links (signed-in only) and the Boosts button share one row with the same small gap, so
            Boosts sits as far from Expeditions as the links sit from each other. Boosts is a button, not a
            page link, which is why it stays outside the <nav>. Under 680px this is the menu panel: hidden until
            the menu button is pressed, then a full-width column. Clicking a link closes it. */}
        <div
          id="site-menu"
          className={`${menuOpen ? 'flex' : 'hidden'} order-4 w-full flex-col items-stretch gap-1 min-[680px]:order-2 min-[680px]:flex min-[680px]:w-auto min-[680px]:flex-row min-[680px]:flex-wrap min-[680px]:items-center`}
        >
          {user && (
            <nav onClick={() => setMenuOpen(false)} className="flex flex-col gap-1 min-[680px]:flex-row min-[680px]:items-center">
              <NavItem to="/">Home</NavItem>
              <NavItem to="/roster">Roster</NavItem>
              <NavItem to="/teams">Teams</NavItem>
              <NavItem to="/expeditions">Expeditions</NavItem>
            </nav>
          )}

          {/* Opens the weather-boosts chart. Shown to everyone, since the chart is public information. */}
          <button
            type="button"
            onClick={() => {
              setMenuOpen(false)
              setBoostsOpen(true)
            }}
            aria-label="Weather boost chart"
            title="Which types each weather boosts"
            className="whitespace-nowrap rounded-lg px-3 py-1.5 text-left text-sm font-medium text-slate-600 hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
          >
            ⚡ Boosts
          </button>

          {/* The account items for small screens, where the round account button is hidden: the full trainer
              name (cut off with … if long), Profile and Sign out. Hidden from 680px up. */}
          {user && (
            <div className="mt-1 border-t border-slate-100 pt-2 min-[680px]:hidden">
              <p className="px-3 text-xs text-slate-500">Signed in as</p>
              <p className="truncate px-3 text-sm font-semibold text-slate-800">{user.trainer_name}</p>
              <Link to="/profile" onClick={closeMenu} className="mt-1 block rounded-lg px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100">
                Profile
              </Link>
              <button onClick={onSignOut} className="block w-full rounded-lg px-3 py-1.5 text-left text-sm text-rose-700 hover:bg-rose-50">
                Sign out
              </button>
            </div>
          )}
        </div>

        {/* Kept outside the menu panel on purpose: a pop-up inside a hidden panel would not show. */}
        <WeatherBoostsModal open={boostsOpen} onClose={() => setBoostsOpen(false)} />

        <form onSubmit={onSearch} role="search" className="order-5 flex w-full gap-2 lg:order-3 lg:ml-auto lg:w-80">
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
          <details ref={menuRef} className="relative order-3 ml-auto hidden min-[680px]:block lg:order-4 lg:ml-0">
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
          // The label is shortened under 680px so the logo, this button and the menu button fit on one row.
          <Link to="/sign-in" className={`${btn.primary} order-2 ml-auto min-[680px]:order-3 lg:order-4 lg:ml-0`}>
            <span className="min-[680px]:hidden">Sign in</span>
            <span className="hidden min-[680px]:inline">Sign in / Sign up</span>
          </Link>
        )}
      </div>
    </header>
  )
}
