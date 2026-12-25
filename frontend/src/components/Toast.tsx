import { useCallback, useMemo, useRef, useState, type ReactNode } from 'react'
import { Button } from './Button.tsx'
import { ToastContext, type ToastItem } from './toastContext.ts'

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const counterRef = useRef(0)

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((item) => item.id !== id))
  }, [])

  const pushToast = useCallback(
    (toast: Omit<ToastItem, 'id'>) => {
      counterRef.current += 1
      const id = `toast-${counterRef.current}`
      setToasts((prev) => [...prev, { ...toast, id }])
      window.setTimeout(() => {
        dismissToast(id)
      }, 5000)
    },
    [dismissToast],
  )

  const value = useMemo(() => ({ pushToast, dismissToast }), [pushToast, dismissToast])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-viewport" role="region" aria-label="Notifications" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.tone}`} role="status">
            <div className="stack-sm" style={{ gap: 2 }}>
              <strong>{toast.title}</strong>
              {toast.message && (
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.8125rem' }}>
                  {toast.message}
                </span>
              )}
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => dismissToast(toast.id)}
              aria-label={`Dismiss notification: ${toast.title}`}
            >
              ×
            </Button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
