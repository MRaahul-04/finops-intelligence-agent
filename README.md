# FinOps Intelligence Agent

A demo-ready agentic FinOps Intelligence Agent for enterprise IT operations.

The system ingests simulated enterprise cost events, routes them through specialist agents, scores financial/business impact, stores findings, records an audit trail, and decides whether to remediate automatically, escalate softly, or require human approval.

## Sprint status

- Sprint 1: Operational backend baseline verified.
- Sprint 2: Advanced frontend dashboard, enterprise scenario simulator, and stronger audit trail added.

## What Sprint 2 includes

### Backend

- FastAPI backend with versioned routes.
- Multi-agent orchestration with a LangGraph-compatible workflow and deterministic fallback.
- Specialist agents:
  - Cloud Cost Agent
  - License Optimization Agent
  - Workforce Utilization Agent
  - Vendor Contract Agent
- Persistent SQLite repository for events, findings, decisions, remediation results, and audit events.
- Enterprise scenario simulator.
- Audit control plane API.
- Optional ChromaDB memory layer.
- Optional OpenAI LLM impact scoring with deterministic fallback.
- Optional Redis Queue integration for async processing.
- Safe simulated remediation engine.
- ROI metrics endpoint.
- Docker and Docker Compose setup.
- Pytest coverage for Sprint 1 and Sprint 2 flows.

### Frontend

- Next.js App Router dashboard.
- Tailwind CSS v4 design system.
- Radix accessible primitives.
- TanStack Query API synchronization.
- Recharts ROI and savings visualization.
- Motion animations.
- Advanced command-center UI:
  - executive hero
  - ROI cards
  - scenario simulator
  - findings table
  - approval/rejection dialog
  - savings signal chart
  - audit trail panel

All frontend dependencies are declared in `frontend/package.json`. All backend Python dependencies are declared in `backend/requirements.txt`.

## Architecture

```text
Enterprise Scenario Simulator / API Events
        |
        v
FastAPI /api/v1/events or /api/v1/simulator/run
        |
        v
Orchestrator Service
        |
        +--> Cloud Cost Agent
        +--> License Optimization Agent
        +--> Workforce Utilization Agent
        +--> Vendor Contract Agent
        |
        v
Deduplication + Impact Scoring
        |
        v
Action Decision Engine
        |
        +--> Autonomous simulated remediation
        +--> Soft escalation recommendation
        +--> Human-in-the-loop approval
        |
        v
SQLite Findings DB + Audit Events + Optional Memory
        |
        v
Next.js Command Center Dashboard
```

## Quick start: backend

Use Python 3.12 locally to match the Docker runtime in `backend/Dockerfile`.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/healthz
http://localhost:8000/readyz
```

## Quick start: frontend

Open a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

## Quick start: Docker Compose

```powershell
Copy-Item .env.example .env
npm --prefix frontend install
# Docker build will also install frontend packages, npm install above is optional for local dev only.
docker compose up --build
```

Services:

```text
Backend API: http://localhost:8000
Frontend UI: http://localhost:3000
Redis:       localhost:6379
```

## Verification

Backend Sprint 1 gate:

```powershell
python .\scripts\verify_operational.py
```

Sprint 2 gate:

```powershell
python .\scripts\verify_sprint2.py
```

Expected:

```text
Sprint 2 verification OK
Dashboard, simulator, and audit APIs are ready for local UI verification.
```

Frontend install/build gate:

```powershell
cd frontend
npm install
npm run typecheck
npm run build
```

## Core endpoints

```text
GET  /healthz
GET  /readyz
POST /api/v1/events
POST /api/v1/events/bulk
GET  /api/v1/findings
GET  /api/v1/findings/{finding_id}
GET  /api/v1/findings/{finding_id}/insight
POST /api/v1/findings/{finding_id}/approve
POST /api/v1/findings/{finding_id}/reject
GET  /api/v1/metrics/roi
GET  /api/v1/policies
GET  /api/v1/simulator/scenarios
POST /api/v1/simulator/run
POST /api/v1/simulator/reset
GET  /api/v1/audit/events
GET  /api/v1/audit/summary
```

## Hackathon packaging cleanup

Before sharing a ZIP or demo bundle, remove generated runtime files:

```powershell
python .\scripts\cleanup_workspace.py --dry-run
python .\scripts\cleanup_workspace.py --apply
python .\scripts\check_package_hygiene.py
```

`/api/v1/findings/{finding_id}/insight` now returns a full decision packet:
- finding + latest action decision
- flaw/risk signals and next-action checklist
- related memory context (when enabled)
- finding-specific audit evidence

## Demo flow

1. Start backend.
2. Start frontend.
3. Open the dashboard at `http://localhost:3000`.
4. Run `Enterprise Cost War Room` from the simulator.
5. Review ROI cards and savings chart.
6. Open a finding from the findings table.
7. Approve one finding and reject another.
8. Show the audit trail proving every event and decision was recorded.

## Free deployment for hackathon

Use the Render Blueprint path documented in:

- `docs/DEPLOY_RENDER_FREE.md`

The repository includes a root `render.yaml` that deploys both backend and frontend as free Render web services and provides a public shareable URL for demos.

## Environment variables

All backend variables use the `FINOPS_` prefix.

| Variable | Default | Purpose |
|---|---:|---|
| `FINOPS_ENVIRONMENT` | `local` | App environment label. |
| `FINOPS_LOG_LEVEL` | `INFO` | Logging level. |
| `FINOPS_DATABASE_PATH` | `./data/finops.db` | SQLite DB file. |
| `FINOPS_DATA_DIR` | `./app/data` | Simulated policies, contracts, and scenarios. |
| `FINOPS_ENABLE_CHROMA` | `false` | Enable Chroma memory if installed. |
| `FINOPS_ENABLE_OPENAI_SCORING` | `false` | Enable LLM-assisted impact scoring. |
| `FINOPS_OPENAI_API_KEY` | empty | OpenAI API key. |
| `FINOPS_ENABLE_REDIS_QUEUE` | `false` | Enable queue mode. |
| `FINOPS_ACTION_AUTO_ENABLED` | `false` | Allows simulated autonomous remediation. Keep false until governance is approved. |
| `FINOPS_REQUIRE_API_KEY` | `false` | Enables API key check for protected endpoints. |
| `FINOPS_API_KEY` | empty | API key value when enabled. |

Frontend:

```env
NEXT_PUBLIC_API_BASE_URL=/finops-api
FINOPS_BACKEND_URL=http://localhost:8000
```

Recommended pattern:
- Keep `NEXT_PUBLIC_API_BASE_URL=/finops-api` for local, Docker, and Render.
- Set `FINOPS_BACKEND_URL` per environment:
  - local dev: `http://localhost:8000`
  - Docker Compose: `http://api:8000`
  - Render: backend service `RENDER_EXTERNAL_URL`

## Safety defaults

Sprint 2 still does not call real cloud provider APIs, SaaS APIs, HR systems, or vendor systems. Remediation is simulated and auditable by design. Production integrations should be added only after policy controls, approval thresholds, audit logs, and rollback playbooks are implemented.
