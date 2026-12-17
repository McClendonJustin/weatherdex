import { Route, Routes } from 'react-router'
import RequireAuth from './auth/RequireAuth'
import Layout from './components/Layout'
import Home from './pages/Home'
import NotFound from './pages/NotFound'
import PokemonDetail from './pages/PokemonDetail'
import PokemonSearch from './pages/PokemonSearch'
import ExpeditionDetail from './pages/ExpeditionDetail'
import ExpeditionNew from './pages/ExpeditionNew'
import Expeditions from './pages/Expeditions'
import Profile from './pages/Profile'
import Roster from './pages/Roster'
import SignIn from './pages/SignIn'
import TeamDetail from './pages/TeamDetail'
import Teams from './pages/Teams'

// The route table: which page shows at which URL. Everything sits inside <Layout> (header and footer).
// Pages inside <RequireAuth> need a login.
function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="sign-in" element={<SignIn />} />
        <Route path="pokemon" element={<PokemonSearch />} />
        <Route path="pokemon/:id" element={<PokemonDetail />} />

        <Route element={<RequireAuth />}>
          <Route path="roster" element={<Roster />} />
          <Route path="teams" element={<Teams />} />
          <Route path="teams/:id" element={<TeamDetail />} />
          <Route path="expeditions" element={<Expeditions />} />
          <Route path="expeditions/new" element={<ExpeditionNew />} />
          <Route path="expeditions/:id" element={<ExpeditionDetail />} />
          <Route path="profile" element={<Profile />} />
        </Route>

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}

export default App
