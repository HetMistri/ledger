from __future__ import annotations

import hmac
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.api.ports import ServicePorts, build_ports
from app.config.settings import Settings, get_settings
from app.db.session import get_session
from app.exceptions.service import ExceptionService
from app.ingestion.service import IngestionService
from app.ingestion.storage import PrivateBlobStore


@dataclass(frozen=True)
class AuthContext:
    actor_id: str
    roles: frozenset[str]


def get_auth_context(
    _request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header()] = None,
) -> AuthContext:
    mode = settings.TL_AUTH_MODE
    if mode == "local":
        return AuthContext(actor_id="local", roles=frozenset({"admin", "analyst"}))
    if mode != "bearer":
        raise ApiError(
            "authentication is misconfigured",
            status_code=500,
            code="auth_configuration_error",
        )
    if authorization is None or not authorization.startswith("Bearer "):
        raise ApiError("authentication required", status_code=401, code="unauthorized")
    token = authorization[len("Bearer ") :]
    admin_token = settings.TL_API_TOKEN_ADMIN
    analyst_token = settings.TL_API_TOKEN_ANALYST
    if admin_token and hmac.compare_digest(token, admin_token):
        return AuthContext(actor_id="admin", roles=frozenset({"admin", "analyst"}))
    if analyst_token and hmac.compare_digest(token, analyst_token):
        return AuthContext(actor_id="analyst", roles=frozenset({"analyst"}))
    raise ApiError("invalid credentials", status_code=401, code="unauthorized")


def require_role(role: str) -> Callable[[AuthContext], AuthContext]:
    def _checker(auth: Annotated[AuthContext, Depends(get_auth_context)]) -> AuthContext:
        if role not in auth.roles:
            raise ApiError("insufficient permissions", status_code=403, code="forbidden")
        return auth

    return _checker


def get_blob_store(settings: Annotated[Settings, Depends(get_settings)]) -> PrivateBlobStore:
    return PrivateBlobStore(settings.PRIVATE_STORAGE_DIR)


def get_ingestion_service(
    session: Annotated[Session, Depends(get_session)],
    store: Annotated[PrivateBlobStore, Depends(get_blob_store)],
) -> IngestionService:
    return IngestionService(session, store)


def get_exception_service(
    session: Annotated[Session, Depends(get_session)],
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
) -> ExceptionService:
    return ExceptionService(session, ingestion)


def get_ports(session: Annotated[Session, Depends(get_session)]) -> ServicePorts:
    return build_ports(session)
