import { Skeleton } from './Skeleton.tsx'

export interface LoadingStateProps {
  label?: string
  rows?: number
}

export function LoadingState({ label = 'Loading data…', rows = 3 }: LoadingStateProps) {
  return (
    <div className="stack" role="status" aria-live="polite" aria-label={label}>
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }).map((_, idx) => (
        <Skeleton key={idx} height={idx === 0 ? 22 : 18} width={idx === rows - 1 ? '72%' : '100%'} />
      ))}
    </div>
  )
}
