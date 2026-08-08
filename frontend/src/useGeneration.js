import { useEffect, useRef, useState } from 'react'

const POLL_INTERVAL_MS = 2000

export function useGeneration() {
  const [state, setState] = useState('idle')
  const [audioUrl, setAudioUrl] = useState(null)
  const [errorMessage, setErrorMessage] = useState(null)
  const timerRef = useRef(null)

  useEffect(() => () => clearInterval(timerRef.current), [])

  function stopPolling() {
    clearInterval(timerRef.current)
  }

  async function generate(request) {
    stopPolling()
    setAudioUrl(null)
    setErrorMessage(null)
    setState('generating')

    let jobId
    try {
      const response = await fetch('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Generation request failed')
      }
      jobId = data.job_id
    } catch (error) {
      setErrorMessage(error.message)
      setState('error')
      return
    }

    timerRef.current = setInterval(async () => {
      try {
        const status = await fetch(`/status/${jobId}`).then((res) => res.json())
        if (status.state === 'done') {
          stopPolling()
          setAudioUrl(`/result/${jobId}`)
          setState('done')
        } else if (status.state === 'error') {
          stopPolling()
          setErrorMessage(status.error || 'Generation failed')
          setState('error')
        }
      } catch {
        stopPolling()
        setErrorMessage('Lost connection to the backend')
        setState('error')
      }
    }, POLL_INTERVAL_MS)
  }

  return { state, audioUrl, errorMessage, generate }
}