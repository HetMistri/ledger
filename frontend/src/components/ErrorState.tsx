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

  const resolvedTitle =
    title ??
    (isAuthError
      ? error.status === 401
        ? 'Sign-in required'
        : 'Access denied'
      : 'Unable to load data')

  const message =
    error instanceof Error
      ? error.message
      : 'An unexpected error occurred while communicating with the backend API.'

  return (
    <div className={`banner ${isAuthError ? 'banner-warning' : 'banner-danger'}`} role="alert">
      <div className="stack-sm">
        <strong>{resolvedTitle}</strong>
        <span>{message}</span>
        {isAuthError && (
          <span style={{ fontSize: '0.75rem' }}>
            Backend authorization is authoritative. The frontend does not bypass or hide access
            controls.
          </span>
        )}
      </div>
      {onRetry && !isAuthError && (
        <Button size="sm" variant="secondary" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  )
}
