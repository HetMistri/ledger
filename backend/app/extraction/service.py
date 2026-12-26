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
from app.extraction.client import (
    LLMClient,
    LLMProviderError,
    LLMTimeoutError,
    LLMValidationError,
)
from app.extraction.prompts import (
    ADDENDUM_EXTRACTION_PROMPT,
    CLAUSE_EXTRACTION_PROMPT,
    STATEMENT_EXTRACTION_PROMPT,
    SYSTEM_PROMPT,
)
from app.extraction.providers import create_llm_provider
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

_DRAFT_TYPE_TO_PROMPT: dict[str, str] = {
    "clause": CLAUSE_EXTRACTION_PROMPT,
    "addendum": ADDENDUM_EXTRACTION_PROMPT,
    "statement": STATEMENT_EXTRACTION_PROMPT,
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

    async def create_extraction_draft_from_document(
        self,
        *,
        raw_document_id: str,
        contract_code: str,
        draft_type: str,
        document_text: str,
    ) -> dict[str, Any]:
        """Create an extraction draft from raw document text using an LLM provider.

        Reads raw document text, selects a provider via the ``LLM_PROVIDER``
        environment variable (default ``openai``), calls
        :meth:`LLMClient.extract_structured` with the right prompt and schema,
        and persists the validated result as an :class:`ExtractionDraft`.

        LLM output is a suggestion, never an authoritative business decision.
        The result is re-validated against the schema before persisting
        (belt-and-suspenders).

        Args:
            raw_document_id: Identifier of the source :class:`RawDocument`.
            contract_code: Contract or treaty code for the draft.
            draft_type: One of ``"clause"``, ``"addendum"``, ``"statement"``.
            document_text: Raw text extracted from the source document.

        Returns:
            A draft dictionary in the same shape as :func:`draft_to_dict`.

        Raises:
            ApiError: 422 for invalid draft type, empty document text, or
                invalid LLM output; 404 if the raw document does not exist;
                502/503 if the LLM provider is unavailable or misconfigured.
        """
        # Validate draft type.
        schema = (
            _DRAFT_TYPE_TO_SCHEMA.get(draft_type) if isinstance(draft_type, str) else None
        )
        if schema is None:
            raise self._invalid(
                ["draft_type: must be clause, addendum or statement"]
            )

        # Validate document text.
        if not isinstance(document_text, str) or not document_text.strip():
            raise self._invalid(["document_text: must be a non-empty string"])

        # Validate contract code.
        if not isinstance(contract_code, str) or not contract_code.strip():
            raise self._invalid(["contract_code: required"])

        # Validate raw document exists.
        if self.session.get(RawDocument, raw_document_id) is None:
            raise ApiError(
                "source document not found", status_code=404, code="not_found"
            )

        # Select provider via LLM_PROVIDER env var (default openai).
        try:
            provider = create_llm_provider()
        except LLMProviderError as exc:
            raise ApiError(
                "LLM provider is not configured",
                status_code=502,
                code="provider_error",
            ) from exc

        if not getattr(provider, "configured", True):
            raise ApiError(
                "LLM provider is not configured",
                status_code=502,
                code="provider_error",
            )

        # Build prompt: SYSTEM_PROMPT as system role; document text as user role.
        prompt_template = _DRAFT_TYPE_TO_PROMPT[draft_type]
        prompt_text = prompt_template.replace("{document_text}", document_text)

        # Call LLM and parse structured output.
        try:
            async with LLMClient(
                provider=provider, system_prompt=SYSTEM_PROMPT
            ) as client:
                result = await client.extract_structured(prompt_text, schema)
        except LLMValidationError:
            raise ApiError(
                "LLM output failed schema validation",
                status_code=422,
                code="validation_error",
            ) from None
        except LLMTimeoutError:
            raise ApiError(
                "LLM provider request timed out",
                status_code=502,
                code="provider_error",
            ) from None
        except LLMProviderError:
            raise ApiError(
                "LLM provider request failed",
                status_code=502,
                code="provider_error",
            ) from None

        # Belt-and-suspenders: re-validate against schema before persisting.
        try:
            validated = schema.model_validate(result)
        except ValidationError as exc:
            raise self._invalid(
                [
                    f"{'.'.join(str(p) for p in e['loc'])}: {e['type']}"
                    for e in exc.errors()
                ]
            ) from None

        # Persist — same as create_extraction_draft.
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
