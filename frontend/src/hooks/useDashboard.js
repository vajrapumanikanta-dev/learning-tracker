import { useCallback, useEffect, useState } from 'react'
import { fetchDashboardSummary } from '../api/dashboard.js'

export default function useDashboard() {
  const [result, setResult] = useState({ status: 'loading', data: null })
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    fetchDashboardSummary(controller.signal)
      .then((data) => {
        setResult({ status: 'success', data })
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setResult({ status: 'error', data: null })
        }
      })

    return () => controller.abort()
  }, [retryCount])

  const retry = useCallback(() => {
    setResult({ status: 'loading', data: null })
    setRetryCount((count) => count + 1)
  }, [])

  return { ...result, retry }
}
