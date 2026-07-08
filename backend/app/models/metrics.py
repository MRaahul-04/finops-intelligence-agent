from pydantic import BaseModel, Field


class RoiMetrics(BaseModel):
    findings_count: int
    open_findings_count: int
    estimated_monthly_savings: float = Field(ge=0)
    estimated_annual_savings: float = Field(ge=0)
    autonomous_candidates: int
    soft_escalation_candidates: int
    hitl_candidates: int
    realized_monthly_savings: float = Field(default=0, ge=0)
    realization_note: str
