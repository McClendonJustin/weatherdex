import { useCallback, useEffect, useState } from 'react'
import api from '../api/client'

// Answers remembered for this visit (until the tab is reloaded), keyed by url + params. Only
// requests that ask for it with { cache: true } read or write it.
const memory = new Map()

// Saves an answer under a url we know it is also the answer for. Used by EvolutionChain: one request
// returns the whole family, so every family member's page can reuse it.
export function remember(url, answer) {
  memory.set(`${url}{}`, answer)
}

// Loads data for a page: GET `url` (with optional query `params`) and gives back
// { data, error, loading, reload, refresh, setData }. It reloads whenever the url or params change,
// and ignores an answer that arrives after the page moved on. `error` is the axios error, so a page
// can check error.response?.status (for example a 404).
//   reload()   fetch again and show the loading state while waiting.
//   refresh()  fetch again quietly: the current data stays on screen until the new data arrives.
//   setData(f) replace the data in memory (f gets the current data) after a change you already know
//              the result of, so nothing needs refetching.
// Optional third argument, both off by default so every existing page behaves as before:
//   keepPrevious  while a new url/params loads, `data` keeps the last good answer instead of going
//                 null (`loading` is still true). Lets a page stay on screen and dim, not flash a spinner.
//   cache         remember successful answers for this visit and answer repeats instantly with no
//                 request. For data that never changes (Pokémon); don't combine with reload/refresh/setData.
export default function useGet(url, params, { keepPrevious = false, cache = false } = {}) {
  // params is a new object on every render, so we compare its text form instead.
  const paramsKey = JSON.stringify(params ?? {})
  const [version, setVersion] = useState(0)
  const [tick, setTick] = useState(0)
  const key = `${url}${paramsKey}#${version}`
  const memoryKey = `${url}${paramsKey}`
  const [result, setResult] = useState({ key: null, data: null, error: null })
  // The last data that was on screen, so keepPrevious has something to hold on to.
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
