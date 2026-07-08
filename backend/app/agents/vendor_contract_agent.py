from app.agents.base import BaseAgent
from app.models.events import CostEvent
from app.models.findings import Finding, Severity


class VendorContractAgent(BaseAgent):
    name = "vendor_contract_agent"

    def analyze(self, event: CostEvent) -> list[Finding]:
        if event.domain not in {"vendor", "unknown"}:
            return []
        findings: list[Finding] = []
        findings.extend(self._check_rate_card_variance(event))
        findings.extend(self._check_sla_credits(event))
        return findings

    def _check_rate_card_variance(self, event: CostEvent) -> list[Finding]:
        if event.billed_rate is None or event.contracted_rate is None or event.billed_hours is None:
            return []
        if event.billed_rate <= event.contracted_rate:
            return []

        overage = (event.billed_rate - event.contracted_rate) * event.billed_hours
        if overage < 100:
            return []

        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="vendor_rate_card_variance",
                title="Vendor rate card variance detected",
                description=(
                    f"{event.vendor_name or 'Vendor'} billed ${event.billed_rate:,.2f}/hr against "
                    f"contracted ${event.contracted_rate:,.2f}/hr for {event.billed_hours} hours."
                ),
                resource_id=event.invoice_id,
                team=event.team,
                project=event.project,
                service=event.vendor_name,
                environment=event.environment,
                estimated_monthly_waste=round(overage, 2),
                confidence=0.88,
                severity=Severity.HIGH if overage >= 5000 else Severity.MEDIUM,
                recommended_action="Raise invoice dispute and request vendor credit against the contract rate card.",
                reversible=False,
                requires_approval=True,
                evidence={
                    "invoice_id": event.invoice_id,
                    "billed_rate": event.billed_rate,
                    "contracted_rate": event.contracted_rate,
                    "billed_hours": event.billed_hours,
                    "overage": overage,
                },
            )
        ]

    def _check_sla_credits(self, event: CostEvent) -> list[Finding]:
        if event.sla_credits_due is None or event.sla_credits_due <= 0:
            return []
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="unclaimed_sla_credit",
                title="Unclaimed vendor SLA credit detected",
                description=(
                    f"{event.vendor_name or 'Vendor'} appears to owe ${event.sla_credits_due:,.2f} in SLA credits."
                ),
                resource_id=event.invoice_id,
                team=event.team,
                project=event.project,
                service=event.vendor_name,
                environment=event.environment,
                estimated_monthly_waste=round(event.sla_credits_due, 2),
                confidence=0.82,
                severity=Severity.MEDIUM,
                recommended_action="Generate a claim packet with incident evidence and contract clause reference.",
                reversible=False,
                requires_approval=True,
                evidence={"invoice_id": event.invoice_id, "sla_credits_due": event.sla_credits_due},
            )
        ]
