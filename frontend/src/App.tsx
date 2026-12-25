import { useState } from 'react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router'
import { Badge, Button } from './components/index.ts'
import { useTheme } from './hooks/index.ts'
import { getApiBaseUrl } from './api/client.ts'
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
  const { extractions, reconciliations, exceptions, demoLoaded } = useWorkspace()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const pendingDrafts = extractions.filter((d) => d.status === 'pending').length
  const discrepancies = reconciliations.filter((r) => r.has_discrepancy).length
  const openExceptions = exceptions.filter((e) => e.status === 'open').length

  const apiBase = getApiBaseUrl() || 'same-origin (/v1 proxy)'
  const currentTitle = PAGE_TITLES[location.pathname] ?? 'TreatyLedger'

  const closeSidebar = () => setSidebarOpen(false)

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <div className="app-shell">
        {sidebarOpen && (
          <div
            className="sidebar-backdrop"
            aria-hidden="true"
            onClick={closeSidebar}
          />
        )}

        <aside
          className={`sidebar ${sidebarOpen ? 'open' : ''}`}
          aria-label="Primary navigation"
        >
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
    </>
  )
}

export default App
