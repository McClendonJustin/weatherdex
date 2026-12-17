import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from './useAuth'
import Spinner from '../components/Spinner'

// A route wrapper for pages that need a login. While we're still checking the saved token it shows a
// spinner; signed-out visitors are sent to /sign-in, remembering where they were headed.
export default function RequireAuth() {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <Spinner />
  if (!user) return <Navigate to="/sign-in" replace state={{ from: location.pathname + location.search }} />
  return <Outlet />
}
