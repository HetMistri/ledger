from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.api.errors import ServiceUnavailableError


class ExtractionService(Protocol):
    def create_extraction_draft(self, *, raw_document_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...

    def decide_extraction(self, *, extraction_id: str, decision: str, actor_id: str) -> dict[str, Any]: ...


class RuleVersionService(Protocol):
    def activate(self, *, version_id: str, actor_id: str) -> dict[str, Any]: ...


class ReconciliationService(Protocol):
    def reconcile(self, *, statement_id: str, resolution_date: str) -> dict[str, Any]: ...

    def get_result(self, *, reconciliation_id: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ServicePorts:
    extraction: ExtractionService
    rule_versions: RuleVersionService
    reconciliation: ReconciliationService


class _UnavailableExtractionService:
    def create_extraction_draft(self, *, raw_document_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        raise ServiceUnavailableError("extraction service")

    def decide_extraction(self, *, extraction_id: str, decision: str, actor_id: str) -> dict[str, Any]:
        raise ServiceUnavailableError("extraction approval service")


class _UnavailableRuleVersionService:
    def activate(self, *, version_id: str, actor_id: str) -> dict[str, Any]:
        raise ServiceUnavailableError("rule version activation service")


class _UnavailableReconciliationService:
    def reconcile(self, *, statement_id: str, resolution_date: str) -> dict[str, Any]:
        raise ServiceUnavailableError("reconciliation engine")

    def get_result(self, *, reconciliation_id: str) -> dict[str, Any]:
        raise ServiceUnavailableError("reconciliation result store")


default_ports = ServicePorts(
    extraction=_UnavailableExtractionService(),
    rule_versions=_UnavailableRuleVersionService(),
    reconciliation=_UnavailableReconciliationService(),
)
