import { LoaderCircle } from 'lucide-react'

export function Button({
  as: Element = 'button',
  variant = 'primary',
  size = 'medium',
  icon: Icon,
  className = '',
  children,
  ...props
}) {
  return (
    <Element
      className={`button button--${variant} button--${size} ${className}`.trim()}
      {...props}
    >
      {Icon && <Icon aria-hidden="true" size={17} strokeWidth={1.8} />}
      {children}
    </Element>
  )
}

export function Card({ className = '', children, ...props }) {
  return (
    <section className={`card ${className}`.trim()} {...props}>
      {children}
    </section>
  )
}

export function Badge({ variant = 'neutral', children, ...props }) {
  return (
    <span className={`badge badge--${variant}`} {...props}>
      {children}
    </span>
  )
}

export function PageContainer({ className = '', children }) {
  return <div className={`page-container ${className}`.trim()}>{children}</div>
}

export function LoadingIndicator({ label = 'Loading' }) {
  return (
    <span className="loading-indicator" role="status">
      <LoaderCircle aria-hidden="true" className="spinner" size={16} />
      <span>{label}</span>
    </span>
  )
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className = '',
}) {
  return (
    <div className={`empty-state ${className}`.trim()}>
      {Icon && (
        <span className="empty-state__icon">
          <Icon aria-hidden="true" size={21} strokeWidth={1.7} />
        </span>
      )}
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  )
}
