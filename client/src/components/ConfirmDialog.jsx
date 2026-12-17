import { btn } from '../lib/styles'
import Modal from './Modal'

// An "Are you sure?" pop-up. The page owns `open`; Confirm calls onConfirm, and Cancel, Escape or a
// click outside call onCancel. tone="danger" makes the confirm button red.
export default function ConfirmDialog({ open, title, children, confirmText = 'Confirm', cancelText = 'Cancel', tone = 'primary', busy = false, onConfirm, onCancel }) {
  return (
    <Modal open={open} onClose={onCancel}>
      <div className="p-6">
        <h2 className="text-lg font-bold text-slate-900">{title}</h2>
        <div className="mt-2 text-sm text-slate-600">{children}</div>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" className={btn.secondary} onClick={onCancel} disabled={busy}>
            {cancelText}
          </button>
          <button type="button" className={tone === 'danger' ? btn.dangerSolid : btn.primary} onClick={onConfirm} disabled={busy}>
            {busy ? 'Please wait…' : confirmText}
          </button>
        </div>
      </div>
    </Modal>
  )
}
