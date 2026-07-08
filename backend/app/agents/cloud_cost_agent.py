from app.agents.base import BaseAgent
from app.models.events import CostEvent
from app.models.findings import Finding, Severity


class CloudCostAgent(BaseAgent):
    name = "cloud_cost_agent"

    def analyze(self, event: CostEvent) -> list[Finding]:
        if event.domain not in {"cloud", "unknown"}:
            return []

        findings: list[Finding] = []
        findings.extend(self._check_idle_compute(event))
        findings.extend(self._check_overprovisioned_compute(event))
        findings.extend(self._check_cost_spike(event))
        findings.extend(self._check_missing_ownership_tags(event))
        return findings

    def _check_idle_compute(self, event: CostEvent) -> list[Finding]:
        service = (event.service or "").lower()
        if service not in {"ec2", "vm", "compute", "gce", "azure_vm"}:
            return []
        if event.cpu_utilization is None:
            return []
        if event.cpu_utilization >= 5 or event.monthly_cost < 500:
            return []

        production = event.environment == "production"
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="idle_compute_resource",
                title="Idle compute resource detected",
                description=(
                    f"{event.resource_id or 'Compute resource'} has CPU utilization of "
                    f"{event.cpu_utilization}% with a projected monthly cost of "
                    f"${event.monthly_cost:,.2f}."
                ),
                resource_id=event.resource_id,
                team=event.team,
                project=event.project,
                service=event.service,
                environment=event.environment,
                estimated_monthly_waste=round(event.monthly_cost, 2),
                confidence=0.9 if event.cpu_utilization < 3 else 0.84,
                severity=Severity.HIGH if production else Severity.MEDIUM,
                recommended_action="Stop, right-size, or schedule the instance after owner review.",
                reversible=True,
                requires_approval=production,
                evidence={
                    "cpu_utilization": event.cpu_utilization,
                    "memory_utilization": event.memory_utilization,
                    "monthly_cost": event.monthly_cost,
                    "environment": event.environment,
                    "created_by": event.created_by,
                    "terraform_module": event.terraform_module,
                    "jenkins_job": event.jenkins_job,
                },
            )
        ]

    def _check_overprovisioned_compute(self, event: CostEvent) -> list[Finding]:
        service = (event.service or "").lower()
        if service not in {"ec2", "vm", "compute", "gce", "azure_vm"}:
            return []
        if event.cpu_utilization is None or event.memory_utilization is None:
            return []
        if event.cpu_utilization >= 20 or event.memory_utilization >= 35 or event.monthly_cost < 1000:
            return []

        waste = event.monthly_cost * 0.45
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="overprovisioned_compute_resource",
                title="Over-provisioned compute resource detected",
                description=(
                    f"{event.resource_id or 'Compute resource'} appears oversized: CPU "
                    f"{event.cpu_utilization}%, memory {event.memory_utilization}%, "
                    f"monthly cost ${event.monthly_cost:,.2f}."
                ),
                resource_id=event.resource_id,
                team=event.team,
                project=event.project,
                service=event.service,
                environment=event.environment,
                estimated_monthly_waste=round(waste, 2),
                confidence=0.78,
                severity=Severity.MEDIUM,
                recommended_action="Right-size instance family or reduce node count during the next change window.",
                reversible=True,
                requires_approval=event.environment == "production",
                evidence={
                    "cpu_utilization": event.cpu_utilization,
                    "memory_utilization": event.memory_utilization,
                    "monthly_cost": event.monthly_cost,
                    "estimated_waste_formula": "monthly_cost * 0.45",
                },
            )
        ]

    def _check_cost_spike(self, event: CostEvent) -> list[Finding]:
        if event.cost_delta_percent is None:
            return []
        if event.cost_delta_percent < 30 or event.monthly_cost < 1000:
            return []

        incremental_cost = max(event.monthly_cost - (event.previous_monthly_cost or 0), 0)
        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="cloud_cost_spike",
                title="Cloud cost spike detected",
                description=(
                    f"{event.service or 'Cloud service'} cost increased by "
                    f"{event.cost_delta_percent}% to ${event.monthly_cost:,.2f}/month."
                ),
                resource_id=event.resource_id,
                team=event.team,
                project=event.project,
                service=event.service,
                environment=event.environment,
                estimated_monthly_waste=round(incremental_cost, 2),
                confidence=0.76,
                severity=Severity.HIGH if event.cost_delta_percent >= 75 else Severity.MEDIUM,
                recommended_action="Correlate the spike with deployment, Terraform change, or traffic event.",
                reversible=False,
                requires_approval=True,
                evidence={
                    "previous_monthly_cost": event.previous_monthly_cost,
                    "monthly_cost": event.monthly_cost,
                    "cost_delta_percent": event.cost_delta_percent,
                    "jenkins_job": event.jenkins_job,
                    "terraform_module": event.terraform_module,
                },
            )
        ]

    def _check_missing_ownership_tags(self, event: CostEvent) -> list[Finding]:
        if event.monthly_cost < 300:
            return []
        missing = [name for name, value in {"team": event.team, "project": event.project, "owner": event.owner}.items() if not value]
        if not missing:
            return []

        return [
            Finding(
                event_id=event.event_id,
                agent_name=self.name,
                finding_type="missing_ownership_tags",
                title="Cloud resource missing ownership context",
                description=(
                    f"{event.resource_id or 'Cloud resource'} is missing ownership metadata: "
                    f"{', '.join(missing)}. This blocks accountable FinOps remediation."
                ),
                resource_id=event.resource_id,
                team=event.team,
                project=event.project,
                service=event.service,
                environment=event.environment,
                estimated_monthly_waste=round(event.monthly_cost * 0.1, 2),
                confidence=0.7,
                severity=Severity.LOW,
                recommended_action="Create an ownership tagging ticket and route it to the platform team.",
                reversible=True,
                requires_approval=False,
                evidence={"missing_fields": missing, "monthly_cost": event.monthly_cost},
            )
        ]
