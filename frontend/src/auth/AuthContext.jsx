import { useCallback, useEffect, useState } from 'react'
import {
  fetchCsrfToken,
  fetchCurrentUser,
  login as requestLogin,
  logout as requestLogout,
} from '../api/auth.js'
import { setCsrfToken } from '../api/client.js'
import { AuthContext } from './context.js'

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState({ status: 'checking', user: null })

  const loadSession = useCallback(async () => {
    try {
      const user = await fetchCurrentUser()
      const csrfToken = await fetchCsrfToken()
      return { status: 'authenticated', user, csrfToken }
    } catch (error) {
      return {
        status: error.response?.status === 401 ? 'unauthenticated' : 'unavailable',
        user: null,
        csrfToken: null,
      }
    }
  }, [])

  const applySession = useCallback(({ status, user, csrfToken }) => {
    setCsrfToken(csrfToken)
    setAuth({ status, user })
  }, [])

  const checkSession = useCallback(() => {
    setAuth({ status: 'checking', user: null })
    void loadSession().then(applySession)
  }, [applySession, loadSession])

  const retrySession = useCallback(() => {
    checkSession()
  }, [checkSession])

  useEffect(() => {
    let active = true
    const handleExpiredSession = () => {
      setCsrfToken(null)
      setAuth({ status: 'unauthenticated', user: null })
    }

    window.addEventListener('auth:expired', handleExpiredSession)
    void loadSession().then((session) => {
      if (active) applySession(session)
    })
    return () => {
      active = false
      window.removeEventListener('auth:expired', handleExpiredSession)
    }
  }, [applySession, loadSession])

  const signIn = useCallback(async (credentials) => {
    try {
      const user = await requestLogin(credentials)
      const csrfToken = await fetchCsrfToken()
      setCsrfToken(csrfToken)
      setAuth({ status: 'authenticated', user })
    } catch (error) {
      setCsrfToken(null)
      setAuth({ status: 'unauthenticated', user: null })
      throw error
    }
  }, [])

  const signOut = useCallback(async () => {
    await requestLogout()
    setCsrfToken(null)
    setAuth({ status: 'unauthenticated', user: null })
  }, [])

  return (
    <AuthContext.Provider
      value={{
        ...auth,
        checkSession: retrySession,
        signIn,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
