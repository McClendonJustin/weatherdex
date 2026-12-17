import { useCallback, useEffect, useState } from 'react'
import api, { TOKEN_KEY, UNAUTHORIZED_EVENT } from '../api/client'
import { AuthContext } from './useAuth'

// Wraps the whole app and shares who is logged in. `user` is null when signed out, and `loading`
// is true until we know (so pages don't flash the signed-out view on a reload).
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(localStorage.getItem(TOKEN_KEY)))

  // On first load: if a token is saved, ask Django who it belongs to (GET /api/v1/auth/me/).
  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) return
    api
      .get('/v1/auth/me/')
      .then((res) => setUser(res.data))
      .catch(() => localStorage.removeItem(TOKEN_KEY))
      .finally(() => setLoading(false))
  }, [])

  // The axios client announces a 401 on a logged-in request; here we drop the user from state.
  useEffect(() => {
    const onUnauthorized = () => setUser(null)
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
  }, [])

  // Saves the token Django returned and remembers the user.
  const startSession = useCallback((data) => {
    localStorage.setItem(TOKEN_KEY, data.token)
    setUser(data.user)
  }, [])

  // POST /api/v1/auth/login/ (the identifier can be a trainer name or an email). Errors are thrown to the form.
  const login = useCallback(
    async (identifier, password) => {
      const res = await api.post('/v1/auth/login/', { username: identifier, password })
      startSession(res.data)
    },
    [startSession],
  )

  // POST /api/v1/auth/register/, which also logs the new account in.
  const register = useCallback(
    async (form) => {
      const res = await api.post('/v1/auth/register/', form)
      startSession(res.data)
    },
    [startSession],
  )

  // POST /api/v1/auth/logout/ deletes the token on the server; we forget it here either way.
  const logout = useCallback(async () => {
    try {
      await api.post('/v1/auth/logout/')
    } catch {
      // The token may already be invalid; signing out locally is still the right result.
    }
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}
