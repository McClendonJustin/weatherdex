import { Link } from 'react-router'
import { btn } from '../lib/styles'

// Shown for any URL that matches no route.
export default function NotFound() {
  return (
    <main className="mx-auto max-w-md px-4 py-20 text-center">
      <p className="text-5xl">🌫️</p>
      <h1 className="mt-4 text-2xl font-bold">Page not found</h1>
      <p className="mt-2 text-slate-500">That page doesn’t exist, or it has moved.</p>
      <Link to="/" className={`${btn.primary} mt-6`}>Go home</Link>
    </main>
  )
}
