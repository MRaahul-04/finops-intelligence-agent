"""Sprint 1 verification smoke test.

Runs without external systems. It exercises health checks, bulk event ingestion,
finding retrieval, HITL approval, and ROI metrics using the FastAPI TestClient.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sys
import warnings
from pathlib import Path

# Keep smoke-test output focused on Sprint 1 verification results.
warnings.filterwarnings(
    "ignore",
    message=r"Using `httpx` with `starlette\.testclient` is deprecated.*",
)

os.environ["FINOPS_LOG_LEVEL"] = os.getenv("FINOPS_VERIFY_LOG_LEVEL", "WARNING")
logging.getLogger("httpx").setLevel(logging.WARNING)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))
os.chdir(BACKEND_ROOT)

# Keep verification isolated and deterministic.
default_verify_root = PROJECT_ROOT / ".tmp" / "finops_sprint1_verify"
VERIFY_ROOT = Path(os.getenv("FINOPS_VERIFY_ROOT", str(default_verify_root))).expanduser()
if VERIFY_ROOT.exists():
    shutil.rmtree(VERIFY_ROOT)
VERIFY_ROOT.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("FINOPS_DATABASE_PATH", str(VERIFY_ROOT / "finops.db"))
os.environ.setdefault("FINOPS_CHROMA_PATH", str(VERIFY_ROOT / "chroma"))
os.environ.setdefault("FINOPS_ENABLE_CHROMA", "false")
os.environ.setdefault("FINOPS_ENABLE_OPENAI_SCORING", "false")
os.environ.setdefault("FINOPS_ENABLE_REDIS_QUEUE", "false")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main() -> None:
    events_path = Path("app/data/simulated_events.json")
    events = json.loads(events_path.read_text(encoding="utf-8"))

    with TestClient(app) as client:
        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        assert health.json()["status"] == "ok"

        readiness = client.get("/readyz")
        assert readiness.status_code == 200, readiness.text
        assert readiness.json()["status"] == "ready"

        bulk = client.post("/api/v1/events/bulk", json=events)
        assert bulk.status_code == 200, bulk.text
        bulk_body = bulk.json()
        assert bulk_body["status"] == "processed"
        assert bulk_body["events_count"] == len(events)
        assert bulk_body["findings_count"] >= len(events)

        findings = client.get("/api/v1/findings")
        assert findings.status_code == 200, findings.text
        findings_body = findings.json()
        assert len(findings_body) == bulk_body["findings_count"]

        first_finding_id = findings_body[0]["finding"]["finding_id"]
        detail = client.get(f"/api/v1/findings/{first_finding_id}")
        assert detail.status_code == 200, detail.text
        assert detail.json()["finding"]["finding_id"] == first_finding_id

        approval = client.post(
            f"/api/v1/findings/{first_finding_id}/approve",
            json={"approver": "finops.lead@example.com", "comment": "Sprint 1 verification approval"},
        )
        assert approval.status_code == 200, approval.text
        assert approval.json()["status"] in {"simulated", "executed"}

        roi = client.get("/api/v1/metrics/roi")
        assert roi.status_code == 200, roi.text
        roi_body = roi.json()
        assert roi_body["findings_count"] == bulk_body["findings_count"]
        assert roi_body["estimated_monthly_savings"] > 0

    print("Sprint 1 verification OK")
    print(f"events_processed={bulk_body['events_count']}")
    print(f"findings_generated={bulk_body['findings_count']}")
    print(f"estimated_monthly_savings={roi_body['estimated_monthly_savings']}")
    print(f"estimated_annual_savings={roi_body['estimated_annual_savings']}")


if __name__ == "__main__":
    main()
