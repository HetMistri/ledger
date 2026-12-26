from __future__ import annotations

from typing import cast

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions.errors import (
    ExceptionConflictError,
    ExceptionNotFoundError,
    InvalidDiscrepancyError,
    ReconciliationNotFoundError,
    StatementNotFoundError,
)
from app.exceptions.models import ExceptionRecord, QueryDraft
from app.exceptions.schemas import (
    Citation,
    ExceptionCreateRequest,
    ExceptionRead,
    ExceptionType,
    QueryDraftCreateRequest,
    QueryDraftRead,
    format_paise_inr,
)
from app.ingestion.service import IngestionService
from app.reconciliation.models import ReconciliationRecord


class ExceptionService:
    def __init__(self, session: Session, ingestion: IngestionService) -> None:
        self.session = session
        self.ingestion = ingestion

    @staticmethod
    def _citation_text(citation: Citation) -> str:
        parts = [citation.clause_code]
        if citation.addendum_ref is not None:
            parts.append(citation.addendum_ref)
        if citation.source_document_id is not None:
            parts.append(citation.source_document_id)
        return ", ".join(parts)

    def _build_wording(
        self,
        *,
        statement_ref: str,
        contract_code: str,
        period_start: str,
        period_end: str,
        stated_amount_paise: int,
        computed_amount_paise: int,
        difference_paise: int,
        citation: Citation,
    ) -> str:
        return (
            f"Query regarding {statement_ref} ({contract_code}) "
            f"for {period_start} to {period_end}: "
            f"stated {format_paise_inr(stated_amount_paise)}, "
            f"computed {format_paise_inr(computed_amount_paise)} "
            f"under {self._citation_text(citation)}. "
            f"Difference: {format_paise_inr(difference_paise)}. "
            "Please confirm and provide supporting documentation."
        )

    def _draft_from_record(
        self,
        record: ExceptionRecord,
        statement_ref: str,
        contract_code: str,
        period_start: str,
        period_end: str,
        cedant_ref: str,
    ) -> QueryDraft:
        return QueryDraft(
            exception_id=record.id,
            cedant_ref=cedant_ref,
            statement_ref=statement_ref,
            contract_code=contract_code,
            wording=self._build_wording(
                statement_ref=statement_ref,
                contract_code=contract_code,
                period_start=period_start,
                period_end=period_end,
                stated_amount_paise=record.stated_amount_paise,
                computed_amount_paise=record.computed_amount_paise,
                difference_paise=record.difference_paise,
                citation=Citation.model_validate(record.citation_json),
            ),
        )

    @staticmethod
    def _to_draft_read(draft: QueryDraft) -> QueryDraftRead:
        return QueryDraftRead(
            id=draft.id,
            exception_id=draft.exception_id,
            cedant_ref=draft.cedant_ref,
            statement_ref=draft.statement_ref,
            contract_code=draft.contract_code,
            wording=draft.wording,
            status="draft",
            created_at=draft.created_at,
        )

    @staticmethod
    def _to_exception_read(record: ExceptionRecord, draft: QueryDraft) -> ExceptionRead:
        return ExceptionRead(
            id=record.id,
            reconciliation_id=record.reconciliation_id,
            statement_id=record.statement_id,
            exception_type=cast(ExceptionType, record.exception_type),
            stated_amount_paise=record.stated_amount_paise,
            computed_amount_paise=record.computed_amount_paise,
            difference_paise=record.difference_paise,
            citation=Citation.model_validate(record.citation_json),
            status="open" if record.status == "open" else "resolved",
            query_draft=ExceptionService._to_draft_read(draft),
            created_at=record.created_at,
        )

    def _verified_citation(self, request: ExceptionCreateRequest) -> Citation:
        """Check the claim against the stored result and return its full citation."""
        result = self.session.get(ReconciliationRecord, request.reconciliation_id)
        if result is None:
            raise ReconciliationNotFoundError("reconciliation result not found")
        if result.statement_id != request.statement_id:
            raise InvalidDiscrepancyError("reconciliation belongs to a different statement")

        if request.exception_type == "needs_review":
            if result.status == "passed":
                raise InvalidDiscrepancyError("a passed reconciliation has nothing to review")
            # A field the engine could not compute has no stored value to check.
            matches = any(
                request.stated_amount_paise == stated
                and result.computed_amounts.get(field, request.computed_amount_paise)
                == request.computed_amount_paise
                for field, stated in result.stated_amounts.items()
            )
        else:
            matches = any(
                d["exception_type"] == request.exception_type
                and d["stated_amount_paise"] == request.stated_amount_paise
                and d["computed_amount_paise"] == request.computed_amount_paise
                for d in result.discrepancies
            )
        if not matches:
            raise InvalidDiscrepancyError("type or amounts do not match the reconciliation")

        given = request.citation.model_dump(exclude_none=True)
        for stored in result.citations:
            if all(stored.get(key) == value for key, value in given.items()):
                return Citation.model_validate(stored)
        # Without any stored citation, only a bare clause code can be accepted.
        if not result.citations and set(given) == {"clause_code"}:
            return request.citation
        raise InvalidDiscrepancyError("citation does not match the reconciliation")

    def _find_existing(self, request: ExceptionCreateRequest) -> ExceptionRecord | None:
        """Return the exception already raised for this discrepancy, if any."""
        # Serialise raisers of one reconciliation until the commit.
        if self.session.get_bind().dialect.name == "postgresql":
            self.session.execute(
                select(func.pg_advisory_xact_lock(func.hashtext(request.reconciliation_id)))
            )
        return self.session.scalar(
            select(ExceptionRecord)
            .where(
                ExceptionRecord.reconciliation_id == request.reconciliation_id,
                ExceptionRecord.exception_type == request.exception_type,
                ExceptionRecord.stated_amount_paise == request.stated_amount_paise,
                ExceptionRecord.computed_amount_paise == request.computed_amount_paise,
            )
            .order_by(ExceptionRecord.created_at, ExceptionRecord.id)
            .limit(1)
        )

    def _draft_for(self, record: ExceptionRecord) -> QueryDraft:
        draft = self.session.scalar(
            select(QueryDraft).where(QueryDraft.exception_id == record.id)
        )
        # Each exception is committed together with its query draft.
        if draft is None:
            raise ExceptionConflictError("exception has no query draft")
        return draft

    def create_exception(self, request: ExceptionCreateRequest) -> ExceptionRead:
        statement = self.ingestion.get_statement(request.statement_id)
        if statement is None:
            raise StatementNotFoundError("statement not found")
        citation = self._verified_citation(request)
        existing = self._find_existing(request)
        if existing is not None:
            return self._to_exception_read(existing, self._draft_for(existing))
        record = ExceptionRecord(
            reconciliation_id=request.reconciliation_id,
            statement_id=statement.id,
            exception_type=request.exception_type,
            stated_amount_paise=request.stated_amount_paise,
            computed_amount_paise=request.computed_amount_paise,
            difference_paise=request.difference_paise,
            citation_json=citation.model_dump(mode="json"),
            status="open",
        )
        self.session.add(record)
        self.session.flush()
        draft = self._draft_from_record(
            record,
            statement.statement_ref,
            statement.contract_code,
            statement.period_start.isoformat(),
            statement.period_end.isoformat(),
            statement.cedant_ref,
        )
        self.session.add(draft)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise ExceptionConflictError("exception could not be created") from exc
        self.session.refresh(record)
        self.session.refresh(draft)
        return self._to_exception_read(record, draft)

    def create_or_get_query_draft(self, request: QueryDraftCreateRequest) -> QueryDraftRead:
        record = self.session.get(ExceptionRecord, request.exception_id)
        if record is None:
            raise ExceptionNotFoundError("exception not found")
        existing = self.session.scalar(
            select(QueryDraft).where(QueryDraft.exception_id == record.id)
        )
        if existing is not None:
            self.session.refresh(existing)
            return self._to_draft_read(existing)
        statement = self.ingestion.get_statement(record.statement_id)
        if statement is None:
            raise StatementNotFoundError("statement not found")
        draft = self._draft_from_record(
            record,
            statement.statement_ref,
            statement.contract_code,
            statement.period_start.isoformat(),
            statement.period_end.isoformat(),
            statement.cedant_ref,
        )
        self.session.add(draft)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            existing = self.session.scalar(
                select(QueryDraft).where(QueryDraft.exception_id == record.id)
            )
            if existing is None:
                raise
            self.session.refresh(existing)
            return self._to_draft_read(existing)
        self.session.refresh(draft)
        return self._to_draft_read(draft)
