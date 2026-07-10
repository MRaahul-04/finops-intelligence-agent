# FinOps Intelligence Agent

> 🚀 Demo-ready agentic FinOps platform for enterprise IT cost intelligence, decisioning, and auditable remediation.

[![OpenAI API](https://img.shields.io/badge/OpenAI-gpt--4.1-412991?style=for-the-badge&logo=openai&logoColor=white)](https://platform.openai.com/docs)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestrated_Agents-1C3A5F?style=for-the-badge)](https://www.langchain.com/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-149ECA?style=for-the-badge&logo=react&logoColor=white)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-v4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![TanStack Query](https://img.shields.io/badge/TanStack_Query-v5-FF4154?style=for-the-badge)](https://tanstack.com/query/latest)
[![Recharts](https://img.shields.io/badge/Recharts-v3-8884D8?style=for-the-badge)](https://recharts.org/)
[![Redis](https://img.shields.io/badge/Redis-Queue-D82C20?style=for-the-badge&logo=redis&logoColor=white)](https://redis.io/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Memory_Layer-5A4FCF?style=for-the-badge)](https://www.trychroma.com/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![Deploy on Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](./docs/DEPLOY_RENDER_FREE.md)

---

## ✨ At a Glance

- 🧠 **Multi-agent FinOps intelligence** across cloud, licenses, workforce, and vendor contracts
- ⚖️ **Governed actioning** with simulated autonomous, soft-escalation, and human-in-the-loop flows
- 🧾 **Strong auditability** for scenario runs, findings, approvals, rejections, and remediation outcomes
- 📊 **Executive-ready command center** with ROI cards, savings trends, simulator, and insight drill-downs

---

## 🟢 Live Workflow (Rendered on GitHub)

```mermaid
%%{init: {
  "theme": "dark",
  "themeVariables": {
    "primaryColor": "#1f2937",
    "primaryBorderColor": "#0ea5e9",
    "lineColor": "#e5e7eb",
    "actorBorder": "#0ea5e9",
    "actorBkg": "#1f2937",
    "actorTextColor": "#e5e7eb"
  },
  "themeCSS": ".messageLine0,.messageLine1{stroke-dasharray:7 5;animation:seqDash 14s linear infinite;} .actor{cursor:pointer;} @keyframes seqDash{to{stroke-dashoffset:-1000;}}"
}}%%
sequenceDiagram
    autonumber
    participant Sim as 🎯 Scenario Simulator
    participant API as ⚡ FastAPI
    participant Orch as 🧠 Orchestrator (LangGraph-compatible)
    participant Agents as 🤖 Specialist Agents
    participant DB as 🗄️ SQLite + Audit Log
    participant UI as 🖥️ Next.js Command Center

    link Sim: "Scenario configs" @ "./backend/app/data/enterprise_scenarios.json"
    link API: "FastAPI app" @ "./backend/app/main.py"
    link Orch: "Orchestrator service" @ "./backend/app/orchestrator/service.py"
    link Agents: "Specialist agents" @ "./backend/app/agents"
    link DB: "SQLite repository" @ "./backend/app/db/sqlite.py"
    link UI: "Command center component" @ "./frontend/components/dashboard/finops-command-center.tsx"

    Sim->>API: POST /api/v1/simulator/run
    API->>Orch: dispatch events
    Orch->>Agents: parallel domain analysis
    Agents-->>Orch: findings + impact signals
    Orch->>DB: save findings + action decisions
    Orch->>DB: append audit events
    UI->>API: GET findings/roi/audit
    API-->>UI: updated cards, tables, timeline
```

---

## 🧬 Living Architecture

```mermaid
%%{init: {
  "theme": "dark",
  "themeVariables": {
    "primaryColor": "#1f2937",
    "primaryBorderColor": "#0ea5e9",
    "lineColor": "#0ea5e9"
  },
  "themeCSS": ".flowchart-link,.edgePath path{stroke-dasharray:8 6;animation:archDash 16s linear infinite;} .node rect{transition:all .25s ease;cursor:pointer;} .node:hover rect{stroke:#46E3B7;stroke-width:2px;} @keyframes archDash{to{stroke-dashoffset:-1000;}}"
}}%%
flowchart LR
    A["📥 Enterprise Events<br/>/ Simulator Scenarios"] e1@--> B["⚡ FastAPI APIs"]
    B e2@--> C["🧠 Orchestrator Service"]
    C e3@--> D1["☁️ Cloud Cost Agent"]
    C e4@--> D2["🪪 License Optimization Agent"]
    C e5@--> D3["👥 Workforce Utilization Agent"]
    C e6@--> D4["📑 Vendor Contract Agent"]
    D1 e7@--> E["📈 Impact Scoring + Policy Decision Engine"]
    D2 e8@--> E
    D3 e9@--> E
    D4 e10@--> E
    E e11@--> F["🗄️ SQLite Findings + Actions + ROI"]
    E e12@--> G["🧾 Audit Trail"]
    E e13@--> H["🧠 Optional Memory (ChromaDB)"]
    F e14@--> I["🖥️ Next.js FinOps Command Center"]
    G e15@--> I
    H e16@--> I

    e1@{ animation: fast }
    e2@{ animation: fast }
    e3@{ animation: slow }
    e4@{ animation: slow }
    e5@{ animation: slow }
    e6@{ animation: slow }
    e7@{ animation: fast }
    e8@{ animation: fast }
    e9@{ animation: fast }
    e10@{ animation: fast }
    e11@{ animation: slow }
    e12@{ animation: slow }
    e13@{ animation: slow }
    e14@{ animation: fast }
    e15@{ animation: fast }
    e16@{ animation: fast }

    click A "./backend/app/api/routes/events.py" "Events route"
    click B "./backend/app/main.py" "FastAPI entrypoint"
    click C "./backend/app/orchestrator/service.py" "Orchestrator service"
    click D1 "./backend/app/agents/cloud_cost_agent.py" "Cloud cost agent"
    click D2 "./backend/app/agents/license_optimization_agent.py" "License optimization agent"
    click D3 "./backend/app/agents/workforce_utilization_agent.py" "Workforce utilization agent"
    click D4 "./backend/app/agents/vendor_contract_agent.py" "Vendor contract agent"
    click E "./backend/app/actions/decision_engine.py" "Decision engine"
    click F "./backend/app/db/sqlite.py" "SQLite persistence layer"
    click G "./backend/app/audit/audit_logger.py" "Audit logger"
    click H "./backend/app/memory/memory_service.py" "Memory service"
    click I "./frontend/components/dashboard/finops-command-center.tsx" "Frontend command center"
```

---

## 🔄 Finding Lifecycle (State View)

```mermaid
%%{init: {
  "theme": "dark",
  "themeCSS": ".transition{stroke-dasharray:7 5;animation:lifeDash 10s linear infinite;} .state rect{cursor:pointer;} @keyframes lifeDash{to{stroke-dashoffset:-1000;}}"
}}%%
stateDiagram-v2
    [*] --> Open
    Open --> Approved: Approve
    Open --> Rejected: Reject
    Approved --> Remediated: Simulated remediation success
    Rejected --> [*]
    Remediated --> [*]
```

State links:
- Open: [`POST /api/v1/simulator/run`](./backend/app/api/routes/simulator.py)
- Approved/Rejected: [`POST /api/v1/findings/{finding_id}/approve|reject`](./backend/app/api/routes/findings.py)
- Remediated + Audit Closure: [`Audit events`](./backend/app/api/routes/audit.py)

---

## ✅ Delivery status

- Operational backend baseline is verified end-to-end.
- Advanced command center, enterprise scenario simulator, and auditable decision workflow are integrated.

---

## 🧩 Project structure and capabilities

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
- Pytest coverage for core and advanced platform workflows.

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

---

## 🏗️ Architecture (Text Reference)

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

---

## ⚙️ Quick start: backend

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

---

## 🖥️ Quick start: frontend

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

---

## 🐳 Quick start: Docker Compose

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

---

## ✅ Verification

Core backend verification gate:

```powershell
python .\scripts\verify_operational.py
```

Full platform verification gate:

```powershell
python .\scripts\verify_sprint2.py
```

Expected success output:

```text
Platform verification OK
Dashboard, simulator, and audit APIs are ready for local UI verification.
```

Frontend install/build gate:

```powershell
cd frontend
npm install
npm run typecheck
npm run build
```

---

## 🧭 Core endpoints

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

---

## 🧹 Hackathon packaging cleanup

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

---

## 🎬 Demo flow

1. Start backend.
2. Start frontend.
3. Open the dashboard at `http://localhost:3000`.
4. Run `Enterprise Cost War Room` from the simulator.
5. Review ROI cards and savings chart.
6. Open a finding from the findings table.
7. Approve one finding and reject another.
8. Show the audit trail proving every event and decision was recorded.

---

## 🏆 Hackathon-ready narrative

- Problem: Enterprise teams lose money across cloud, SaaS licenses, workforce utilization, and vendor contracts.
- Intelligence: Specialist agents detect waste, score impact, and rank actions by business value.
- Governance: Every recommendation is tracked with approval/rejection controls and audit evidence.
- Outcome: Judges can see measurable savings potential, explainability, and safe operational controls in one flow.

---

## ☁️ Free deployment for hackathon (**Use this to access Deployed Agentic App**)

Use the Render Blueprint path documented in:

- `docs/DEPLOY_RENDER_FREE.md`

The repository includes a root `render.yaml` that deploys both backend and frontend as free Render web services and provides a public shareable URL for demos.

### Render cold-start wake-up sequence (free tier)

If services have spun down due to inactivity, wake them in this order:

1. Open backend health endpoint first and wait for a healthy response:
   - [Backend health](https://finops-intelligence-api.onrender.com/healthz)
2. Then open frontend:
   - [Frontend dashboard](https://finops-intelligence-frontend.onrender.com/)

This ensures the frontend syncs cleanly with a live backend after cold start.

---

## 🔐 Environment variables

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

---

## 🛡️ Safety defaults

Current demo scope does not call real cloud provider APIs, SaaS APIs, HR systems, or vendor systems. Remediation is simulated and auditable by design. Production integrations should be added only after policy controls, approval thresholds, audit logs, and rollback playbooks are implemented.

---
