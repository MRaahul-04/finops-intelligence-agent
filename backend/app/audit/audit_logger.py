from app.db.sqlite import SQLiteStore
from app.models.audit import AuditEvent, AuditEventType, AuditSeverity


class AuditLogger:
    """Small audit facade so routes and services do not know SQLite details."""

    def __init__(self, store: SQLiteStore):
        self.store = store

    def record(
        self,
        *,
        event_type: AuditEventType,
        entity_type: str,
        entity_id: str,
        message: str,
        actor: str = "system",
        severity: AuditSeverity = AuditSeverity.INFO,
        trace_id: str | None = None,
        metadata: dict | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            event_type=event_type,
            actor=actor,
            entity_type=entity_type,
            entity_id=entity_id,
            severity=severity,
            message=message,
            trace_id=trace_id,
            metadata=metadata or {},
        )
        self.store.save_audit_event(event)
        return event
