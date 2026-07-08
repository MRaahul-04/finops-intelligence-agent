from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EventDomain = Literal["cloud", "license", "workforce", "vendor", "unknown"]


class CostEvent(BaseModel):
    """Normalized event shape for simulated enterprise operations data.

    The model intentionally supports multiple cost domains so the orchestrator
    and specialist agents can be exercised without external system dependencies.
    """

    model_config = ConfigDict(extra="allow")

    event_id: str = Field(default_factory=lambda: f"evt_{uuid4().hex}")
    event_type: str
    source: str = "simulator"
    domain: EventDomain = "unknown"

    resource_id: str | None = None
    service: str | None = None
    cloud_provider: str | None = None

    team: str | None = None
    project: str | None = None
    environment: str | None = None
    owner: str | None = None

    monthly_cost: float = Field(default=0, ge=0)
    previous_monthly_cost: float | None = Field(default=None, ge=0)
    cost_delta_percent: float | None = None

    cpu_utilization: float | None = Field(default=None, ge=0, le=100)
    memory_utilization: float | None = Field(default=None, ge=0, le=100)
    storage_gb: float | None = Field(default=None, ge=0)
    network_gb: float | None = Field(default=None, ge=0)

    created_by: str | None = None
    terraform_module: str | None = None
    jenkins_job: str | None = None
    approval_ticket: str | None = None

    app_name: str | None = None
    assigned_seats: int | None = Field(default=None, ge=0)
    active_users: int | None = Field(default=None, ge=0)
    unused_seats: int | None = Field(default=None, ge=0)
    unit_price: float | None = Field(default=None, ge=0)
    last_used_days: int | None = Field(default=None, ge=0)

    employee_id: str | None = None
    role: str | None = None
    billable_utilization: float | None = Field(default=None, ge=0, le=100)
    bench_days: int | None = Field(default=None, ge=0)
    allocation_percent: float | None = Field(default=None, ge=0, le=100)

    vendor_name: str | None = None
    invoice_id: str | None = None
    invoice_amount: float | None = Field(default=None, ge=0)
    billed_rate: float | None = Field(default=None, ge=0)
    contracted_rate: float | None = Field(default=None, ge=0)
    billed_hours: float | None = Field(default=None, ge=0)
    sla_credits_due: float | None = Field(default=None, ge=0)

    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("environment")
    @classmethod
    def normalize_environment(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.lower().strip()

    @field_validator("domain", mode="before")
    @classmethod
    def infer_domain(cls, value):
        return value or "unknown"

    @model_validator(mode="after")
    def derive_fields(self):
        if self.domain == "unknown":
            lowered = f"{self.event_type} {self.service or ''}".lower()
            if any(token in lowered for token in ["ec2", "cloud", "vm", "rds", "s3", "kubernetes"]):
                self.domain = "cloud"
            elif any(token in lowered for token in ["license", "seat", "saas"]):
                self.domain = "license"
            elif any(token in lowered for token in ["workforce", "bench", "utilization", "allocation"]):
                self.domain = "workforce"
            elif any(token in lowered for token in ["vendor", "invoice", "contract", "rate"]):
                self.domain = "vendor"

        if self.cost_delta_percent is None and self.previous_monthly_cost and self.previous_monthly_cost > 0:
            self.cost_delta_percent = round(((self.monthly_cost - self.previous_monthly_cost) / self.previous_monthly_cost) * 100, 2)

        if self.unused_seats is None and self.assigned_seats is not None and self.active_users is not None:
            self.unused_seats = max(self.assigned_seats - self.active_users, 0)

        return self


class ProcessEventResponse(BaseModel):
    event_id: str
    status: Literal["processed", "queued"]
    findings_count: int
    findings: list[dict[str, Any]] = Field(default_factory=list)
    trace_id: str


class BulkProcessEventResponse(BaseModel):
    status: Literal["processed", "queued"]
    events_count: int
    findings_count: int
    results: list[ProcessEventResponse]
