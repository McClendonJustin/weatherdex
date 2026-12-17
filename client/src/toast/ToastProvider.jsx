import { useCallback, useEffect, useRef, useState } from 'react'
import { ToastContext } from './useToast'

// Wraps the app so any page can flash a short message at the bottom of the screen (it fades after
// about 2.6 seconds). Used for "added", "saved", "removed" confirmations.
export default function ToastProvider({ children }) {
  const [message, setMessage] = useState('')
  const timer = useRef(null)

  const show = useCallback((text) => {
    setMessage(text)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setMessage(''), 2600)
  }, [])

  // Stop the timer if the provider ever goes away.
  useEffect(() => () => clearTimeout(timer.current), [])

  return (
    <ToastContext.Provider value={show}>
      {children}
      {message && (
        <div
          role="status"
          className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full bg-slate-900 px-5 py-2.5 text-sm font-medium text-white shadow-lg"
        >
          {message}
        </div>
      )}
    </ToastContext.Provider>
  )
}
