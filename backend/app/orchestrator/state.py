from typing import Any, TypedDict

from app.models.actions import ActionDecision
from app.models.events import CostEvent
from app.models.findings import Finding, FindingRecord
from app.scoring.impact_scorer import ImpactAssessment


class OrchestratorState(TypedDict, total=False):
    trace_id: str
    event: CostEvent
    findings: list[Finding]
    impact_assessments: list[ImpactAssessment]
    decisions: list[ActionDecision]
    records: list[FindingRecord]
    metadata: dict[str, Any]
