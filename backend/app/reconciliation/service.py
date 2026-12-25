"""Runs the deterministic engine against stored statements and active rules."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import Statement
from app.engine.models import (
    AddendumRecord,
    ClauseRecord,
    ReconciliationResult,
    StatementInput,
)
from app.engine.reconcile import DEFAULT_COMMISSION_CLAUSE_CODE, reconcile_statement
from app.reconciliation.models import ReconciliationRecord
from app.rules.models import AddendumNode, ClauseNode, ExtractionDraft, RuleVersion

_EXCEPTION_TYPES = {
    ("commission", "overcharge"): "commission_overcharge",
    ("commission", "under_accrual"): "commission_underaccrual",
    ("premium", "overcharge"): "premium_mismatch",
    ("premium", "under_accrual"): "premium_mismatch",
    ("loss", "overcharge"): "loss_mismatch",
    ("loss", "under_accrual"): "loss_mismatch",
}


class ReconciliationService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def reconcile(self, *, statement_id: str, resolution_date: str) -> dict[str, Any]:
        statement = self.session.get(Statement, statement_id)
        if statement is None:
            raise ApiError("statement not found", status_code=404, code="not_found")
        as_of = date.fromisoformat(resolution_date)

        lines: dict[str, list[dict]] = {"premium": [], "loss": [], "commission": []}
        for line in statement.lines_json:
            lines[line["line_type"]].append(line)
        stated = {
            kind: sum(line["amount_paise"] for line in items)
            for kind, items in lines.items()
            if items
        }

        missing = [kind for kind in lines if kind not in stated]
        if missing:
            # A missing figure is not zero, so nothing is computed.
            return self._store(
                statement,
                as_of,
                status="incomplete",
                computed={},
                stated=stated,
                discrepancies=[],
                citations=[],
                warnings=[f"Statement has no {kind} line." for kind in missing],
            )

        clauses, addenda, documents = self._active_rules(statement.contract_code)
        commission_rates = [line["rate_bps"] for line in lines["commission"]]
        engine_input = StatementInput(
            statement_reference=statement.statement_ref,
            contract_code=statement.contract_code,
            resolution_date=as_of,
            premium_paise=stated["premium"],
            loss_paise=stated["loss"],
            stated_commission_paise=stated["commission"],
            currency=statement.currency,
            stated_commission_bps=commission_rates[0] if len(commission_rates) == 1 else None,
        )
        result = reconcile_statement(
            statement=engine_input,
            clauses=clauses,
            addenda=addenda,
            target_clause_code=DEFAULT_COMMISSION_CLAUSE_CODE,
        )
        return self._store_result(statement, as_of, result, stated, documents)

    def get_result(self, *, reconciliation_id: str) -> dict[str, Any]:
        record = self.session.get(ReconciliationRecord, reconciliation_id)
        if record is None:
            raise ApiError("reconciliation result not found", status_code=404, code="not_found")
        return self._to_dict(record)

    def _active_rules(
        self, contract_code: str
    ) -> tuple[list[ClauseRecord], list[AddendumRecord], dict[str, str]]:
        rows = self.session.execute(
            select(RuleVersion, ExtractionDraft.source_document_id)
            .join(ExtractionDraft, ExtractionDraft.id == RuleVersion.source_extraction_draft_id)
            .where(RuleVersion.contract_code == contract_code, RuleVersion.is_active.is_(True))
        ).all()
        documents = {str(version.id): document_id for version, document_id in rows}
        version_ids = [version.id for version, _ in rows]

        clauses = [
            ClauseRecord(
                id=str(node.id),
                contract_code=contract_code,
                clause_code=node.clause_code,
                version_number=node.version,
                effective_from=node.effective_from,
                effective_to=node.effective_to,
                fields={k: v for k, v in node.content.items() if k != "additive_fields"},
                additive_fields=node.content.get("additive_fields", {}),
                rule_version_id=str(node.rule_version_id),
            )
            for node in self.session.scalars(
                select(ClauseNode).where(ClauseNode.rule_version_id.in_(version_ids))
            )
        ]
        addenda = [
            AddendumRecord(
                id=str(node.id),
                contract_code=contract_code,
                addendum_code=node.addendum_code,
                target_clause_code=node.target_clause_code,
                version_number=node.version,
                effective_from=node.effective_from,
                effective_to=node.effective_to,
                source_order=node.source_order,
                override_fields={
                    k: v for k, v in node.content.items() if k != "additive_fields"
                },
                additive_fields=node.content.get("additive_fields", {}),
                rule_version_id=str(node.rule_version_id),
            )
            for node in self.session.scalars(
                select(AddendumNode).where(AddendumNode.rule_version_id.in_(version_ids))
            )
        ]
        return clauses, addenda, documents

    def _store_result(
        self,
        statement: Statement,
        as_of: date,
        result: ReconciliationResult,
        stated: dict[str, int],
        documents: dict[str, str],
    ) -> dict[str, Any]:
        citations = [
            {
                "clause_code": c.clause_code,
                "addendum_ref": c.addendum_code,
                "source_document_id": documents.get(c.rule_version_id or ""),
            }
            for c in result.citations
        ]
        discrepancies = [
            {
                "field": cmp.field,
                "exception_type": _EXCEPTION_TYPES[(cmp.field, str(cmp.difference_kind))],
                "stated_amount_paise": cmp.stated_paise,
                "computed_amount_paise": cmp.computed_paise,
                "difference_paise": cmp.difference_paise,
                "stated_bps": cmp.stated_bps,
                "computed_bps": cmp.computed_bps,
                "difference_bps": cmp.difference_bps,
                "summary": next(d.summary for d in result.discrepancies if d.field == cmp.field),
            }
            for cmp in result.comparisons
            if str(cmp.difference_kind) != "match"
        ]
        return self._store(
            statement,
            as_of,
            status=str(result.status),
            computed={c.field: c.computed_paise for c in result.comparisons},
            stated=stated,
            discrepancies=discrepancies,
            citations=citations,
            warnings=list(result.warnings),
        )

    def _store(
        self,
        statement: Statement,
        as_of: date,
        *,
        status: str,
        computed: dict[str, int],
        stated: dict[str, int],
        discrepancies: list[dict],
        citations: list[dict],
        warnings: list[str],
    ) -> dict[str, Any]:
        outcome = {
            "statement_id": statement.id,
            "resolution_date": as_of.isoformat(),
            "status": status,
            "computed_amounts": computed,
            "stated_amounts": stated,
            "discrepancies": discrepancies,
            "citations": citations,
            "warnings": warnings,
        }
        # The id covers the whole outcome: a rerun after a rule change creates a
        # new record and never rewrites an earlier one.
        digest = hashlib.sha256(json.dumps(outcome, sort_keys=True).encode("utf-8")).hexdigest()
        record_id = f"recon-{digest[:24]}"
        record = self.session.get(ReconciliationRecord, record_id)
        if record is None:
            record = ReconciliationRecord(id=record_id, **{**outcome, "resolution_date": as_of})
            self.session.add(record)
            try:
                self.session.commit()
            except IntegrityError:
                self.session.rollback()
                record = self.session.get(ReconciliationRecord, record_id)
                if record is None:
                    raise
        return self._to_dict(record)

    @staticmethod
    def _to_dict(record: ReconciliationRecord) -> dict[str, Any]:
        return {
            "id": record.id,
            "statement_id": record.statement_id,
            "status": record.status,
            "computed_amounts": record.computed_amounts,
            "stated_amounts": record.stated_amounts,
            "discrepancies": record.discrepancies,
            "citations": record.citations,
            "warnings": record.warnings,
            "created_at": record.created_at.isoformat() if record.created_at else None,
        }
