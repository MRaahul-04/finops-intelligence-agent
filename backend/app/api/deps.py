from fastapi import Header, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.orchestrator.service import OrchestratorService
from app.db.sqlite import SQLiteStore
from app.actions.remediation import RemediationEngine
from app.audit.audit_logger import AuditLogger


def settings_dep() -> Settings:
    return get_settings()


def get_store(request: Request) -> SQLiteStore:
    return request.app.state.store


def get_orchestrator(request: Request) -> OrchestratorService:
    return request.app.state.orchestrator


def get_remediation_engine(request: Request) -> RemediationEngine:
    return request.app.state.remediation_engine


def get_audit_logger(request: Request) -> AuditLogger:
    return request.app.state.audit_logger


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if not settings.require_api_key:
        return
    expected = settings.api_key.get_secret_value() if settings.api_key else None
    if not expected or x_api_key != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")
