from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import RawDocument, Statement
from app.ingestion.errors import (
    InvalidEdgarReferenceError,
    InvalidStatementError,
    StatementConflictError,
    StorageIntegrityError,
)
from app.ingestion.file_validation import validate_upload
from app.ingestion.schemas import EdgarReference, StatementDocument
from app.ingestion.storage import PrivateBlobStore, sha256_hex


def _sanitized_validation_error(exc: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in error['loc'])}: {error['type']}"
        for error in exc.errors()
    )


class IngestionService:
    def __init__(self, session: Session, store: PrivateBlobStore) -> None:
        self.session = session
        self.store = store

    def _get_or_create_raw(
        self,
        *,
        source_kind: str,
        content: bytes,
        content_type: str,
        metadata: dict[str, Any],
    ) -> tuple[RawDocument, bool]:
        checksum = sha256_hex(content)
        find_existing = select(RawDocument).where(
            RawDocument.source_kind == source_kind,
            RawDocument.sha256 == checksum,
        )
        existing = self.session.scalar(find_existing)
        if existing is not None:
            return existing, False
        blob = self.store.store(content)
        raw = RawDocument(
            sha256=blob.sha256,
            source_kind=source_kind,
            content_type=content_type,
            size_bytes=blob.size_bytes,
            storage_path=blob.storage_path,
            metadata_json=metadata,
        )
        self.session.add(raw)
        try:
            self.session.flush()
        except IntegrityError:
            # An identical submission was committed after the check above.
            # Nothing else is pending yet, so the rollback loses no work.
            self.session.rollback()
            existing = self.session.scalar(find_existing)
            if existing is None:
                raise
            return existing, False
        return raw, True

    def ingest_treaty_file(self, filename: str, content: bytes) -> RawDocument:
        validated = validate_upload(filename, content)
        metadata = {
            "filename": validated.safe_filename,
            "detected_kind": validated.detected_kind,
            "size_bytes": len(content),
        }
        raw, _ = self._get_or_create_raw(
            source_kind="treaty_file",
            content=content,
            content_type=validated.content_type,
            metadata=metadata,
        )
        self.session.commit()
        return raw

    def ingest_edgar_reference(self, reference: dict[str, Any] | EdgarReference) -> RawDocument:
        try:
            model = (
                reference
                if isinstance(reference, EdgarReference)
                else EdgarReference.model_validate(reference)
            )
        except ValidationError as exc:
            raise InvalidEdgarReferenceError(_sanitized_validation_error(exc)) from exc
        payload = model.model_dump(mode="json")
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        metadata = {**payload, "detected_kind": "edgar_reference"}
        raw, _ = self._get_or_create_raw(
            source_kind="edgar_reference",
            content=canonical,
            content_type="application/json",
            metadata=metadata,
        )
        self.session.commit()
        return raw

    def ingest_statement_json(self, payload: bytes) -> tuple[RawDocument, Statement]:
        try:
            document = StatementDocument.model_validate_json(payload)
        except ValidationError as exc:
            raise InvalidStatementError(_sanitized_validation_error(exc)) from exc

        checksum = sha256_hex(payload)
        conflicting = self.session.scalar(
            select(Statement).where(
                Statement.contract_code == document.contract_code,
                Statement.statement_ref == document.statement_ref,
                Statement.period_start == document.period_start,
                Statement.period_end == document.period_end,
            )
        )
        if conflicting is not None:
            raw_doc = self.session.get(RawDocument, conflicting.raw_document_id)
            if raw_doc is None:
                raise StorageIntegrityError("statement references a missing raw document")
            if raw_doc.sha256 != checksum:
                raise StatementConflictError(
                    "statement_ref already exists for this contract and period with different content"
                )
            return raw_doc, conflicting

        metadata = {
            "statement_ref": document.statement_ref,
            "contract_code": document.contract_code,
            "period_start": document.period_start.isoformat(),
            "period_end": document.period_end.isoformat(),
            "cedant_ref": document.cedant_ref,
            "currency": document.currency,
        }
        raw, _created = self._get_or_create_raw(
            source_kind="statement_json",
            content=payload,
            content_type="application/json",
            metadata=metadata,
        )
        statement = self.session.scalar(select(Statement).where(Statement.raw_document_id == raw.id))
        if statement is None:
            statement = Statement(
                raw_document_id=raw.id,
                statement_ref=document.statement_ref,
                contract_code=document.contract_code,
                period_start=document.period_start,
                period_end=document.period_end,
                currency=document.currency,
                cedant_ref=document.cedant_ref,
                lines_json=[line.model_dump(mode="json") for line in document.lines],
            )
            self.session.add(statement)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            winner = self.session.scalar(
                select(Statement).where(Statement.raw_document_id == raw.id)
            )
            if winner is not None:
                return self.session.get_one(RawDocument, winner.raw_document_id), winner
            raise StatementConflictError(
                "statement_ref already exists for this contract and period with different content"
            ) from exc
        return raw, statement

    def get_statement(self, statement_id: str) -> Statement | None:
        return self.session.get(Statement, statement_id)
