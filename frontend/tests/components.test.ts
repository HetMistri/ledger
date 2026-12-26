// Components are rendered to static markup. Vite compiles the TSX, so no extra
// test dependencies are needed. Click behaviour is not covered here.
import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { createElement, type ComponentType } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer, type ViteDevServer } from 'vite'

let vite: ViteDevServer
let ui: Record<string, ComponentType<any>>
let ApiError: typeof import('../src/api/client.ts').ApiError

before(async () => {
  vite = await createServer({
    root: fileURLToPath(new URL('..', import.meta.url)),
    configFile: false,
    logLevel: 'error',
    appType: 'custom',
    server: { middlewareMode: true, hmr: false, ws: false },
  })
  ui = (await vite.ssrLoadModule('/src/components/index.ts')) as typeof ui
  ApiError = (await vite.ssrLoadModule('/src/api/client.ts')).ApiError
})

after(async () => {
  await vite.close()
})

const render = (name: string, props: object) =>
  renderToStaticMarkup(createElement(ui[name], props))

test('money amounts show rupees and keep the exact paise', () => {
  const html = render('MoneyAmount', { paise: 25_000_000 })
  assert.match(html, /₹2,50,000\.00/)
  assert.match(html, /title="[^"]*paise/)
})

test('a money difference is labelled by its direction', () => {
  assert.match(render('MoneyDifference', { differencePaise: 100 }), /diff-overcharge/)
  assert.match(render('MoneyDifference', { differencePaise: -100 }), /diff-underaccrual/)
  assert.match(render('MoneyDifference', { differencePaise: 0 }), /diff-match/)
})

test('a missing rate is shown as a dash, not zero', () => {
  assert.match(render('PercentText', { bps: null }), />—</)
  assert.match(render('PercentText', { bps: 0 }), />0(\.00)?%</)
})

test('status badges use readable labels, including unknown statuses', () => {
  assert.match(render('StatusBadge', { status: 'failed' }), /Discrepancy Found/)
  assert.match(render('StatusBadge', { status: 'some_new_state' }), /some new state/)
})

test('citations name the addendum, and an empty list says so', () => {
  const html = render('CitationList', {
    citations: [{ clause_code: 'COMM-SLIDING-01', addendum_ref: 'ADD-2026-02' }],
    defaultExpandedFirst: true,
  })
  assert.match(html, /Addendum ADD-2026-02/)
  assert.match(html, /aria-expanded="true"/)
  assert.match(render('CitationList', { citations: [] }), /No citations attached/)
})

test('a loading button is disabled', () => {
  const html = render('Button', { loading: true, children: 'Save' })
  assert.match(html, /disabled=""/)
  assert.match(html, /Working…/)
})

test('an input ties its error message to the field', () => {
  const html = render('Input', { label: 'Amount', id: 'amount', error: 'Required' })
  assert.match(html, /aria-invalid="true"/)
  assert.match(html, /aria-describedby="amount-error"/)
})

test('error states tell a sign-in problem apart from a failed load', () => {
  const failed = render('ErrorState', { error: new Error('boom'), onRetry: () => {} })
  assert.match(failed, /Unable to load data/)
  assert.match(failed, /Retry/)

  const denied = new ApiError('invalid credentials', { status: 401 })
  const html = render('ErrorState', { error: denied, onRetry: () => {} })
  assert.match(html, /Sign-in required/)
  assert.doesNotMatch(html, /Retry/)
})
