# Operational Readiness

## Sprint 1 backend gate

From project root:

```bash
python scripts/verify_operational.py
```

Expected:

```text
Operational readiness OK
Sprint 1 is ready for manual API and optional Docker checks.
```

## Sprint 2 dashboard/simulator/audit gate

From project root:

```bash
python scripts/verify_sprint2.py
```

Expected:

```text
Sprint 2 verification OK
Dashboard, simulator, and audit APIs are ready for local UI verification.
```

This validates:

- backend compile check
- backend pytest suite
- simulator scenario registry
- simulator scenario execution
- audit event capture
- frontend manifest and required Sprint 2 files

## Frontend gate

From `frontend/`:

```bash
npm install
npm run typecheck
npm run build
```

Expected:

```text
Next.js production build succeeds.
```

## Runtime gate

Terminal 1:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Terminal 2:

```bash
cd frontend
npm run dev
```

Open:

```text
http://localhost:3000
```

Validate:

- backend badge shows online
- scenario list loads
- scenario run creates findings
- ROI cards update
- findings table shows records
- approve/reject dialog works
- audit timeline records scenario, finding, approval, rejection, and remediation events

## Package hygiene gate

Before creating or sharing a ZIP:

```bash
python scripts/check_package_hygiene.py
```

Expected:

```text
Package hygiene OK
```

## Dependency rule

All backend Python dependencies must be declared in `backend/requirements.txt`.
All frontend JavaScript/TypeScript dependencies must be declared in `frontend/package.json`.
Do not rely on manually installed global packages except platform tools like Python, Node, Docker, or Git.
