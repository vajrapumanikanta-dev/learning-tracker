import { useCallback, useEffect, useState } from 'react'
import { fetchApiHealth } from '../api/client.js'

export default function useApiHealth() {
  const [status, setStatus] = useState('loading')
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    fetchApiHealth(controller.signal)
      .then((health) => {
        setStatus(health.status === 'ok' ? 'connected' : 'disconnected')
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setStatus('disconnected')
        }
      })

    return () => controller.abort()
  }, [retryCount])

  const retry = useCallback(() => {
    setStatus('loading')
    setRetryCount((count) => count + 1)
  }, [])

  return { status, retry }
}
