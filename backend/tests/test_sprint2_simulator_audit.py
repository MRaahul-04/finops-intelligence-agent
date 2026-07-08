def test_simulator_scenario_run_creates_findings_and_audit(client):
    scenarios_response = client.get("/api/v1/simulator/scenarios")
    assert scenarios_response.status_code == 200
    scenarios = scenarios_response.json()
    assert any(item["scenario_id"] == "cloud-post-deploy-cost-spike" for item in scenarios)

    run_response = client.post(
        "/api/v1/simulator/run",
        json={"scenario_id": "cloud-post-deploy-cost-spike", "reset_before_run": True, "actor": "tester@example.com"},
    )
    assert run_response.status_code == 200
    body = run_response.json()
    assert body["status"] == "completed"
    assert body["events_count"] == 1
    assert body["findings_count"] >= 1
    assert body["roi"]["estimated_monthly_savings"] > 0

    audit_response = client.get("/api/v1/audit/events")
    assert audit_response.status_code == 200
    audit_body = audit_response.json()
    event_types = [event["event_type"] for event in audit_body["events"]]
    assert "scenario_run_completed" in event_types
    assert "finding_created" in event_types
    assert audit_body["summary"]["total_events"] >= 3


def test_approval_and_rejection_are_audited(client):
    run_response = client.post(
        "/api/v1/simulator/run",
        json={"scenario_id": "full-enterprise-cost-war-room", "reset_before_run": True, "actor": "tester@example.com"},
    )
    assert run_response.status_code == 200

    findings = client.get("/api/v1/findings").json()
    assert len(findings) >= 2

    first_id = findings[0]["finding"]["finding_id"]
    second_id = findings[1]["finding"]["finding_id"]

    approve_response = client.post(
        f"/api/v1/findings/{first_id}/approve",
        json={"approver": "finops.lead@example.com", "comment": "Sprint 2 audit test"},
    )
    assert approve_response.status_code == 200

    reject_response = client.post(
        f"/api/v1/findings/{second_id}/reject",
        json={"rejected_by": "platform.owner@example.com", "reason": "Sprint 2 audit rejection test"},
    )
    assert reject_response.status_code == 200

    audit_events = client.get("/api/v1/audit/events?limit=200").json()["events"]
    event_types = [event["event_type"] for event in audit_events]
    assert "finding_approved" in event_types
    assert "remediation_simulated" in event_types
    assert "finding_rejected" in event_types
