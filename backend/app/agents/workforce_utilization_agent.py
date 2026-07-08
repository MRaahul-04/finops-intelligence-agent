from app.agents.base import BaseAgent
from app.models.events import CostEvent
from app.models.findings import Finding, Severity


class WorkforceUtilizationAgent(BaseAgent):
    name = "workforce_utilization_agent"

    def analyze(self, event: CostEvent) -> list[Finding]:
        if event.domain not in {"workforce", "unknown"}:
            return []
        findings: list[Finding] = []
        findings.extend(self._check_bench_cost(event))
        findings.extend(self._check_low_billable_utilization(event))
        return findings

    def _check_bench_cost(self, event: CostEvent) -> list[Finding]:
        if event.bench_days is None or event.monthly_cost <= 0:
            return []
        if event.bench_days < 10:
            return []

        waste = min(event.monthly_cost * (event.bench_days / 22), event.monthly_cost)
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="bench_cost_leak",
                title="Bench cost leakage detected",
                description=(
                    f"{event.role or 'Resource'} has {event.bench_days} bench days, creating an estimated "
                    f"${waste:,.2f} monthly cost exposure."
                ),
                resource_id=event.employee_id,
                team=event.team,
                project=event.project,
                service="workforce",
                environment=event.environment,
                estimated_monthly_waste=round(waste, 2),
                confidence=0.74,
                severity=Severity.HIGH if waste >= 5000 else Severity.MEDIUM,
                recommended_action="Escalate to delivery manager for allocation, redeployment, or cost recovery plan.",
                reversible=False,
                requires_approval=True,
                evidence={"bench_days": event.bench_days, "monthly_cost": event.monthly_cost, "role": event.role},
            )
        ]

    def _check_low_billable_utilization(self, event: CostEvent) -> list[Finding]:
        if event.billable_utilization is None or event.monthly_cost <= 0:
            return []
        if event.billable_utilization >= 60:
            return []

        waste = event.monthly_cost * ((60 - event.billable_utilization) / 100)
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="low_billable_utilization",
                title="Low billable utilization detected",
                description=(
                    f"Billable utilization is {event.billable_utilization}% against the 60% threshold."
                ),
                resource_id=event.employee_id,
                team=event.team,
                project=event.project,
                service="workforce",
                environment=event.environment,
                estimated_monthly_waste=round(waste, 2),
                confidence=0.68,
                severity=Severity.MEDIUM,
                recommended_action="Review project staffing plan and allocation mix with delivery leadership.",
                reversible=False,
                requires_approval=True,
                evidence={"billable_utilization": event.billable_utilization, "threshold": 60, "monthly_cost": event.monthly_cost},
            )
        ]
