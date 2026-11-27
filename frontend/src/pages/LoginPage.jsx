import { useState } from 'react'
import { GraduationCap, ShieldCheck } from 'lucide-react'
import { InstallPwaButton, OfflineNotice } from '../components/PwaControls.jsx'
import { Button, LoadingIndicator } from '../components/ui.jsx'
import { useAuth } from '../auth/useAuth.js'

function AuthenticationUnavailable({ onRetry }) {
  return (
    <main className="auth-page">
      <OfflineNotice />
      <section className="auth-card" aria-labelledby="auth-unavailable-title">
        <div className="auth-brand">
          <span className="brand-mark">
            <GraduationCap aria-hidden="true" size={21} />
          </span>
          <span className="brand-name">Learning<span>Track</span></span>
        </div>
        <h1 id="auth-unavailable-title">Unable to verify your session</h1>
        <p>Connect to the application, then try again.</p>
        <Button onClick={onRetry}>Try again</Button>
        <InstallPwaButton />
      </section>
    </main>
  )
}

export default function LoginPage() {
  const { signIn } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await signIn({ username, password })
      setPassword('')
    } catch (requestError) {
      if (requestError.response?.status === 429) {
        setError('Too many sign-in attempts. Wait a little before trying again.')
      } else if (requestError.response?.status === 401) {
        setError('Username or password is incorrect.')
      } else {
        setError('Sign-in is unavailable. Check your connection and try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <OfflineNotice />
      <section className="auth-card" aria-labelledby="login-title">
        <div className="auth-brand">
          <span className="brand-mark">
            <GraduationCap aria-hidden="true" size={21} />
          </span>
          <span className="brand-name">Learning<span>Track</span></span>
          <span className="auth-brand__install"><InstallPwaButton /></span>
        </div>
        <span className="auth-card__icon">
          <ShieldCheck aria-hidden="true" size={22} />
        </span>
        <h1 id="login-title">Welcome back</h1>
        <p className="auth-card__intro">Sign in to your personal learning workspace.</p>
        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="form-field">
            <span className="form-field__label">Username</span>
            <input
              autoComplete="username"
              autoCapitalize="none"
              className="form-field__control"
              maxLength={64}
              minLength={3}
              name="username"
              onChange={(event) => setUsername(event.target.value)}
              required
              spellCheck="false"
              value={username}
            />
          </label>
          <label className="form-field">
            <span className="form-field__label">Password</span>
            <input
              autoComplete="current-password"
              className="form-field__control"
              maxLength={1024}
              name="password"
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />
          </label>
          {error && <p className="auth-form__error" role="alert">{error}</p>}
          <Button className="auth-form__submit" disabled={submitting} type="submit">
            {submitting ? <LoadingIndicator label="Signing in" /> : 'Sign in'}
          </Button>
        </form>
        <p className="auth-card__privacy">
          <ShieldCheck aria-hidden="true" size={14} />
          Your learning workspace is private.
        </p>
      </section>
    </main>
  )
}

export function AuthLoadingPage() {
  return (
    <main className="auth-page">
      <section className="auth-card auth-card--loading" aria-live="polite">
        <LoadingIndicator label="Checking your session" />
      </section>
    </main>
  )
}

export { AuthenticationUnavailable }
