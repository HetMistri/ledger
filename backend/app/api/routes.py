from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    AuthContext,
    get_exception_service,
    get_ingestion_service,
    get_ports,
    require_role,
)
from app.api.ports import ServicePorts
from app.api.schemas import (
    ExceptionRead,
    ExtractionCreateRequest,
    ExtractionDecisionRequest,
    ExtractionDraftRead,
    ExtractionFromDocumentRequest,
    QueryDraftCreateRequest,
    QueryDraftRead,
    RawDocumentRead,
    ReconcileRequest,
    ReconciliationResultRead,
    RuleVersionRead,
    StatementRead,
)
from app.db.models import RawDocument, Statement
from app.db.session import get_session
from app.exceptions.models import QueryDraft
from app.exceptions.schemas import ExceptionCreateRequest as D2ExceptionCreateRequest
from app.exceptions.service import ExceptionService
from app.ingestion.schemas import StatementDocument
from app.ingestion.service import IngestionService
from app.ingestion.storage import sha256_hex

router = APIRouter()


def _raw_document_read(raw: RawDocument) -> RawDocumentRead:
    return RawDocumentRead(
        id=raw.id,
        sha256=raw.sha256,
        source_kind=raw.source_kind,
        content_type=raw.content_type,
        size_bytes=raw.size_bytes,
        metadata=raw.metadata_json,
        created_at=raw.created_at,
    )


def _statement_read(statement: Statement) -> StatementRead:
    return StatementRead(
        id=statement.id,
        raw_document_id=statement.raw_document_id,
        statement_ref=statement.statement_ref,
        contract_code=statement.contract_code,
        period_start=statement.period_start,
        period_end=statement.period_end,
        currency="INR",
        cedant_ref=statement.cedant_ref,
        lines=statement.lines_json,
        created_at=statement.created_at,
    )


@router.post("/treaties", status_code=201, response_model=RawDocumentRead)
def create_treaty(
    content: Annotated[bytes, Body(media_type="application/octet-stream")],
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
    session: Annotated[Session, Depends(get_session)],
    filename: Annotated[str, Query(max_length=255)] = "treaty-upload",
) -> RawDocumentRead:
    raw = ingestion.ingest_treaty_file(filename, content)
    session.refresh(raw)
    return _raw_document_read(raw)


@router.post(
    "/statements",
    responses={200: {"model": StatementRead}, 201: {"model": StatementRead}},
)
def create_statement(
    body: StatementDocument,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
    session: Annotated[Session, Depends(get_session)],
) -> JSONResponse:
    payload = body.model_dump_json().encode("utf-8")
    checksum = sha256_hex(payload)
    existing = session.scalar(
        select(Statement).where(
            Statement.contract_code == body.contract_code,
            Statement.statement_ref == body.statement_ref,
            Statement.period_start == body.period_start,
            Statement.period_end == body.period_end,
        )
    )
    already_identical = False
    if existing is not None:
        raw_doc = session.get(RawDocument, existing.raw_document_id)
        already_identical = raw_doc is not None and raw_doc.sha256 == checksum
    _, statement = ingestion.ingest_statement_json(payload)
    session.refresh(statement)
    status_code = 200 if already_identical else 201
    return JSONResponse(
        status_code=status_code,
        content=_statement_read(statement).model_dump(mode="json"),
    )


@router.post("/rules/extractions", status_code=201, responses={201: {"model": ExtractionDraftRead}})
def create_extraction(
    body: ExtractionCreateRequest,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return ports.extraction.create_extraction_draft(
        raw_document_id=body.raw_document_id, payload=body.payload
    )


@router.post(
    "/rules/extractions/from-document",
    status_code=201,
    response_model=ExtractionDraftRead,
)
async def create_extraction_from_document(
    body: ExtractionFromDocumentRequest,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return await ports.extraction.create_extraction_draft_from_document(
        raw_document_id=body.raw_document_id,
        contract_code=body.contract_code,
        draft_type=body.draft_type,
        document_text=body.document_text,
    )


@router.post(
    "/rules/approvals/{extraction_id}",
    responses={200: {"model": ExtractionDraftRead}},
)
def decide_extraction(
    extraction_id: str,
    body: ExtractionDecisionRequest,
    auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return ports.rule_versions.decide_extraction(
        extraction_id=extraction_id, decision=body.decision, actor_id=auth.actor_id
    )


@router.post(
    "/rule-versions/{version_id}/activate",
    responses={200: {"model": RuleVersionRead}},
)
def activate_rule_version(
    version_id: str,
    auth: Annotated[AuthContext, Depends(require_role("admin"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return ports.rule_versions.activate(version_id=version_id, actor_id=auth.actor_id)


@router.post("/reconcile", status_code=201, responses={201: {"model": ReconciliationResultRead}})
def reconcile(
    body: ReconcileRequest,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return ports.reconciliation.reconcile(
        statement_id=body.statement_id, resolution_date=body.resolution_date.isoformat()
    )


@router.get("/reconcile/{reconciliation_id}", responses={200: {"model": ReconciliationResultRead}})
def get_reconciliation(
    reconciliation_id: str,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    ports: Annotated[ServicePorts, Depends(get_ports)],
) -> dict[str, Any]:
    return ports.reconciliation.get_result(reconciliation_id=reconciliation_id)


@router.post("/exceptions", status_code=201, response_model=ExceptionRead)
def create_exception(
    body: D2ExceptionCreateRequest,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    exceptions: Annotated[ExceptionService, Depends(get_exception_service)],
) -> ExceptionRead:
    return exceptions.create_exception(body)


@router.post(
    "/query-drafts",
    responses={200: {"model": QueryDraftRead}, 201: {"model": QueryDraftRead}},
)
def create_query_draft(
    body: QueryDraftCreateRequest,
    _auth: Annotated[AuthContext, Depends(require_role("analyst"))],
    exceptions: Annotated[ExceptionService, Depends(get_exception_service)],
) -> JSONResponse:
    existing = exceptions.session.scalar(
        select(QueryDraft).where(QueryDraft.exception_id == body.exception_id)
    )
    result = exceptions.create_or_get_query_draft(body)
    status_code = 200 if existing is not None else 201
    return JSONResponse(status_code=status_code, content=result.model_dump(mode="json"))
