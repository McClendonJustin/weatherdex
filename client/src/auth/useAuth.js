import { createContext, useContext } from 'react'

// The shared "who is logged in" box. AuthProvider (AuthContext.jsx) fills it; components read it with useAuth().
export const AuthContext = createContext(null)

// Any component calls this to read the user or call login/register/logout.
export function useAuth() {
  return useContext(AuthContext)
}
