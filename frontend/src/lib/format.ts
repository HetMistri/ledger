/**
 * Presentation-boundary formatting helpers for TreatyLedger.
 *
 * BINDING INVARIANT (ADR-004):
 * - All monetary values are integer paise (INR).
 * - NO floating-point arithmetic is used anywhere in parsing, comparison,
 *   or formatting. All arithmetic uses integer / BigInt operations.
 * - Rates are integer basis points (100 bps = 1.00%).
 */

import type { BasisPoints, CurrencyCode, DifferenceKind, Paise } from '../types/api.ts'

/**
 * Formats an integer digit string using Indian numbering (e.g. 10000000 -> 1,00,00,000).
 */
function formatIndianGrouping(digits: string): string {
  const clean = digits.replace(/^0+(?=\d)/, '')
  if (clean.length <= 3) return clean
  const lastThree = clean.slice(-3)
  const rest = clean.slice(0, -3)
  const groupedRest = rest.replace(/\B(?=(\d{2})+(?!\d))/g, ',')
  return `${groupedRest},${lastThree}`
}

/**
 * Converts integer paise to a formatted display string strictly at the
 * presentation boundary using BigInt integer division and modulo.
 *
 * Example: 25_000_000 paise -> "₹2,50,000.00"
 * (with showCurrencyCode: "INR 2,50,000.00")
 */
export function formatPaise(
  amountPaise: Paise | bigint,
  options: {
    currency?: CurrencyCode
    showCurrencyCode?: boolean
    showSign?: boolean
  } = {},
): string {
  const { currency = 'INR', showCurrencyCode = false, showSign = false } = options

  let minorUnits: bigint
  if (typeof amountPaise === 'bigint') {
    minorUnits = amountPaise
  } else if (Number.isInteger(amountPaise)) {
    minorUnits = BigInt(amountPaise)
  } else {
    throw new RangeError(`Expected integer paise value, received ${String(amountPaise)}`)
  }

  const isNegative = minorUnits < 0n
  const absMinor = isNegative ? -minorUnits : minorUnits
  const rupees = absMinor / 100n
  const paise = absMinor % 100n

  const rupeeStr = formatIndianGrouping(rupees.toString())
  const paiseStr = paise.toString().padStart(2, '0')
  const sign = isNegative ? '-' : showSign && minorUnits > 0n ? '+' : ''
  const prefix = showCurrencyCode ? `${currency} ` : currency === 'INR' ? '₹' : `${currency} `

  return `${sign}${prefix}${rupeeStr}.${paiseStr}`
}

/**
 * Formats integer paise with exact raw minor unit annotation for audit views.
 */
export function formatPaiseExact(amountPaise: Paise): string {
  if (!Number.isInteger(amountPaise)) {
    return 'Invalid minor units'
  }
  return `${formatIndianGrouping(String(Math.abs(amountPaise)))} paise`
}

// No commas, western grouping (1,000,000) or Indian grouping (10,00,000).
const RUPEE_PATTERN = /^-?(\d+|\d{1,3}(,\d{3})+|\d{1,2}(,\d{2})*,\d{3})(\.\d{1,2})?$/

/**
 * Parses a decimal rupee string (e.g. "10000000", "250000.50", "1,00,000.25")
 * into exact integer paise WITHOUT floating-point arithmetic.
 * Returns null if invalid or has more than 2 decimal places.
 */
export function parseRupeesToPaise(input: string): Paise | null {
  const raw = input.trim()
  if (!RUPEE_PATTERN.test(raw)) return null
  const trimmed = raw.replaceAll(',', '')

  const isNegative = trimmed.startsWith('-')
  const unsigned = isNegative ? trimmed.slice(1) : trimmed
  const [wholePart, fracPart = ''] = unsigned.split('.')
  const paisePart = fracPart.padEnd(2, '0')

  const totalBig = BigInt(wholePart) * 100n + BigInt(paisePart)
  const signedBig = isNegative ? -totalBig : totalBig

  if (signedBig > BigInt(Number.MAX_SAFE_INTEGER) || signedBig < BigInt(Number.MIN_SAFE_INTEGER)) {
    return null
  }
  return Number(signedBig)
}

/**
 * Parses a percentage string (e.g. "32.5", "30", "2.50") into integer basis points
 * (1% = 100 bps) WITHOUT floating-point arithmetic.
 * Supports up to 2 decimal places.
 */
export function parsePercentToBps(input: string): BasisPoints | null {
  const trimmed = input.trim().replace(/%$/, '').trim()
  if (!trimmed) return null
  if (!/^-?\d+(\.\d{1,2})?$/.test(trimmed)) return null

  const isNegative = trimmed.startsWith('-')
  const unsigned = isNegative ? trimmed.slice(1) : trimmed
  const [wholePart, fracPart = ''] = unsigned.split('.')
  const bpsPart = fracPart.padEnd(2, '0')

  const totalBig = BigInt(wholePart) * 100n + BigInt(bpsPart)
  const signedBig = isNegative ? -totalBig : totalBig

  if (signedBig > BigInt(Number.MAX_SAFE_INTEGER) || signedBig < BigInt(Number.MIN_SAFE_INTEGER)) {
    return null
  }
  return Number(signedBig)
}

/**
 * Formats integer basis points (bps) into a percentage string strictly via integer math.
 * Example: 3250 bps -> "32.50%", 250 bps -> "+2.50%" (with showSign: true).
 */
export function formatBps(
  bps: BasisPoints,
  options: { showSign?: boolean } = {},
): string {
  const { showSign = false } = options
  if (!Number.isInteger(bps)) {
    return '—'
  }
  const big = BigInt(bps)
  const isNegative = big < 0n
  const abs = isNegative ? -big : big
  const whole = abs / 100n
  const frac = (abs % 100n).toString().padStart(2, '0')
  const sign = isNegative ? '-' : showSign && big > 0n ? '+' : ''
  return `${sign}${whole.toString()}.${frac}%`
}

/**
 * Classifies a difference in integer paise (stated - computed):
 * - positive (> 0): overcharge
 * - negative (< 0): under_accrual
 * - zero (=== 0): match
 */
export function classifyDifference(differencePaise: Paise): DifferenceKind {
  if (differencePaise > 0) return 'overcharge'
  if (differencePaise < 0) return 'under_accrual'
  return 'match'
}

export function formatDifferenceLabel(kind: DifferenceKind): string {
  switch (kind) {
    case 'overcharge':
      return 'Overcharge'
    case 'under_accrual':
      return 'Under-accrual'
    case 'match':
      return 'Match'
  }
}

export function formatDate(isoDate?: string | null): string {
  if (!isoDate) return 'Open-ended'
  const dateOnly = isoDate.slice(0, 10)
  if (/^\d{4}-\d{2}-\d{2}$/.test(dateOnly)) {
    return dateOnly
  }
  const parsed = new Date(isoDate)
  if (Number.isNaN(parsed.getTime())) return isoDate
  return parsed.toISOString().slice(0, 10)
}
