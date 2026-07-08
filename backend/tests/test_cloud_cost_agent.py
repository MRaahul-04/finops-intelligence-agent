from app.agents.cloud_cost_agent import CloudCostAgent
from app.models.events import CostEvent


def test_cloud_agent_detects_idle_ec2():
    agent = CloudCostAgent()
    event = CostEvent(
        event_id="evt-test-1",
        event_type="cloud_resource_created",
        source="terraform",
        domain="cloud",
        resource_id="ec2-test",
        service="EC2",
        environment="development",
        monthly_cost=800,
        cpu_utilization=2.5,
        memory_utilization=15,
    )

    findings = agent.analyze(event)

    assert len(findings) >= 1
    assert findings[0].finding_type == "idle_compute_resource"
    assert findings[0].estimated_monthly_waste == 800
