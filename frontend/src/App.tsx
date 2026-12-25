import { useState } from 'react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router'
import { getApiBaseUrl, getApiBearerToken, setApiBearerToken } from './api/client.ts'
import { Badge, Button, Input, Modal, useToast } from './components/index.ts'
import { useTheme } from './hooks/index.ts'
import { useWorkspace } from './lib/workspaceContext.ts'
import {
  Dashboard,
  DemoPanel,
  ExceptionsQueryDrafts,
  ReconciliationResults,
  RuleManagement,
} from './pages/index.ts'

const PAGE_TITLES: Record<string, string> = {
  '/': 'Dashboard & Ingestion',
  '/rules': 'Rule Management',
  '/reconciliation': 'Reconciliation Results',
  '/exceptions': 'Exceptions & Query Drafts',
  '/demo': 'Demo Mode',
}

function App() {
  const location = useLocation()
  const { theme, toggleTheme } = useTheme()
  const { pushToast } = useToast()
  const { extractions, reconciliations, exceptions, demoLoaded } = useWorkspace()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  // In-memory Bearer token modal for TL_AUTH_MODE=bearer (never saved to localStorage)
  const [authModalOpen, setAuthModalOpen] = useState(false)
  const [tokenDraft, setTokenDraft] = useState('')
  const [hasToken, setHasToken] = useState(() => Boolean(getApiBearerToken()))

  const pendingDrafts = extractions.filter((d) => d.status === 'pending').length
  const discrepancies = reconciliations.filter((r) => r.discrepancies.length > 0).length
  const openExceptions = exceptions.filter((e) => e.status === 'open').length

  const apiBase = getApiBaseUrl() || 'same-origin (/v1 proxy)'
  const currentTitle = PAGE_TITLES[location.pathname] ?? 'TreatyLedger'

  const closeSidebar = () => setSidebarOpen(false)

  const handleSaveToken = () => {
    setApiBearerToken(tokenDraft)
    const active = Boolean(getApiBearerToken())
    setHasToken(active)
    setAuthModalOpen(false)
    pushToast({
      tone: 'info',
      title: active ? 'Bearer token set in memory' : 'Bearer token cleared',
      message: active
        ? 'Attached as Authorization header for API requests in this tab.'
        : 'Requests will run without an Authorization header (local mode).',
    })
  }

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <div className="app-shell">
        {sidebarOpen && (
          <div className="sidebar-backdrop" aria-hidden="true" onClick={closeSidebar} />
        )}

        <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} aria-label="Primary navigation">
          <div className="brand">
            <div className="brand-mark" aria-hidden="true">
              TL
            </div>
            <div>
              <div className="brand-name">TreatyLedger</div>
              <div className="brand-sub">Reinsurance Verification</div>
            </div>
          </div>

          <nav className="nav-group" aria-label="Workspace">
            <span className="nav-label">Workspace</span>
            <NavLink to="/" end className="nav-link" onClick={closeSidebar}>
              <span>Dashboard</span>
            </NavLink>
            <NavLink to="/rules" className="nav-link" onClick={closeSidebar}>
              <span>Rule Management</span>
              {pendingDrafts > 0 && <span className="nav-count">{pendingDrafts}</span>}
            </NavLink>
            <NavLink to="/reconciliation" className="nav-link" onClick={closeSidebar}>
              <span>Reconciliation</span>
              {discrepancies > 0 && <span className="nav-count">{discrepancies}</span>}
            </NavLink>
            <NavLink to="/exceptions" className="nav-link" onClick={closeSidebar}>
              <span>Exceptions &amp; Queries</span>
              {openExceptions > 0 && <span className="nav-count">{openExceptions}</span>}
            </NavLink>
          </nav>

          <nav className="nav-group" aria-label="Verification Sandbox">
            <span className="nav-label">Sandbox</span>
            <NavLink to="/demo" className="nav-link" onClick={closeSidebar}>
              <span>Demo Mode</span>
              {demoLoaded && <Badge tone="info">Loaded</Badge>}
            </NavLink>
          </nav>

          <div className="sidebar-footer">
            <div className="invariant-pill">INR · Integer Paise Only</div>
            <div className="invariant-pill">No PII Collected</div>
            <div className="invariant-pill">ADR-006 Aligned</div>
            <span className="mono" style={{ fontSize: '0.6875rem', wordBreak: 'break-all' }}>
              API: {apiBase}
            </span>
          </div>
        </aside>

        <div className="main-column">
          <header className="topbar">
            <div className="topbar-left">
              <Button
                variant="ghost"
                size="sm"
                className="mobile-menu-btn"
                aria-label="Toggle navigation menu"
                aria-expanded={sidebarOpen}
                onClick={() => setSidebarOpen((prev) => !prev)}
              >
                Menu
              </Button>
              <span className="topbar-title">{currentTitle}</span>
            </div>

            <div className="topbar-actions">
              {demoLoaded && <Badge tone="info">Synthetic Demo Active</Badge>}
              <Button
                variant={hasToken ? 'primary' : 'secondary'}
                size="sm"
                onClick={() => {
                  setTokenDraft(getApiBearerToken() ?? '')
                  setAuthModalOpen(true)
                }}
              >
                {hasToken ? 'Bearer Token Set' : 'API Auth Token'}
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={toggleTheme}
                aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
              >
                {theme === 'light' ? 'Dark Mode' : 'Light Mode'}
              </Button>
            </div>
          </header>

          <main id="main-content" className="page-content" tabIndex={-1}>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/rules" element={<RuleManagement />} />
              <Route path="/reconciliation" element={<ReconciliationResults />} />
              <Route path="/exceptions" element={<ExceptionsQueryDrafts />} />
              <Route path="/demo" element={<DemoPanel />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      </div>

      <Modal
        open={authModalOpen}
        title="API Bearer Token (In-Memory Only)"
        description="Optional token for backend TL_AUTH_MODE=bearer (never saved to localStorage)."
        onClose={() => setAuthModalOpen(false)}
        footer={
          <>
            <Button
              variant="ghost"
              onClick={() => {
                setTokenDraft('')
                setApiBearerToken(null)
                setHasToken(false)
                setAuthModalOpen(false)
              }}
            >
              Clear Token
            </Button>
            <Button variant="secondary" onClick={() => setAuthModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" onClick={handleSaveToken}>
              Save Token
            </Button>
          </>
        }
      >
        <div className="stack">
          <Input
            label="Bearer Token"
            type="password"
            autoComplete="off"
            placeholder="Paste TL_API_TOKEN_ANALYST or TL_API_TOKEN_ADMIN"
            value={tokenDraft}
            onChange={(e) => setTokenDraft(e.target.value)}
            hint="Leave blank when running against backend TL_AUTH_MODE=local."
          />
        </div>
      </Modal>
    </>
  )
}

export default App
