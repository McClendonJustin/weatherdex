import { useCallback, useEffect, useState } from 'react'
import api from '../api/client'

const memory = new Map()

export function remember(url, answer) {
  memory.set(`${url}{}`, answer)
}


export default function useGet(url, params, { keepPrevious = false, cache = false } = {}) {
  const paramsKey = JSON.stringify(params ?? {})
  const [version, setVersion] = useState(0)
  const [tick, setTick] = useState(0)
  const key = `${url}${paramsKey}#${version}`
  const memoryKey = `${url}${paramsKey}`
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [shown, setShown] = useState(null)

  useEffect(() => {
    // Already remembered: nothing to fetch.
    if (cache && memory.has(memoryKey)) return
    let cancelled = false
    const thisKey = `${url}${paramsKey}#${version}`
    api
      .get(url, { params: JSON.parse(paramsKey) })
      .then((res) => {
        if (cache) memory.set(memoryKey, res.data)
        if (!cancelled) setResult({ key: thisKey, data: res.data, error: null })
      })
      .catch((error) => !cancelled && setResult({ key: thisKey, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [url, paramsKey, version, tick, cache, memoryKey])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  const refresh = useCallback(() => setTick((t) => t + 1), [])
  const setData = useCallback((change) => setResult((r) => ({ ...r, data: change(r.data) })), [])

  // A remembered answer is shown straight away. Otherwise we are "loading" whenever the stored answer
  // belongs to a different request than the current one.
  const cached = cache ? memory.get(memoryKey) : undefined
  const loading = cached === undefined && result.key !== key
  const error = loading || cached !== undefined ? null : result.error
  const current = cached !== undefined ? cached : loading ? null : result.data

  // Remember what is on screen (React allows setting state during render when it is guarded like this).
  if (keepPrevious && current !== null && shown !== current) setShown(current)

  const data = current ?? (keepPrevious && !error ? shown : null)
  return { data, error, loading, reload, refresh, setData }
}
