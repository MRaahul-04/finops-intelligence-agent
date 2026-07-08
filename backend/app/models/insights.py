from typing import Any

from pydantic import BaseModel, Field

from app.models.actions import ActionDecision
from app.models.audit import AuditEvent
from app.models.findings import FindingRecord


class FindingInsightResponse(BaseModel):
    finding_id: str
    summary: str
    risk_level: str
    decision_status: str
    flaw_signals: list[str] = Field(default_factory=list)
    recommended_next_actions: list[str] = Field(default_factory=list)
    memory_enabled: bool = False
    related_memory_count: int = 0
    related_memory: list[dict[str, Any]] = Field(default_factory=list)
    similar_findings: list[FindingRecord] = Field(default_factory=list)
    audit_events: list[AuditEvent] = Field(default_factory=list)
    record: FindingRecord
    action: ActionDecision | None = None
