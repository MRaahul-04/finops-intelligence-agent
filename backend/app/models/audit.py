from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class AuditSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


class AuditEventType(StrEnum):
    EVENT_INGESTED = "event_ingested"
    FINDING_CREATED = "finding_created"
    DECISION_RECORDED = "decision_recorded"
    FINDING_APPROVED = "finding_approved"
    FINDING_REJECTED = "finding_rejected"
    REMEDIATION_SIMULATED = "remediation_simulated"
    SCENARIO_RUN_STARTED = "scenario_run_started"
    SCENARIO_RUN_COMPLETED = "scenario_run_completed"
    SCENARIO_RESET = "scenario_reset"
    POLICY_LOADED = "policy_loaded"


class AuditEvent(BaseModel):
    audit_id: str = Field(default_factory=lambda: f"aud_{uuid4().hex}")
    event_type: AuditEventType
    actor: str = "system"
    entity_type: str
    entity_id: str
    severity: AuditSeverity = AuditSeverity.INFO
    message: str
    trace_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AuditSummary(BaseModel):
    total_events: int
    approvals: int
    rejections: int
    remediations: int
    decisions: int = 0
    simulator_runs: int
    high_risk_events: int
    last_activity_at: datetime | None = None


class AuditTimelineResponse(BaseModel):
    events: list[AuditEvent]
    summary: AuditSummary
