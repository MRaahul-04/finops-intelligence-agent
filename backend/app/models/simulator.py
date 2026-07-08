from typing import Literal

from pydantic import BaseModel, Field

from app.models.events import CostEvent, BulkProcessEventResponse
from app.models.metrics import RoiMetrics


class ScenarioDefinition(BaseModel):
    scenario_id: str
    name: str
    summary: str
    business_unit: str
    risk_level: Literal["low", "medium", "high", "critical"]
    estimated_duration_seconds: int = 45
    narrative_steps: list[str] = Field(default_factory=list)
    events: list[CostEvent]


class ScenarioRunRequest(BaseModel):
    scenario_id: str
    reset_before_run: bool = False
    actor: str = "agentic.operator@finops.ai"
    seed: int | None = None


class ScenarioRunResponse(BaseModel):
    scenario_id: str
    scenario_name: str
    status: Literal["completed"]
    narrative_steps: list[str]
    events_count: int
    findings_count: int
    seed: int | None = None
    response: BulkProcessEventResponse
    roi: RoiMetrics
