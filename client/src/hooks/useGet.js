import { useCallback, useEffect, useState } from 'react'
import api from '../api/client'

// Loads data for a page: GET `url` (with optional query `params`) and gives back
// { data, error, loading, reload, refresh, setData }. It reloads whenever the url or params change,
// and ignores an answer that arrives after the page moved on. `error` is the axios error, so a page
// can check error.response?.status (for example a 404).
//   reload()   fetch again and show the loading state while waiting.
//   refresh()  fetch again quietly: the current data stays on screen until the new data arrives.
//   setData(f) replace the data in memory (f gets the current data) after a change you already know
//              the result of, so nothing needs refetching.
export default function useGet(url, params) {
  // params is a new object on every render, so we compare its text form instead.
  const paramsKey = JSON.stringify(params ?? {})
  const [version, setVersion] = useState(0)
  const [tick, setTick] = useState(0)
  const key = `${url}${paramsKey}#${version}`
  const [result, setResult] = useState({ key: null, data: null, error: null })

  useEffect(() => {
    let cancelled = false
    const thisKey = `${url}${paramsKey}#${version}`
    api
      .get(url, { params: JSON.parse(paramsKey) })
      .then((res) => !cancelled && setResult({ key: thisKey, data: res.data, error: null }))
      .catch((error) => !cancelled && setResult({ key: thisKey, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [url, paramsKey, version, tick])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  const refresh = useCallback(() => setTick((t) => t + 1), [])
  const setData = useCallback((change) => setResult((r) => ({ ...r, data: change(r.data) })), [])

  // We are "loading" whenever the stored answer belongs to a different request than the current one.
  const loading = result.key !== key
  return { data: loading ? null : result.data, error: loading ? null : result.error, loading, reload, refresh, setData }
}
