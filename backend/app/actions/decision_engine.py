from app.core.config import Settings
from app.models.actions import ActionDecision, ActionStatus, ActionType
from app.models.findings import Finding
from app.policies.engine import PolicyEngine
from app.scoring.impact_scorer import ImpactAssessment


class ActionDecisionEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.policy_engine = PolicyEngine(settings)

    def decide(self, finding: Finding, impact: ImpactAssessment) -> ActionDecision:
        risk_notes: list[str] = []

        if finding.environment == "production":
            risk_notes.append("Production resource requires owner-aware workflow.")
        if finding.requires_approval:
            risk_notes.append("Finding explicitly requires approval.")
        if not finding.reversible:
            risk_notes.append("Recommended action is not safely reversible.")
        if finding.estimated_monthly_waste >= self.settings.hitl_monthly_waste_threshold:
            risk_notes.append("Monthly waste exceeds HITL financial threshold.")
        if finding.confidence < 0.75:
            risk_notes.append("Confidence is below autonomous remediation threshold.")

        if self._requires_hitl(finding, impact):
            decision = ActionDecision(
                finding_id=finding.finding_id,
                action_type=ActionType.HUMAN_IN_THE_LOOP,
                status=ActionStatus.PROPOSED,
                reason="High financial, operational, or governance risk requires approval.",
                next_step="Create approval request for FinOps owner and service owner.",
                remediation_command=self._remediation_command(finding),
                risk_notes=risk_notes,
                metadata={"impact_score": impact.impact_score, "priority": impact.priority},
            )
            return self.policy_engine.enforce(finding, impact, decision).decision

        if self._can_auto_remediate(finding, impact):
            decision = ActionDecision(
                finding_id=finding.finding_id,
                action_type=ActionType.AUTONOMOUS,
                status=ActionStatus.PROPOSED,
                reason="Low-risk reversible optimization is eligible for simulated autonomous remediation.",
                next_step="Queue simulated remediation command and audit the result.",
                remediation_command=self._remediation_command(finding),
                risk_notes=risk_notes,
                metadata={"impact_score": impact.impact_score, "priority": impact.priority},
            )
            return self.policy_engine.enforce(finding, impact, decision).decision

        decision = ActionDecision(
            finding_id=finding.finding_id,
            action_type=ActionType.SOFT_ESCALATION,
            status=ActionStatus.PROPOSED,
            reason="Finding is material but should be reviewed before action.",
            next_step="Send recommendation to responsible team via ticket, Slack, or Teams.",
            remediation_command=self._remediation_command(finding),
            risk_notes=risk_notes,
            metadata={"impact_score": impact.impact_score, "priority": impact.priority},
        )
        return self.policy_engine.enforce(finding, impact, decision).decision

    def _requires_hitl(self, finding: Finding, impact: ImpactAssessment) -> bool:
        if impact.impact_score >= 85:
            return True
        if finding.estimated_monthly_waste >= self.settings.hitl_monthly_waste_threshold:
            return True
        if finding.requires_approval and finding.environment == "production":
            return True
        if not finding.reversible:
            return True
        return False

    def _can_auto_remediate(self, finding: Finding, impact: ImpactAssessment) -> bool:
        if not self.settings.action_auto_enabled:
            return False
        if finding.estimated_monthly_waste > self.settings.auto_remediate_max_monthly_waste:
            return False
        if impact.impact_score > 55:
            return False
        if finding.environment == "production":
            return False
        if finding.confidence < 0.85:
            return False
        return finding.reversible

    @staticmethod
    def _remediation_command(finding: Finding) -> str | None:
        if finding.finding_type == "idle_compute_resource":
            return f"simulate:stop_resource:{finding.resource_id}"
        if finding.finding_type == "overprovisioned_compute_resource":
            return f"simulate:right_size_resource:{finding.resource_id}"
        if finding.finding_type in {"unused_saas_seats", "inactive_license_assignment"}:
            return f"simulate:reclaim_license:{finding.resource_id}"
        if finding.finding_type == "missing_ownership_tags":
            return f"simulate:create_tagging_ticket:{finding.resource_id}"
        if finding.finding_type.startswith("vendor") or finding.finding_type.startswith("unclaimed"):
            return f"simulate:create_vendor_dispute:{finding.resource_id}"
        if finding.finding_type.startswith("bench") or finding.finding_type.startswith("low_billable"):
            return f"simulate:create_staffing_review:{finding.resource_id}"
        return None
