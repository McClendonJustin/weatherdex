import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '../auth/useAuth'
import { parseApiError } from '../lib/errors'
import { btn, inputCls } from '../lib/styles'

// One labelled input with its hint or red error underneath (copied from the mockup's field()).
function Field({ id, label, type = 'text', value, onChange, placeholder, hint, error, autoComplete }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-slate-700">{label}</label>
      <input
        id={id}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        aria-invalid={error ? 'true' : undefined}
        className={`${inputCls} ${error ? 'ring-rose-400 focus:ring-rose-500' : ''}`}
      />
      {error ? (
        <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>
      ) : hint ? (
        <p className="mt-1 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  )
}

// The sign-in / create-account screen: two tabs on one card. Both call AuthContext, then send the
// user to the page they were trying to reach (or home).
export default function SignIn() {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  // The home page's "Create your free account" button opens this page straight on the sign-up tab.
  const [tab, setTab] = useState(location.state?.tab === 'up' ? 'up' : 'in')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})

  // Sign-in form values.
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  // Create-account form values.
  const [email, setEmail] = useState('')
  const [trainerName, setTrainerName] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirm, setConfirm] = useState('')

  // Already signed in? Nothing to do here.
  if (user) return <Navigate to="/" replace />

  const goBack = () => navigate(location.state?.from || '/', { replace: true })

  const switchTab = (next) => {
    setTab(next)
    setMessage('')
    setFieldErrors({})
  }

  // Sends the active form to Django and shows whatever it complains about.
  const onSubmit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setMessage('')
    setFieldErrors({})
    try {
      if (tab === 'in') {
        await login(identifier, password)
      } else {
        await register({ email, trainer_name: trainerName, password: newPassword, password_confirm: confirm })
      }
      goBack()
    } catch (err) {
      const parsed = parseApiError(err)
      setFieldErrors(parsed.fields)
      setMessage(parsed.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8">
        <div className="mb-6 grid grid-cols-2 rounded-lg bg-slate-100 p-1 text-sm font-semibold" role="tablist">
          {[
            ['in', 'Sign in'],
            ['up', 'Create account'],
          ].map(([key, text]) => (
            <button
              key={key}
              role="tab"
              type="button"
              aria-selected={tab === key}
              onClick={() => switchTab(key)}
              className={`rounded-md py-2 ${tab === key ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
            >
              {text}
            </button>
          ))}
        </div>

        {tab === 'in' ? (
          <>
            <h1 className="text-xl font-bold">Welcome back</h1>
            <p className="mb-5 mt-1 text-sm text-slate-500">Sign in with your trainer name or email.</p>
          </>
        ) : (
          <>
            <h1 className="text-xl font-bold">Join Weatherdex</h1>
            <p className="mb-5 mt-1 text-sm text-slate-500">Free. Build a roster and plan your first expedition.</p>
          </>
        )}

        {message && (
          <div role="alert" className="mb-4 rounded-lg bg-rose-50 p-3 text-sm font-medium text-rose-700 ring-1 ring-rose-200">
            {message}
          </div>
        )}

        <form className="space-y-4" onSubmit={onSubmit}>
          {tab === 'in' ? (
            <>
              <Field id="identifier" label="Trainer name or email" value={identifier} onChange={setIdentifier}
                autoComplete="username" error={fieldErrors.username} />
              <Field id="password" label="Password" type="password" value={password} onChange={setPassword}
                autoComplete="current-password" error={fieldErrors.password} />
            </>
          ) : (
            <>
              <Field id="email" label="Email" type="email" value={email} onChange={setEmail}
                placeholder="you@example.com" autoComplete="email"
                hint="Used to sign in. It can’t be changed later." error={fieldErrors.email} />
              <Field id="trainer-name" label="Trainer name" value={trainerName} onChange={setTrainerName}
                autoComplete="username"
                hint="5 or more letters, numbers, - or _. Other trainers see this." error={fieldErrors.trainer_name} />
              <Field id="new-password" label="Password" type="password" value={newPassword} onChange={setNewPassword}
                autoComplete="new-password"
                hint="At least 8 characters. Not a common password or all digits." error={fieldErrors.password} />
              <Field id="confirm" label="Confirm password" type="password" value={confirm} onChange={setConfirm}
                autoComplete="new-password" error={fieldErrors.password_confirm} />
            </>
          )}
          <button className={`${btn.primary} w-full`} disabled={busy}>
            {busy ? 'Please wait…' : tab === 'in' ? 'Sign in' : 'Create account'}
          </button>
        </form>
      </div>
    </main>
  )
}
