# Sprint 2 Demo Guide

Sprint 2 turns the verified backend into a judge-friendly enterprise operations demo.

## What Sprint 2 adds

1. Advanced frontend dashboard
2. Enterprise scenario simulator
3. Stronger audit trail APIs and persistence
4. Approval/rejection workflows from the UI
5. Docker Compose frontend service
6. Sprint 2 verification script

## Backend additions

New routes:

```text
GET  /api/v1/simulator/scenarios
POST /api/v1/simulator/run
POST /api/v1/simulator/reset
GET  /api/v1/audit/events
GET  /api/v1/audit/summary
```

New persisted table:

```text
audit_events
```

The audit trail records:

- event ingestion
- finding creation
- scenario start/completion
- approval
- rejection
- simulated remediation
- reset

## Frontend demo flow

1. Start backend on port 8000.
2. Start frontend on port 3000.
3. Click `Run scenario` on Enterprise Cost War Room.
4. Watch ROI cards update.
5. Review a high-impact finding.
6. Approve one finding.
7. Reject another finding.
8. Show the audit trail proving every decision was recorded.

## Expected scenario result

The full enterprise scenario should produce cross-domain findings across:

- cloud cost leakage
- SaaS seat waste
- workforce utilization leakage
- vendor rate-card overbilling

## Verification

Run from project root:

```powershell
python .\scripts\verify_sprint2.py
```

Expected:

```text
Sprint 2 verification OK
Dashboard, simulator, and audit APIs are ready for local UI verification.
```
