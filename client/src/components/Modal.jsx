import { useEffect, useRef } from 'react'

// A pop-up window built on the browser's own <dialog> element (it dims the page, traps focus and
// closes on Escape). The page owns `open`; Escape or a click on the dimmed area calls onClose.
// ConfirmDialog, the roster picker and the new-team form are all built from this.
export default function Modal({ open, onClose, width = '28rem', children }) {
  const ref = useRef(null)

  // Open or close the real dialog whenever `open` changes.
  useEffect(() => {
    const dialog = ref.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault()
        onClose()
      }}
      onClick={(e) => {
        if (e.target === ref.current) onClose()
      }}
      style={{ width: `min(94vw, ${width})` }}
      className="m-auto rounded-2xl p-0 shadow-2xl backdrop:bg-slate-900/50"
    >
      {children}
    </dialog>
  )
}
