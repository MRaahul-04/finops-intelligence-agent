from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FindingStatus(StrEnum):
    OPEN = "open"
    APPROVED = "approved"
    REJECTED = "rejected"
    REMEDIATED = "remediated"
    IGNORED = "ignored"


class Finding(BaseModel):
    finding_id: str = Field(default_factory=lambda: f"fin_{uuid4().hex}")
    event_id: str
    agent_name: str
    finding_type: str

    title: str
    description: str

    resource_id: str | None = None
    team: str | None = None
    project: str | None = None
    service: str | None = None
    environment: str | None = None

    estimated_monthly_waste: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    severity: Severity
    recommended_action: str
    reversible: bool = True
    requires_approval: bool = False

    evidence: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: FindingStatus = FindingStatus.OPEN

    def dedupe_key(self) -> str:
        return "|".join(
            [
                self.agent_name,
                self.finding_type,
                self.resource_id or "none",
                self.service or "none",
                self.team or "none",
            ]
        )


class FindingRecord(BaseModel):
    finding: Finding
    impact_score: int
    impact_rationale: str
    action_decision: dict[str, Any]
