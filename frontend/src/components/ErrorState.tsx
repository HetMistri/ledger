import { ApiError } from '../api/client.ts'
import { Button } from './Button.tsx'

export interface ErrorStateProps {
  error: unknown
  title?: string
  onRetry?: () => void
}

export function ErrorState({ error, title, onRetry }: ErrorStateProps) {
  const isApiError = error instanceof ApiError
  const isAuthError = isApiError && error.isAuthError
  const isNotImplemented = isApiError && error.isNotImplemented

  const resolvedTitle =
    title ??
    (isAuthError
      ? error.status === 401
        ? 'Sign-in required'
        : 'Access denied'
      : isNotImplemented
        ? 'Backend service not wired yet (501)'
        : 'Unable to load data')

  const message =
    error instanceof Error
      ? error.message
      : 'An unexpected error occurred while communicating with the backend API.'

  const toneClass = isAuthError || isNotImplemented ? 'banner-warning' : 'banner-danger'

  return (
    <div className={`banner ${toneClass}`} role="alert">
      <div className="stack-sm">
        <strong>{resolvedTitle}</strong>
        <span>
          {message}
          {isApiError && error.code ? (
            <span className="mono" style={{ fontSize: '0.75rem', marginLeft: 6 }}>
              [{error.code}]
            </span>
          ) : null}
        </span>
        {isApiError && error.details.length > 0 && (
          <ul style={{ margin: '2px 0 0 18px', padding: 0, fontSize: '0.75rem' }}>
            {error.details.map((detail, idx) => (
              <li key={idx} className="mono">
                {detail}
              </li>
            ))}
          </ul>
        )}
        {isAuthError && (
          <span style={{ fontSize: '0.75rem' }}>
            Backend authorization is authoritative. Use the Bearer Token control in the top bar
            when the backend runs with <code>TL_AUTH_MODE=bearer</code>.
          </span>
        )}
        {isNotImplemented && (
          <span style={{ fontSize: '0.75rem' }}>
            Per ADR-006, Person B/C service ports return HTTP <code>501</code> until wired into
            FastAPI. You can still preview the full flow in Demo Mode.
          </span>
        )}
      </div>
      {onRetry && !isAuthError && !isNotImplemented && (
        <Button size="sm" variant="secondary" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  )
}
