def test_ingest_event_creates_finding_and_roi(client):
    payload = {
        "event_id": "evt-api-1",
        "event_type": "cloud_resource_created",
        "source": "terraform",
        "domain": "cloud",
        "resource_id": "ec2-dev-idle",
        "service": "EC2",
        "environment": "development",
        "team": "Platform",
        "project": "Internal Tools",
        "monthly_cost": 900,
        "cpu_utilization": 2.0,
        "memory_utilization": 18.0,
        "timestamp": "2026-06-08T10:30:00Z",
    }

    response = client.post("/api/v1/events", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "processed"
    assert body["findings_count"] >= 1

    roi = client.get("/api/v1/metrics/roi")
    assert roi.status_code == 200
    assert roi.json()["estimated_monthly_savings"] >= 900


def test_findings_list(client):
    response = client.get("/api/v1/findings")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_finding_insight_returns_decision_packet(client):
    payload = {
        "event_id": "evt-api-insight-1",
        "event_type": "cloud_resource_created",
        "source": "terraform",
        "domain": "cloud",
        "resource_id": "ec2-dev-insight",
        "service": "EC2",
        "environment": "development",
        "team": "Platform",
        "project": "Internal Tools",
        "monthly_cost": 1200,
        "cpu_utilization": 3.0,
        "memory_utilization": 19.0,
        "timestamp": "2026-06-08T10:30:00Z",
    }

    ingest = client.post("/api/v1/events", json=payload)
    assert ingest.status_code == 200
    finding_id = ingest.json()["findings"][0]["finding"]["finding_id"]

    response = client.get(f"/api/v1/findings/{finding_id}/insight")
    assert response.status_code == 200
    body = response.json()
    assert body["finding_id"] == finding_id
    assert "summary" in body
    assert "flaw_signals" in body
    assert "recommended_next_actions" in body
    assert "record" in body
