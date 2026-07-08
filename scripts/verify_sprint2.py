"""Sprint 2 verification gate.

Validates backend simulator/audit additions and checks the advanced frontend
manifest without requiring npm install. Run from the project root:
    python scripts/verify_sprint2.py
"""

from __future__ import annotations

import json
import logging
import os
import warnings
import shutil
import subprocess
import sys
from pathlib import Path


warnings.filterwarnings(
    "ignore",
    message=r"Using `httpx` with `starlette\.testclient` is deprecated.*",
)
logging.getLogger("httpx").setLevel(logging.WARNING)

REQUIRED_FRONTEND_DEPENDENCIES = {
    "next",
    "react",
    "react-dom",
    "@tanstack/react-query",
    "recharts",
    "motion",
    "lucide-react",
    "@radix-ui/react-dialog",
    "@radix-ui/react-select",
    "@radix-ui/react-tabs",
    "next-themes",
    "sonner",
    "zustand",
    "tailwind-merge",
    "class-variance-authority",
}


def project_root() -> Path:
    current = Path.cwd().resolve()
    if (current / "backend" / "app").exists():
        return current
    if current.name == "backend" and (current / "app").exists():
        return current.parent
    return Path(__file__).resolve().parents[1]


def run(command: list[str], cwd: Path) -> None:
    print(f"$ {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def verify_frontend_manifest(root: Path) -> None:
    package_path = root / "frontend" / "package.json"
    if not package_path.exists():
        raise SystemExit("frontend/package.json is missing")
    package = json.loads(package_path.read_text(encoding="utf-8"))
    deps = set(package.get("dependencies", {}))
    missing = sorted(REQUIRED_FRONTEND_DEPENDENCIES - deps)
    if missing:
        raise SystemExit(f"frontend/package.json is missing dependencies: {', '.join(missing)}")

    required_files = [
        "frontend/app/page.tsx",
        "frontend/app/layout.tsx",
        "frontend/app/globals.css",
        "frontend/components/dashboard/finops-command-center.tsx",
        "frontend/components/dashboard/scenario-simulator.tsx",
        "frontend/components/dashboard/audit-trail.tsx",
        "frontend/lib/api.ts",
    ]
    missing_files = [path for path in required_files if not (root / path).exists()]
    if missing_files:
        raise SystemExit(f"Sprint 2 frontend files missing: {', '.join(missing_files)}")
    print("Frontend manifest OK")


def verify_backend_api(root: Path) -> None:
    backend = root / "backend"
    verify_root = root / ".tmp" / "finops_sprint2_verify"
    if verify_root.exists():
        shutil.rmtree(verify_root)
    verify_root.mkdir(parents=True, exist_ok=True)

    os.environ["FINOPS_DATABASE_PATH"] = str(verify_root / "sprint2.db")
    os.environ["FINOPS_ENABLE_CHROMA"] = "false"
    os.environ["FINOPS_ENABLE_OPENAI_SCORING"] = "false"
    os.environ["FINOPS_ENABLE_REDIS_QUEUE"] = "false"
    os.environ["FINOPS_DATA_DIR"] = str(backend / "app" / "data")
    os.environ["FINOPS_LOG_LEVEL"] = "WARNING"

    sys.path.insert(0, str(backend))
    from fastapi.testclient import TestClient
    from app.core.config import get_settings
    from app.main import create_app

    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        scenarios = client.get("/api/v1/simulator/scenarios")
        assert scenarios.status_code == 200, scenarios.text
        assert scenarios.json(), "Expected at least one simulator scenario"

        run_response = client.post(
            "/api/v1/simulator/run",
            json={"scenario_id": "full-enterprise-cost-war-room", "reset_before_run": True, "actor": "verify.sprint2@example.com"},
        )
        assert run_response.status_code == 200, run_response.text
        body = run_response.json()
        assert body["findings_count"] >= 6, body
        assert body["roi"]["estimated_monthly_savings"] > 0, body

        audit = client.get("/api/v1/audit/events?limit=200")
        assert audit.status_code == 200, audit.text
        event_types = [item["event_type"] for item in audit.json()["events"]]
        assert "scenario_run_completed" in event_types, event_types
        assert "finding_created" in event_types, event_types

    print("Sprint 2 backend API OK")


def main() -> None:
    root = project_root()
    backend = root / "backend"

    os.environ.setdefault("FINOPS_ENABLE_CHROMA", "false")
    os.environ.setdefault("FINOPS_ENABLE_OPENAI_SCORING", "false")
    os.environ.setdefault("FINOPS_ENABLE_REDIS_QUEUE", "false")
    os.environ.setdefault("FINOPS_DATA_DIR", str(backend / "app" / "data"))
    os.environ.setdefault("FINOPS_LOG_LEVEL", "WARNING")

    verify_frontend_manifest(root)
    run([sys.executable, "-m", "compileall", "-q", "app", "tests"], cwd=backend)
    run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=backend)
    verify_backend_api(root)

    print("Sprint 2 verification OK")
    print("Dashboard, simulator, and audit APIs are ready for local UI verification.")


if __name__ == "__main__":
    main()
