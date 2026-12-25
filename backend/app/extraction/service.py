"""Creates reviewable extraction drafts.

LLM output is a suggestion, never an authoritative business decision. A payload
is validated against its schema before it is stored; invalid output is rejected.
"""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import RawDocument
from app.extraction.schemas import (
    AddendumExtractionOutput,
    ClauseExtractionOutput,
    StatementExtractionOutput,
)
from app.rules.models import ExtractionDraft

_DRAFT_TYPE_TO_SCHEMA: dict[str, type[BaseModel]] = {
    "clause": ClauseExtractionOutput,
    "addendum": AddendumExtractionOutput,
    "statement": StatementExtractionOutput,
}


def draft_to_dict(draft: ExtractionDraft, rule_version_id: str | None = None) -> dict[str, Any]:
    return {
        "id": str(draft.id),
        "raw_document_id": draft.source_document_id,
        "status": draft.status,
        "payload": {
            "contract_code": draft.contract_code,
            "draft_type": draft.draft_type,
            **draft.extraction_payload,
        },
        "rule_version_id": rule_version_id,
        "created_at": draft.created_at.isoformat() if draft.created_at else None,
    }


class ExtractionService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_extraction_draft(
        self, *, raw_document_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        fields = dict(payload)
        contract_code = fields.pop("contract_code", None)
        draft_type = fields.pop("draft_type", None)
        if not isinstance(contract_code, str) or not contract_code.strip():
            raise self._invalid(["payload.contract_code: required"])
        schema = _DRAFT_TYPE_TO_SCHEMA.get(draft_type) if isinstance(draft_type, str) else None
        if schema is None:
            raise self._invalid(["payload.draft_type: must be clause, addendum or statement"])
        try:
            validated = schema.model_validate(fields)
        except ValidationError as exc:
            # Field locations and error types only: never echo document content.
            raise self._invalid(
                [
                    f"payload.{'.'.join(str(p) for p in e['loc'])}: {e['type']}"
                    for e in exc.errors()
                ]
            ) from None
        if self.session.get(RawDocument, raw_document_id) is None:
            raise ApiError("source document not found", status_code=404, code="not_found")

        draft = ExtractionDraft(
            id=uuid.uuid4(),
            contract_code=contract_code.strip(),
            draft_type=draft_type,
            extraction_payload=validated.model_dump(mode="json"),
            source_document_id=raw_document_id,
            status="pending",
        )
        self.session.add(draft)
        self.session.commit()
        self.session.refresh(draft)
        return draft_to_dict(draft)

    @staticmethod
    def _invalid(details: list[str]) -> ApiError:
        return ApiError(
            "extraction payload failed validation",
            details=details,
            status_code=422,
            code="validation_error",
        )
