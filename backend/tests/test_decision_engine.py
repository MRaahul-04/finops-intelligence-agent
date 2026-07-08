from app.actions.decision_engine import ActionDecisionEngine
from app.core.config import Settings
from app.models.findings import Finding, Severity
from app.scoring.impact_scorer import DeterministicImpactScorer


def test_production_idle_resource_requires_hitl():
    settings = Settings(action_auto_enabled=True, hitl_monthly_waste_threshold=5000)
    engine = ActionDecisionEngine(settings)
    scorer = DeterministicImpactScorer()
    finding = Finding(
        event_id="evt-1",
        agent_name="cloud_cost_agent",
        finding_type="idle_compute_resource",
        title="Idle prod resource",
        description="Idle prod resource",
        resource_id="ec2-prod",
        environment="production",
        estimated_monthly_waste=1200,
        confidence=0.9,
        severity=Severity.HIGH,
        recommended_action="Stop",
        requires_approval=True,
    )

    decision = engine.decide(finding, scorer.score(finding))

    assert decision.action_type == "human_in_the_loop"
