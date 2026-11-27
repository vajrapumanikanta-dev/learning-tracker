import { useCallback, useEffect, useState } from 'react'
import { Bell, Check, X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { notificationApi } from '../api/notifications.js'

const REFRESH_INTERVAL_MS = 5 * 60 * 1000

function notificationPath(item) {
  return item.source_type === 'revision'
    ? `/revisions/${item.source_id}`
    : `/assignments/${item.source_id}`
}

function NotificationBell() {
  const [collection, setCollection] = useState({ unread_count: 0, items: [] })
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState('')
  const navigate = useNavigate()

  const refresh = useCallback(async () => {
    try {
      const current = await notificationApi.list()
      setCollection(current)
      setError('')
    } catch (loadError) {
      setError(
        loadError.response?.data?.error?.message ||
        'In-app reminders are temporarily unavailable.',
      )
    }
  }, [])

  useEffect(() => {
    const initialRequest = window.setTimeout(() => refresh(), 0)
    const timer = window.setInterval(refresh, REFRESH_INTERVAL_MS)
    return () => {
      window.clearTimeout(initialRequest)
      window.clearInterval(timer)
    }
  }, [refresh])

  async function markAllRead() {
    try {
      await notificationApi.markAllRead()
      await refresh()
    } catch (requestError) {
      setError(requestError.response?.data?.error?.message || 'Notifications could not be updated.')
    }
  }

  async function openItem(item) {
    setBusyId(item.id)
    try {
      if (!item.read_at) await notificationApi.markRead(item.id)
      setOpen(false)
      navigate(notificationPath(item))
      await refresh()
    } catch (requestError) {
      setError(requestError.response?.data?.error?.message || 'Notification could not be opened.')
    } finally {
      setBusyId('')
    }
  }

  async function dismiss(item) {
    setBusyId(item.id)
    try {
      await notificationApi.dismiss(item.id)
      await refresh()
    } catch (requestError) {
      setError(requestError.response?.data?.error?.message || 'Notification could not be dismissed.')
    } finally {
      setBusyId('')
    }
  }

  return (
    <div className="notification-menu">
      <button
        aria-expanded={open}
        aria-label={`Notifications${collection.unread_count ? `, ${collection.unread_count} unread` : ''}`}
        className="icon-button notification-menu__trigger"
        onClick={() => setOpen((value) => !value)}
        type="button"
      >
        <Bell aria-hidden="true" size={18} />
        {collection.unread_count > 0 && <span className="notification-menu__count">{collection.unread_count > 99 ? '99+' : collection.unread_count}</span>}
      </button>
      {open && (
        <section aria-label="In-app reminders" className="notification-panel">
          <header className="notification-panel__header">
            <div>
              <h2>Reminders</h2>
              <p>{collection.unread_count} unread</p>
            </div>
            <div>
              {collection.unread_count > 0 && (
                <button className="notification-panel__mark-read" onClick={markAllRead} type="button">
                  <Check aria-hidden="true" size={14} /> Mark all read
                </button>
              )}
              <button aria-label="Close reminders" className="icon-button" onClick={() => setOpen(false)} type="button">
                <X aria-hidden="true" size={16} />
              </button>
            </div>
          </header>
          {error && <p className="notification-panel__error" role="alert">{error}</p>}
          <div className="notification-panel__items">
            {collection.items.length === 0 ? (
              <p className="notification-panel__empty">No upcoming or overdue reminders.</p>
            ) : collection.items.map((item) => (
              <article
                className={`notification-item${item.read_at ? '' : ' notification-item--unread'}`}
                key={item.id}
              >
                <button
                  className="notification-item__open"
                  disabled={busyId === item.id}
                  onClick={() => openItem(item)}
                  type="button"
                >
                  <strong>{item.title}</strong>
                  <span>{item.message}</span>
                  <small>{new Date(`${item.due_date}T12:00:00`).toLocaleDateString()}</small>
                </button>
                <button
                  aria-label={`Dismiss ${item.title}`}
                  className="icon-button"
                  disabled={busyId === item.id}
                  onClick={() => dismiss(item)}
                  type="button"
                >
                  <X aria-hidden="true" size={14} />
                </button>
              </article>
            ))}
          </div>
          <p className="notification-panel__footnote">Reminders are generated in-app for items due within 7 days or already overdue.</p>
        </section>
      )}
    </div>
  )
}

export default NotificationBell
