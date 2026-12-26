"""Service interfaces the API routes depend on, and their wiring."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from sqlalchemy.orm import Session

from app.extraction.service import ExtractionService
from app.reconciliation.service import ReconciliationService
from app.rules.service import RulesService


class ExtractionPort(Protocol):
    def create_extraction_draft(self, *, raw_document_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...

    def create_extraction_draft_from_document(
        self, *, raw_document_id: str, contract_code: str, draft_type: str, document_text: str
    ) -> dict[str, Any]: ...


class RuleVersionPort(Protocol):
    def decide_extraction(self, *, extraction_id: str, decision: str, actor_id: str) -> dict[str, Any]: ...

    def activate(self, *, version_id: str, actor_id: str) -> dict[str, Any]: ...


class ReconciliationPort(Protocol):
    def reconcile(self, *, statement_id: str, resolution_date: str) -> dict[str, Any]: ...

    def get_result(self, *, reconciliation_id: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ServicePorts:
    extraction: ExtractionPort
    rule_versions: RuleVersionPort
    reconciliation: ReconciliationPort


class _UnavailableExtractionService:
    """Stub that raises ServiceUnavailableError for FastAPI dependency injection."""

    def create_extraction_draft(self, *, raw_document_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("extraction service")

    def create_extraction_draft_from_document(
        self, *, raw_document_id: str, contract_code: str, draft_type: str, document_text: str
    ) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("extraction service")


class _UnavailableRuleVersionService:
    """Stub that raises ServiceUnavailableError for FastAPI dependency injection."""

    def decide_extraction(self, *, extraction_id: str, decision: str, actor_id: str) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("extraction approval service")

    def activate(self, *, version_id: str, actor_id: str) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("rule version activation service")


class _UnavailableReconciliationService:
    """Stub that raises ServiceUnavailableError for FastAPI dependency injection."""

    def reconcile(self, *, statement_id: str, resolution_date: str) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("reconciliation engine")

    def get_result(self, *, reconciliation_id: str) -> dict[str, Any]:
        from app.api.errors import ServiceUnavailableError
        raise ServiceUnavailableError("reconciliation result store")


def build_ports(session: Session) -> ServicePorts:
    """Wire the real services to one request-scoped session."""
    return ServicePorts(
        extraction=ExtractionService(session),
        rule_versions=RulesService(session),
        reconciliation=ReconciliationService(session),
    )
