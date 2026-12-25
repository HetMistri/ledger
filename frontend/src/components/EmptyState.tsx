import type { ReactNode } from 'react'

export interface EmptyStateProps {
  title: string
  description: string
  action?: ReactNode
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="state-box">
      <h3 className="state-title">{title}</h3>
      <p className="state-description">{description}</p>
      {action && <div style={{ marginTop: 8 }}>{action}</div>}
    </div>
  )
}
