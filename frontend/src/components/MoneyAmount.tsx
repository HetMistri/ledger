import {
  classifyDifference,
  formatBps,
  formatDifferenceLabel,
  formatPaise,
  formatPaiseExact,
} from '../lib/format.ts'
import type { BasisPoints, CurrencyCode, Paise } from '../types/api.ts'

export interface MoneyAmountProps {
  paise: Paise
  currency?: CurrencyCode
  showCurrencyCode?: boolean
  showSign?: boolean
  showExactPaise?: boolean
  className?: string
}

export function MoneyAmount({
  paise,
  currency = 'INR',
  showCurrencyCode = false,
  showSign = false,
  showExactPaise = false,
  className = '',
}: MoneyAmountProps) {
  const formatted = formatPaise(paise, { currency, showCurrencyCode, showSign })
  return (
    <span className={`tabular ${className}`.trim()} title={formatPaiseExact(paise)}>
      {formatted}
      {showExactPaise && (
        <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginLeft: 6 }}>
          ({formatPaiseExact(paise)})
        </span>
      )}
    </span>
  )
}

export function MoneyDifference({
  differencePaise,
  currency = 'INR',
}: {
  differencePaise: Paise
  currency?: CurrencyCode
}) {
  const kind = classifyDifference(differencePaise)
  const label = formatDifferenceLabel(kind)
  const className =
    kind === 'overcharge'
      ? 'diff-overcharge'
      : kind === 'under_accrual'
        ? 'diff-underaccrual'
        : 'diff-match'

  return (
    <span className={`tabular ${className}`}>
      {formatPaise(differencePaise, { currency, showSign: true })} <span>({label})</span>
    </span>
  )
}

export interface PercentTextProps {
  bps: BasisPoints | null | undefined
  showSign?: boolean
  className?: string
}

export function PercentText({ bps, showSign = false, className = '' }: PercentTextProps) {
  if (bps === null || bps === undefined) {
    return <span className={`tabular ${className}`.trim()}>—</span>
  }
  return <span className={`tabular ${className}`.trim()}>{formatBps(bps, { showSign })}</span>
}
