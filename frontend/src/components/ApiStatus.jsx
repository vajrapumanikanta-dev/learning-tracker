import { AlertCircle, CheckCircle2, RefreshCw } from 'lucide-react'
import useApiHealth from '../hooks/useApiHealth.js'
import { LoadingIndicator } from './ui.jsx'

function ApiStatus() {
  const { status, retry } = useApiHealth()

  if (status === 'loading') {
    return (
      <div className="api-status api-status--loading" aria-label="Checking API">
        <LoadingIndicator label="Checking connection" />
      </div>
    )
  }

  if (status === 'connected') {
    return (
      <div className="api-status api-status--connected" role="status">
        <CheckCircle2 aria-hidden="true" size={16} />
        <span>API connected</span>
      </div>
    )
  }

  return (
    <div className="api-status api-status--disconnected" role="status">
      <AlertCircle aria-hidden="true" size={16} />
      <span>API unavailable</span>
      <button
        className="api-status__retry"
        type="button"
        onClick={retry}
        aria-label="Retry API connection"
        title="Retry connection"
      >
        <RefreshCw aria-hidden="true" size={14} />
      </button>
    </div>
  )
}

export default ApiStatus
