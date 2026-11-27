import { useEffect, useState } from 'react'
import { GraduationCap, LogOut, Menu, X } from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/useAuth.js'
import ApiStatus from './ApiStatus.jsx'
import NotificationBell from './NotificationBell.jsx'
import { InstallPwaButton, OfflineNotice } from './PwaControls.jsx'
import { navigationGroups, navigationItems } from '../data/navigation.js'

function Sidebar({ isOpen, onNavigate, onClose, currentPath }) {
  return (
    <>
      {isOpen && (
        <button
          aria-label="Close navigation"
          className="sidebar-backdrop"
          onClick={onClose}
          type="button"
        />
      )}
      <aside className={`sidebar${isOpen ? ' sidebar--open' : ''}`}>
        <div className="sidebar__brand">
          <span className="brand-mark">
            <GraduationCap aria-hidden="true" size={21} strokeWidth={2} />
          </span>
          <span className="brand-name">Learning<span>Track</span></span>
          <button
            className="icon-button sidebar__close"
            onClick={onClose}
            type="button"
            aria-label="Close navigation"
          >
            <X aria-hidden="true" size={19} />
          </button>
        </div>
        <div className="workspace-switcher">
          <span className="workspace-switcher__avatar">LT</span>
          <span className="workspace-switcher__copy">
            <strong>My workspace</strong>
            <small>Personal learning</small>
          </span>
          <span className="workspace-switcher__chevron" aria-hidden="true">⌄</span>
        </div>
        <nav className="sidebar__navigation" aria-label="Main navigation">
          {navigationGroups.map((group) => (
            <div className="nav-group" key={group.label}>
              <p className="nav-group__label">{group.label}</p>
              {group.items.map(({ label, path, icon: Icon }) => (
                <NavLink
                  className={({ isActive }) => {
                    const isRoadmapDetail =
                      path === '/roadmap' && currentPath.startsWith('/phases/')
                    return `nav-link${isActive || isRoadmapDetail ? ' nav-link--active' : ''}`
                  }}
                  end={path === '/'}
                  key={path}
                  onClick={onNavigate}
                  to={path}
                >
                  <Icon aria-hidden="true" size={18} strokeWidth={1.8} />
                  <span>{label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar__footer">
          <div className="sidebar__footer-icon">
            <GraduationCap aria-hidden="true" size={17} />
          </div>
          <p>Keep learning, one day at a time.</p>
          <span>Learning Tracker · Foundation</span>
        </div>
      </aside>
    </>
  )
}

function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  const { user, signOut } = useAuth()
  const location = useLocation()
  const currentItem = navigationItems.find(
    (item) =>
      item.path === location.pathname ||
      (item.path !== '/' && location.pathname.startsWith(`${item.path}/`)),
  )
  const currentPage =
    currentItem?.label ||
    (location.pathname.startsWith('/phases/') ? 'Learning Roadmap' : 'Dashboard')

  async function handleSignOut() {
    setLogoutError('')
    try {
      await signOut()
    } catch {
      setLogoutError('Sign out failed. Check your connection and try again.')
    }
  }

  useEffect(() => {
    function closeOnEscape(event) {
      if (event.key === 'Escape') {
        setSidebarOpen(false)
      }
    }

    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [])

  return (
    <div className="app-shell">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNavigate={() => setSidebarOpen(false)}
        currentPath={location.pathname}
      />
      <div className="app-main">
        <header className="topbar">
          <div className="topbar__leading">
            <button
              className="icon-button topbar__menu"
              onClick={() => setSidebarOpen(true)}
              type="button"
              aria-label="Open navigation"
              aria-expanded={sidebarOpen}
            >
              <Menu aria-hidden="true" size={20} />
            </button>
            <div className="topbar__breadcrumbs">
              <span>Workspace</span>
              <span className="topbar__separator">/</span>
              <strong>{currentPage}</strong>
            </div>
          </div>
          <div className="topbar__actions">
            <ApiStatus />
            <span className="topbar__divider" aria-hidden="true" />
            <InstallPwaButton />
            <NotificationBell />
            <span className="topbar__divider" aria-hidden="true" />
            <button
              aria-label="Sign out"
              className="logout-button"
              onClick={handleSignOut}
              title="Sign out"
              type="button"
            >
              <LogOut aria-hidden="true" size={16} />
              <span>Sign out</span>
            </button>
            <div className="user-avatar" aria-label={`Signed in as ${user.username}`}>
              {user.username.slice(0, 1).toUpperCase()}
            </div>
          </div>
        </header>
        <OfflineNotice />
        {logoutError && <p className="auth-logout-error" role="alert">{logoutError}</p>}
        <main className="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default AppLayout
