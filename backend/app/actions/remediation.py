from app.models.actions import ActionDecision, ActionStatus, ActionType, RemediationResult
from app.models.findings import FindingRecord, FindingStatus


class RemediationEngine:
    """Safe Sprint 1 remediation engine.

    No real external system changes happen here. The engine simulates execution
    and returns an auditable result so the workflow can be demoed end-to-end.
    """

    def execute(self, record: FindingRecord, decision: ActionDecision) -> RemediationResult:
        if decision.action_type == ActionType.HUMAN_IN_THE_LOOP and decision.status != ActionStatus.APPROVED:
            return RemediationResult(
                action_id=decision.action_id,
                finding_id=decision.finding_id,
                status=ActionStatus.PROPOSED,
                message="HITL action is waiting for approval.",
                simulated=True,
                metadata={"finding_status": record.finding.status.value},
            )

        if not decision.remediation_command:
            return RemediationResult(
                action_id=decision.action_id,
                finding_id=decision.finding_id,
                status=ActionStatus.SIMULATED,
                message="No remediation command was generated; recorded recommendation only.",
                simulated=True,
                metadata={"finding_status": FindingStatus.OPEN.value},
            )

        return RemediationResult(
            action_id=decision.action_id,
            finding_id=decision.finding_id,
            status=ActionStatus.SIMULATED,
            message=f"Simulated remediation command executed: {decision.remediation_command}",
            simulated=True,
            metadata={
                "estimated_monthly_savings": record.finding.estimated_monthly_waste,
                "finding_type": record.finding.finding_type,
            },
        )
