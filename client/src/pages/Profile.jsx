import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'
import api, { TOKEN_KEY } from '../api/client'
import { useAuth } from '../auth/useAuth'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import { parseApiError } from '../lib/errors'
import { setStepsHidden, stepsHidden } from '../lib/onboarding'
import { btn, inputCls } from '../lib/styles'
import { useToast } from '../toast/useToast'

// A white box with a title and a one-line explanation, used for each section of the profile.
function Card({ title, sub, tone = 'ring-slate-200', children }) {
  return (
    <section className={`rounded-2xl bg-white p-6 shadow-sm ring-1 ${tone}`}>
      <h2 className="text-lg font-bold">{title}</h2>
      <p className="mb-4 mt-1 text-sm text-slate-500">{sub}</p>
      {children}
    </section>
  )
}

// A labelled input. `error` is the problem text for this field, shown in red underneath.
function Field({ id, label, error, ...input }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium text-slate-700">{label}</label>
      <input id={id} className={`${inputCls} ${error ? '!ring-rose-400' : ''}`} {...input} />
      {error && <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>}
    </div>
  )
}

// The signed-in trainer's profile: read-only account facts, rename, change password and delete account.
// Everything goes through /api/v1/auth/me/ (PATCH to change the name and/or password, DELETE to remove the account).
export default function Profile() {
  const { user, setUser } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()

  const [name, setName] = useState(user.trainer_name)
  const [nameErrors, setNameErrors] = useState({})
  const [passwords, setPasswords] = useState({ current: '', next: '', confirm: '' })
  const [passwordErrors, setPasswordErrors] = useState({})
  const [deleting, setDeleting] = useState(false)
  const [deletePassword, setDeletePassword] = useState('')
  const [deleteError, setDeleteError] = useState('')
  const [busy, setBusy] = useState('') // which request is running: 'name', 'password' or 'delete'
  const accountDeleted = useRef(false)
  const [stepsOff, setStepsOff] = useState(() => stepsHidden(user)) // did they pick "Do not show again" on Home?

  // After the account is deleted we navigate home, and only forget the login once this page has actually
  // left the screen. Clearing it sooner would let the signed-in-only route guard bounce us to /sign-in.
  useEffect(
    () => () => {
      if (accountDeleted.current) {
        localStorage.removeItem(TOKEN_KEY)
        setUser(null)
      }
    },
    [setUser],
  )

  // PATCH /api/v1/auth/me/ with the new trainer name; the response carries the updated user for the header.
  const saveName = async (e) => {
    e.preventDefault()
    setNameErrors({})
    const next = name.trim()
    if (next === user.trainer_name) {
      setNameErrors({ trainer_name: 'That’s already your trainer name.' })
      return
    }
    setBusy('name')
    try {
      const res = await api.patch('/v1/auth/me/', { trainer_name: next })
      setUser(res.data.user)
      setName(res.data.user.trainer_name)
      toast('Trainer name updated')
    } catch (err) {
      const { fields, message } = parseApiError(err)
      setNameErrors({ ...fields, ...(message ? { trainer_name: fields.trainer_name || message } : {}) })
    } finally {
      setBusy('')
    }
  }

  // PATCH /api/v1/auth/me/ with the current and new password. The confirm box is only checked here.
  const savePassword = async (e) => {
    e.preventDefault()
    setPasswordErrors({})
    if (!passwords.current) return setPasswordErrors({ current_password: 'Enter your current password.' })
    if (passwords.next !== passwords.confirm) return setPasswordErrors({ confirm: 'The new passwords don’t match.' })
    setBusy('password')
    try {
      const res = await api.patch('/v1/auth/me/', { current_password: passwords.current, new_password: passwords.next })
      // The server rotates the login token when the password changes; keep the new one so we stay signed in.
      if (res.data.token) localStorage.setItem(TOKEN_KEY, res.data.token)
      setPasswords({ current: '', next: '', confirm: '' })
      toast('Password changed')
    } catch (err) {
      const { fields, message } = parseApiError(err)
      setPasswordErrors({ ...fields, ...(message ? { current_password: message } : {}) })
    } finally {
      setBusy('')
    }
  }

  const openDelete = () => {
    setDeletePassword('')
    setDeleteError('')
    setDeleting(true)
  }

  // DELETE /api/v1/auth/me/ with the password. On success the account, roster, teams and expeditions are gone,
  // so we head to the home page (the login is forgotten when this page unmounts, see the effect above).
  const deleteAccount = async (e) => {
    e.preventDefault()
    setBusy('delete')
    setDeleteError('')
    try {
      await api.delete('/v1/auth/me/', { data: { password: deletePassword } })
      accountDeleted.current = true
      toast('Account deleted')
      navigate('/')
    } catch (err) {
      const { fields, message } = parseApiError(err)
      setDeleteError(fields.password || message)
    } finally {
      setBusy('')
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="text-2xl font-extrabold">Your profile</h1>

      <div className="mt-6 space-y-6">
        <Card title="Account" sub="Your email is used to sign in and can’t be changed.">
          <dl className="grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-slate-500">Email</dt>
              <dd className="break-all font-medium">{user.email}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Roster</dt>
              <dd className="font-medium">{user.rosters?.length ?? 0} Pokémon · {user.teams?.length ?? 0} teams</dd>
            </div>
          </dl>
        </Card>

        <Card title="Getting-started steps" sub="The short checklist on the Home page that points you to your roster, an expedition and a team.">
          {stepsOff ? (
            <button className={btn.secondary} onClick={() => { setStepsHidden(user, false); setStepsOff(false); toast('Steps will show on Home again') }}>
              Show the steps on Home again
            </button>
          ) : (
            <p className="text-sm text-slate-600">They are turned on. Use “Do not show again” on the Home page to hide them.</p>
          )}
        </Card>

        <Card title="Trainer name" sub="Shown on the community feed. 5 or more letters, numbers, - or _.">
          <form onSubmit={saveName} noValidate className="flex flex-wrap items-start gap-3">
            <div className="min-w-56 flex-1">
              <Field id="trainer-name" label="Trainer name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" error={nameErrors.trainer_name} />
            </div>
            <button className={`${btn.primary} mt-6`} disabled={busy === 'name'}>{busy === 'name' ? 'Saving…' : 'Save name'}</button>
          </form>
        </Card>

        <Card title="Change password" sub="You’ll need your current password.">
          <form onSubmit={savePassword} noValidate className="space-y-4">
            {/* Hidden username so password managers know which account this password belongs to. */}
            <input type="text" name="username" value={user.trainer_name} autoComplete="username" className="sr-only" tabIndex={-1} aria-hidden="true" readOnly />
            <Field id="current-password" type="password" label="Current password" autoComplete="current-password" value={passwords.current} onChange={(e) => setPasswords((p) => ({ ...p, current: e.target.value }))} error={passwordErrors.current_password} />
            <Field id="new-password" type="password" label="New password" autoComplete="new-password" value={passwords.next} onChange={(e) => setPasswords((p) => ({ ...p, next: e.target.value }))} error={passwordErrors.new_password} />
            <Field id="confirm-password" type="password" label="Confirm new password" autoComplete="new-password" value={passwords.confirm} onChange={(e) => setPasswords((p) => ({ ...p, confirm: e.target.value }))} error={passwordErrors.confirm} />
            <button className={btn.primary} disabled={busy === 'password'}>{busy === 'password' ? 'Saving…' : 'Change password'}</button>
          </form>
        </Card>

        <Card
          title="Delete account"
          sub="This permanently deletes your account, roster, teams and expeditions. It can’t be undone. You can register again afterwards with the same email."
          tone="ring-rose-300"
        >
          <button className={btn.dangerSolid} onClick={openDelete}>Delete my account…</button>
        </Card>
      </div>

      <Modal open={deleting} onClose={() => setDeleting(false)}>
        <form onSubmit={deleteAccount} className="p-6">
          <h2 className="text-lg font-bold text-rose-700">Delete your account?</h2>
          <p className="mt-2 text-sm text-slate-600">Everything you’ve built will be erased. Type your password to confirm.</p>
          <input
            type="password"
            className={`${inputCls} mt-3`}
            aria-label="Password"
            placeholder="Password"
            autoComplete="current-password"
            value={deletePassword}
            onChange={(e) => setDeletePassword(e.target.value)}
          />
          {deleteError && <div className="mt-3"><ErrorMessage>{deleteError}</ErrorMessage></div>}
          <div className="mt-6 flex justify-end gap-3">
            <button type="button" className={btn.secondary} onClick={() => setDeleting(false)} disabled={busy === 'delete'}>Keep my account</button>
            <button className={`${btn.dangerSolid} disabled:cursor-not-allowed disabled:opacity-40`} disabled={!deletePassword || busy === 'delete'}>
              {busy === 'delete' ? 'Deleting…' : 'Delete forever'}
            </button>
          </div>
        </form>
      </Modal>
    </main>
  )
}
