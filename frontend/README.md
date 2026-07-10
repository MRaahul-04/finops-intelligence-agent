# FinOps Command Center Frontend

This dashboard is the Agentic AI interface for the FinOps Intelligence Agent. It uses a Next.js App Router frontend with live API calls to the FastAPI backend.

## UI stack

- Next.js App Router and React
- Tailwind CSS v4
- Radix primitives for accessible interaction layers
- TanStack Query for backend state synchronization
- Recharts for ROI and savings visualization
- Motion for polished animations
- Lucide React icons
- Sonner for notifications
- Zustand reserved for richer simulator state expansions

All required packages are declared in `frontend/package.json`.

## Run locally

Start the backend first:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then start the frontend:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

Open:

```text
http://localhost:3000
```

## Main dashboard capabilities

- Executive hero with backend health state
- ROI cards
- Scenario simulator selector and runner
- Findings table sorted by impact
- Approval/rejection review dialog
- Savings signal chart
- Audit control plane timeline

## Environment

```env
NEXT_PUBLIC_API_BASE_URL=/finops-api
FINOPS_BACKEND_URL=http://localhost:8000
```
