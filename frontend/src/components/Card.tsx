import type { ReactNode } from 'react'

export interface CardProps {
  title?: string
  description?: string
  actions?: ReactNode
  footer?: ReactNode
  children: ReactNode
  className?: string
  noPadding?: boolean
}

export function Card({
  title,
  description,
  actions,
  footer,
  children,
  className = '',
  noPadding = false,
}: CardProps) {
  const hasHeader = Boolean(title || description || actions)
  return (
    <section className={`card ${className}`.trim()}>
      {hasHeader && (
        <header className="card-header">
          <div>
            {title && <h2 className="card-title">{title}</h2>}
            {description && <p className="card-description">{description}</p>}
          </div>
          {actions && <div className="row">{actions}</div>}
        </header>
      )}
      <div className={noPadding ? undefined : 'card-body'}>{children}</div>
      {footer && <footer className="card-footer">{footer}</footer>}
    </section>
  )
}
