import { useState } from 'react'
import api from '../api/client'
import { parseApiError } from '../lib/errors'
import { btn } from '../lib/styles'
import { useToast } from '../toast/useToast'
import ErrorMessage from './ErrorMessage'
import Modal from './Modal'
import TypePicker from './TypePicker'

// The form inside the pop-up: the Pokémon's picture and name, the two move-type pickers, and Save.
// PATCH /api/v1/roster/{id}/ changes the move types on the trainer's roster entry (the same request the
// Pokémon details page makes). The parent gives it a `key`, so it starts fresh for each member.
function Form({ member, onClose, onSaved }) {
  const toast = useToast()
  const { pokemon } = member
  const [fast, setFast] = useState(member.move_fast_type ?? null)
  const [charged, setCharged] = useState(member.move_charged_type ?? null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  const save = async () => {
    setBusy(true)
    setMessage('')
    try {
      await api.patch(`/v1/roster/${member.roster}/`, { move_fast_type: fast, move_charged_type: charged })
      toast(`${pokemon.name} updated`)
      onSaved()
      onClose()
    } catch (err) {
      setMessage(parseApiError(err).message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="p-5">
      <div className="flex items-center gap-4">
        <img src={pokemon.image} alt={pokemon.name} className="h-24 w-24 shrink-0 object-contain" />
        <div>
          <h2 className="text-xl font-bold">{pokemon.name}</h2>
          <p className="text-sm text-slate-500">No. {pokemon.pokedex_id}</p>
        </div>
      </div>

      <p className="mt-3 text-sm text-slate-500">
        This changes the move types on your roster entry, so it updates everywhere this Pokémon is used.
      </p>

      {message && <div className="mt-3"><ErrorMessage>{message}</ErrorMessage></div>}

      <div className="mt-4 space-y-5">
        <TypePicker label="Fast move type" value={fast} onChange={setFast} />
        <TypePicker label="Charged move type" value={charged} onChange={setCharged} />
      </div>

      <div className="mt-6 flex justify-end gap-3 border-t border-slate-100 pt-4">
        <button className={btn.secondary} onClick={onClose} disabled={busy}>Cancel</button>
        <button className={btn.primary} onClick={save} disabled={busy}>{busy ? 'Saving…' : 'Save'}</button>
      </div>
    </div>
  )
}

// The pop-up for a team member, opened from the Team page. `member` is the team member that was clicked
// (null keeps it closed); `onSaved` lets the page reload the team so the new move-type dots show.
export default function MemberEditModal({ member, onClose, onSaved }) {
  return (
    <Modal open={member !== null} onClose={onClose} width="32rem">
      {member && <Form key={member.id} member={member} onClose={onClose} onSaved={onSaved} />}
    </Modal>
  )
}
