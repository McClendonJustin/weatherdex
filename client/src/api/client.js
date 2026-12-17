import axios from 'axios'

// The key the login token is stored under in the browser's localStorage.
export const TOKEN_KEY = 'weatherdex_token'

// The one axios instance the whole app uses. Every request goes to /api/... (Vite proxies it to
// Django in development, Nginx does in production).
const api = axios.create({ baseURL: '/api' })

// Before each request: if the user is logged in, send their token the way Django's TokenAuthentication expects.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Token ${token}`
  }
  return config
})

// The event name AuthContext listens for to find out the session ended.
export const UNAUTHORIZED_EVENT = 'weatherdex:unauthorized'

// After each response: a 401 on a request that carried a token means the token is no longer valid,
// so forget it and announce it. (A wrong password on the login page is also a 401, but it carried
// no token, so it doesn't trigger this.)
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const hadToken = Boolean(error.config?.headers?.Authorization)
    if (error.response?.status === 401 && hadToken) {
      localStorage.removeItem(TOKEN_KEY)
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT))
    }
    return Promise.reject(error)
  },
)

export default api
