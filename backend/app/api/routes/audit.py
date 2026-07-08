from fastapi import APIRouter, Depends, Query

from app.api.deps import get_store, require_api_key
from app.db.sqlite import SQLiteStore
from app.models.audit import AuditEventType, AuditTimelineResponse

router = APIRouter(prefix="/audit", tags=["audit"], dependencies=[Depends(require_api_key)])


@router.get("/events", response_model=AuditTimelineResponse)
def list_audit_events(
    limit: int = Query(default=100, ge=1, le=500),
    event_type: AuditEventType | None = Query(default=None),
    store: SQLiteStore = Depends(get_store),
):
    events = store.list_audit_events(limit=limit, event_type=event_type.value if event_type else None)
    return AuditTimelineResponse(events=events, summary=store.audit_summary())


@router.get("/summary")
def audit_summary(store: SQLiteStore = Depends(get_store)):
    return store.audit_summary()
