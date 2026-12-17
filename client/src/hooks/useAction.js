import { useCallback, useState } from 'react'
import { parseApiError } from '../lib/errors'

// For buttons that change something on the server. run(async () => { ...api calls... }) marks the
// page busy while it works, catches a failed request and turns Django's error into `message`, and
// always un-busies afterwards. Show `message` in an ErrorMessage and disable buttons while `busy`.
// run() resolves to true if the action worked and false if it failed.
export default function useAction() {
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  const run = useCallback(async (action) => {
    setBusy(true)
    setMessage('')
    try {
      await action()
      return true
    } catch (err) {
      setMessage(parseApiError(err).message || 'Something went wrong. Please try again.')
      return false
    } finally {
      setBusy(false)
    }
  }, [])

  return { busy, message, setMessage, run }
}
