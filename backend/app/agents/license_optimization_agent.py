from app.agents.base import BaseAgent
from app.models.events import CostEvent
from app.models.findings import Finding, Severity


class LicenseOptimizationAgent(BaseAgent):
    name = "license_optimization_agent"

    def analyze(self, event: CostEvent) -> list[Finding]:
        if event.domain not in {"license", "unknown"}:
            return []
        findings: list[Finding] = []
        findings.extend(self._check_unused_seats(event))
        findings.extend(self._check_inactive_assigned_license(event))
        return findings

    def _check_unused_seats(self, event: CostEvent) -> list[Finding]:
        if event.assigned_seats is None or event.active_users is None or event.unit_price is None:
            return []
        unused = max(event.assigned_seats - event.active_users, 0)
        if unused < 5:
            return []

        waste = unused * event.unit_price
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="unused_saas_seats",
                title="Unused SaaS licenses detected",
                description=(
                    f"{event.app_name or event.service or 'SaaS app'} has {unused} unused seats "
                    f"at ${event.unit_price:,.2f} per seat per month."
                ),
                resource_id=event.app_name or event.service,
                team=event.team,
                project=event.project,
                service=event.app_name or event.service,
                environment=event.environment,
                estimated_monthly_waste=round(waste, 2),
                confidence=0.86,
                severity=Severity.MEDIUM if waste < 5000 else Severity.HIGH,
                recommended_action="Reclaim unused seats or downgrade the subscription tier after owner validation.",
                reversible=True,
                requires_approval=waste >= 5000,
                evidence={
                    "assigned_seats": event.assigned_seats,
                    "active_users": event.active_users,
                    "unused_seats": unused,
                    "unit_price": event.unit_price,
                },
            )
        ]

    def _check_inactive_assigned_license(self, event: CostEvent) -> list[Finding]:
        if event.last_used_days is None or event.unit_price is None:
            return []
        if event.last_used_days < 60:
            return []
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="inactive_license_assignment",
                title="Inactive license assignment detected",
                description=(
                    f"A license for {event.app_name or event.service or 'SaaS app'} has not been used "
                    f"for {event.last_used_days} days."
                ),
                resource_id=event.employee_id or event.app_name or event.service,
                team=event.team,
                project=event.project,
                service=event.app_name or event.service,
                environment=event.environment,
                estimated_monthly_waste=round(event.unit_price, 2),
                confidence=0.8,
                severity=Severity.LOW,
                recommended_action="Notify the user and revoke the license if no response is received.",
                reversible=True,
                requires_approval=False,
                evidence={"last_used_days": event.last_used_days, "unit_price": event.unit_price},
            )
        ]
