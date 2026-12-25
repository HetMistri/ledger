import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  classifyDifference,
  formatBps,
  formatDate,
  formatPaise,
  parsePercentToBps,
  parseRupeesToPaise,
} from '../src/lib/format.ts'

test('parses plain, western and Indian grouping into integer paise', () => {
  assert.equal(parseRupeesToPaise('250000.5'), 25_000_050)
  assert.equal(parseRupeesToPaise('1,000,000'), 100_000_000)
  assert.equal(parseRupeesToPaise('10,00,000.25'), 100_000_025)
  assert.equal(parseRupeesToPaise('-1,000'), -100_000)
})

test('rejects malformed amounts', () => {
  for (const bad of ['', '1,0', '10,0000', '1,00,0', ',100', '100,', '1,,000', '1.234', '1e3', 'abc']) {
    assert.equal(parseRupeesToPaise(bad), null, bad)
  }
})

test('formats paise, rates, dates and differences', () => {
  assert.equal(formatPaise(25_000_000), '₹2,50,000.00')
  assert.equal(formatPaise(25_000_000, { showCurrencyCode: true }), 'INR 2,50,000.00')
  assert.throws(() => formatPaise(1.5), RangeError)
  assert.equal(parsePercentToBps('32.5%'), 3250)
  assert.equal(formatBps(250, { showSign: true }), '+2.50%')
  assert.equal(formatDate(null), 'Open-ended')
  assert.equal(classifyDifference(-1), 'under_accrual')
})
