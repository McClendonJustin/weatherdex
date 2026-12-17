import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  // Turns on React (JSX, fast refresh) and Tailwind's build step.
  plugins: [react(), tailwindcss()],
  server: {
    // In development, any request starting with /api is forwarded to Django, so the browser only
    // talks to one address and CORS never comes up. Set VITE_PROXY_TARGET to point at another
    // backend (for example the live server). No path rewrite: Django's routes really start with /api.
    proxy: {
      '/api': {
        target: process.env.VITE_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
