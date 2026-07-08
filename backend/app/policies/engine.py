from dataclasses import dataclass

from app.core.config import Settings
from app.models.actions import ActionDecision, ActionType
from app.models.findings import Finding
from app.scoring.impact_scorer import ImpactAssessment


@dataclass
class PolicyCheckResult:
    rule_id: str
    outcome: str
    message: str


@dataclass
class PolicyEnforcementResult:
    decision: ActionDecision
    checks: list[PolicyCheckResult]
    adjusted: bool


class PolicyEngine:
    """Local policy-as-code guardrails for no-auth hackathon demos."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def enforce(self, finding: Finding, impact: ImpactAssessment, decision: ActionDecision) -> PolicyEnforcementResult:
        checks: list[PolicyCheckResult] = []
        adjusted = False

        if self.settings.policy_never_auto_in_prod and finding.environment == "production":
            outcome = "deny" if decision.action_type == ActionType.AUTONOMOUS else "pass"
            checks.append(
                PolicyCheckResult(
                    rule_id="never_auto_in_production",
                    outcome=outcome,
                    message="Production findings cannot be auto-remediated without explicit approval.",
                )
            )
            if outcome == "deny":
                decision.action_type = ActionType.HUMAN_IN_THE_LOOP
                decision.reason = "Policy guardrail escalated action to human approval for production."
                decision.next_step = "Route finding to FinOps approver and service owner."
                decision.risk_notes.append("Policy guardrail: never_auto_in_production")
                adjusted = True

        if self.settings.policy_block_non_reversible_auto and not finding.reversible:
            outcome = "deny" if decision.action_type == ActionType.AUTONOMOUS else "pass"
            checks.append(
                PolicyCheckResult(
                    rule_id="block_non_reversible_auto",
                    outcome=outcome,
                    message="Non-reversible changes are blocked from autonomous execution.",
                )
            )
            if outcome == "deny":
                decision.action_type = ActionType.HUMAN_IN_THE_LOOP
                decision.reason = "Policy guardrail escalated non-reversible action to approval."
                decision.next_step = "Request human approval and validate rollback strategy."
                decision.risk_notes.append("Policy guardrail: block_non_reversible_auto")
                adjusted = True

        if finding.estimated_monthly_waste >= self.settings.hitl_monthly_waste_threshold:
            checks.append(
                PolicyCheckResult(
                    rule_id="high_financial_exposure_requires_hitl",
                    outcome="pass" if decision.action_type != ActionType.AUTONOMOUS else "deny",
                    message="High monthly exposure requires a human checkpoint.",
                )
            )
            if decision.action_type == ActionType.AUTONOMOUS:
                decision.action_type = ActionType.HUMAN_IN_THE_LOOP
                decision.reason = "Policy guardrail escalated high-exposure finding to HITL."
                decision.next_step = "Escalate to FinOps lead for approval."
                decision.risk_notes.append("Policy guardrail: high_financial_exposure_requires_hitl")
                adjusted = True

        decision.metadata["policy_checks"] = [
            {"rule_id": check.rule_id, "outcome": check.outcome, "message": check.message}
            for check in checks
        ]
        decision.metadata["policy_adjusted"] = adjusted
        decision.metadata["impact_score"] = impact.impact_score
        return PolicyEnforcementResult(decision=decision, checks=checks, adjusted=adjusted)
