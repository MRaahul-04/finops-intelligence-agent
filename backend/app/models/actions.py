from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ActionType(StrEnum):
    AUTONOMOUS = "autonomous"
    SOFT_ESCALATION = "soft_escalation"
    HUMAN_IN_THE_LOOP = "human_in_the_loop"


class ActionStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    SIMULATED = "simulated"
    FAILED = "failed"


class ActionDecision(BaseModel):
    action_id: str = Field(default_factory=lambda: f"act_{uuid4().hex}")
    finding_id: str
    action_type: ActionType
    status: ActionStatus = ActionStatus.PROPOSED
    reason: str
    next_step: str
    remediation_command: str | None = None
    risk_notes: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class RemediationResult(BaseModel):
    action_id: str
    finding_id: str
    status: ActionStatus
    message: str
    simulated: bool = True
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class ApprovalRequest(BaseModel):
    approver: str
    comment: str | None = None


class RejectionRequest(BaseModel):
    rejected_by: str
    reason: str
