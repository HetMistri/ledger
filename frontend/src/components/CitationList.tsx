import { useState } from 'react'
import { formatDate } from '../lib/format.ts'
import type { Citation } from '../types/api.ts'
import { Badge } from './Badge.tsx'
import { EmptyState } from './EmptyState.tsx'

export interface CitationListProps {
  citations: Citation[]
  defaultExpandedFirst?: boolean
}

export function CitationList({ citations, defaultExpandedFirst = false }: CitationListProps) {
  const [expandedIds, setExpandedIds] = useState<Set<string>>(() => {
    const initial = new Set<string>()
    if (defaultExpandedFirst && citations.length > 0) {
      initial.add(citations[0].id)
    }
    return initial
  })

  if (citations.length === 0) {
    return (
      <EmptyState
        title="No citations attached"
        description="The backend did not attach clause or addendum citations to this reconciliation result."
      />
    )
  }

  const toggle = (id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  return (
    <div className="citation-list">
      {citations.map((citation, index) => {
        const expanded = expandedIds.has(citation.id)
        const panelId = `citation-panel-${citation.id}`
        const isAddendum = Boolean(citation.addendum_code)

        return (
          <div key={citation.id} className="citation-item">
            <button
              type="button"
              className="citation-trigger"
              aria-expanded={expanded}
              aria-controls={panelId}
              onClick={() => toggle(citation.id)}
            >
              <span className="row" style={{ gap: 8 }}>
                <Badge tone={index === 0 ? 'info' : 'neutral'}>
                  {isAddendum ? `Addendum ${citation.addendum_code}` : 'Base Clause'}
                </Badge>
                <strong className="mono">{citation.clause_code}</strong>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                  v{citation.version_number}
                  {citation.section_ref ? ` · ${citation.section_ref}` : ''}
                </span>
              </span>
              <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                {expanded ? 'Hide details ▲' : 'Show details ▼'}
              </span>
            </button>

            {expanded && (
              <div id={panelId} className="citation-body">
                <div className="row" style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  <span>
                    Effective: <strong>{formatDate(citation.effective_from)}</strong> to{' '}
                    <strong>{formatDate(citation.effective_to)}</strong>
                  </span>
                  {citation.source_order !== null && citation.source_order !== undefined && (
                    <span>
                      Source order: <strong className="mono">{citation.source_order}</strong>
                    </span>
                  )}
                  {citation.document_id && (
                    <span>
                      Document: <strong className="mono">{citation.document_id}</strong>
                    </span>
                  )}
                </div>
                {citation.precedence_reason && (
                  <p style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)' }}>
                    <strong>Resolution note:</strong> {citation.precedence_reason}
                  </p>
                )}
                <div className="citation-excerpt">{citation.excerpt}</div>
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
