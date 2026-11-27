import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'

function isStandalone() {
  return (
    window.matchMedia('(display-mode: standalone)').matches ||
    window.navigator.standalone === true
  )
}

export function InstallPwaButton() {
  const [installPrompt, setInstallPrompt] = useState(null)
  const [installed, setInstalled] = useState(isStandalone)
  const [error, setError] = useState('')

  useEffect(() => {
    const displayMode = window.matchMedia('(display-mode: standalone)')
    const handleInstallAvailable = (event) => {
      event.preventDefault()
      setInstallPrompt(event)
    }
    const handleInstalled = () => {
      setInstalled(true)
      setInstallPrompt(null)
    }
    const handleDisplayModeChange = () => {
      if (displayMode.matches) handleInstalled()
    }

    window.addEventListener('beforeinstallprompt', handleInstallAvailable)
    window.addEventListener('appinstalled', handleInstalled)
    displayMode.addEventListener('change', handleDisplayModeChange)

    return () => {
      window.removeEventListener('beforeinstallprompt', handleInstallAvailable)
      window.removeEventListener('appinstalled', handleInstalled)
      displayMode.removeEventListener('change', handleDisplayModeChange)
    }
  }, [])

  async function installApp() {
    if (!installPrompt) return

    try {
      await installPrompt.prompt()
      const { outcome } = await installPrompt.userChoice
      if (outcome === 'accepted') setInstalled(true)
      setInstallPrompt(null)
      setError('')
    } catch {
      setError('Installation could not be started. Use your browser menu to install this app.')
      setInstallPrompt(null)
    }
  }

  if (installed) return null
  if (!installPrompt) {
    return error ? <span className="pwa-install-error" role="alert">{error}</span> : null
  }

  return (
    <>
      <button
        aria-label="Install Learning Tracker"
        className="pwa-install-button"
        onClick={installApp}
        type="button"
      >
        <Download aria-hidden="true" size={16} />
        <span>Install app</span>
      </button>
      {error && <span className="pwa-install-error" role="alert">{error}</span>}
    </>
  )
}

export function OfflineNotice() {
  const [offline, setOffline] = useState(() => !window.navigator.onLine)

  useEffect(() => {
    const handleOnline = () => setOffline(false)
    const handleOffline = () => setOffline(true)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  if (!offline) return null

  return (
    <div className="pwa-offline-notice" role="status">
      Offline: the app shell is available, but learning data and changes require a connection.
    </div>
  )
}
