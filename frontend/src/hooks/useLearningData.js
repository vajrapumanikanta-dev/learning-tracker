import { useCallback, useEffect, useState } from 'react'

export default function useLearningData(load) {
  const [result, setResult] = useState({
    status: 'loading',
    data: null,
    error: '',
    load: null,
    revision: -1,
  })
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    load(controller.signal)
      .then((data) => {
        setResult({ status: 'success', data, error: '', load, revision })
      })
      .catch((error) => {
        if (!controller.signal.aborted) {
          setResult({
            status: 'error',
            data: null,
            load,
            revision,
            error:
              error.response?.data?.error?.message ||
              'The learning data could not be loaded. Please try again.',
          })
        }
      })

    return () => controller.abort()
  }, [load, revision])

  const reload = useCallback(() => {
    setRevision((value) => value + 1)
  }, [])

  const isCurrentRequest = result.load === load && result.revision === revision
  return {
    status: isCurrentRequest ? result.status : 'loading',
    data: isCurrentRequest ? result.data : null,
    error: isCurrentRequest ? result.error : '',
    reload,
  }
}
