import { useState } from 'react'
import type { Citation } from '../types/api.ts'
import { Badge } from './Badge.tsx'
import { EmptyState } from './EmptyState.tsx'

export interface CitationListProps {
  citations: Citation[]
  defaultExpandedFirst?: boolean
}

export function CitationList({ citations, defaultExpandedFirst = false }: CitationListProps) {
  const [expandedKeys, setExpandedKeys] = useState<Set<string>>(() => {
    const initial = new Set<string>()
    if (defaultExpandedFirst && citations.length > 0) {
      initial.add(`0:${citations[0].clause_code}`)
    }
    return initial
  })

  if (citations.length === 0) {
    return (
      <EmptyState
        title="No citations attached"
        description="The backend did not attach clause or addendum citations to this result."
      />
    )
  }

  const toggle = (key: string) => {
    setExpandedKeys((prev) => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  return (
    <div className="citation-list">
      {citations.map((citation, index) => {
        const key = `${index}:${citation.clause_code}`
        const expanded = expandedKeys.has(key)
        const panelId = `citation-panel-${index}`
        const hasAddendum = Boolean(citation.addendum_ref)

        return (
          <div key={key} className="citation-item">
            <button
              type="button"
              className="citation-trigger"
              aria-expanded={expanded}
              aria-controls={panelId}
              onClick={() => toggle(key)}
            >
              <span className="row" style={{ gap: 8 }}>
                <Badge tone={hasAddendum ? 'info' : 'neutral'}>
                  {hasAddendum ? `Addendum ${citation.addendum_ref}` : 'Base Clause'}
                </Badge>
                <strong className="mono">{citation.clause_code}</strong>
              </span>
              <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                {expanded ? 'Hide details ▲' : 'Show details ▼'}
              </span>
            </button>

            {expanded && (
              <div id={panelId} className="citation-body">
                <div className="stack-sm" style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)' }}>
                  <span>
                    Clause Code: <strong className="mono">{citation.clause_code}</strong>
                  </span>
                  <span>
                    Addendum Reference:{' '}
                    <strong className="mono">{citation.addendum_ref ?? 'None (base clause)'}</strong>
                  </span>
                  <span>
                    Source Document ID:{' '}
                    <strong className="mono">{citation.source_document_id ?? 'Not attached'}</strong>
                  </span>
                </div>
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
