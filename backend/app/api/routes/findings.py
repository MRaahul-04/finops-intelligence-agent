from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.actions.remediation import RemediationEngine
from app.api.deps import get_audit_logger, get_remediation_engine, get_store, require_api_key
from app.audit.audit_logger import AuditLogger
from app.db.sqlite import SQLiteStore
from app.models.actions import ActionDecision, ActionStatus, ApprovalRequest, RejectionRequest, RemediationResult
from app.models.audit import AuditEventType, AuditSeverity
from app.models.findings import FindingRecord, FindingStatus
from app.models.insights import FindingInsightResponse

router = APIRouter(prefix="/findings", tags=["findings"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[FindingRecord])
def list_findings(
    limit: int = Query(default=100, ge=1, le=500),
    status_filter: FindingStatus | None = Query(default=None, alias="status"),
    store: SQLiteStore = Depends(get_store),
):
    return store.list_finding_records(limit=limit, status=status_filter.value if status_filter else None)


@router.get("/{finding_id}", response_model=FindingRecord)
def get_finding(
    finding_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
):
    record = store.get_finding_record(finding_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")
    return record


@router.get("/{finding_id}/insight", response_model=FindingInsightResponse)
def get_finding_insight(
    finding_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
):
    record = store.get_finding_record(finding_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    action = store.get_action_for_finding(finding_id)
    if action is None:
        action = ActionDecision.model_validate(record.action_decision)

    similar_records = store.list_related_finding_records(
        finding_id=finding_id,
        finding_type=record.finding.finding_type,
        agent_name=record.finding.agent_name,
        limit=5,
    )
    audit_events = store.list_audit_events_for_entity("finding", finding_id, limit=50)
    memory_payload = action.metadata.get("memory", {}) if action else {}
    related_memory = memory_payload.get("related", []) if isinstance(memory_payload, dict) else []

    risk_level = _risk_level_from_impact(record.impact_score)
    decision_status = action.status.value if action else record.finding.status.value
    summary = (
        f"{record.finding.title} is currently {decision_status}. "
        f"Impact score {record.impact_score} ({risk_level}) with "
        f"${record.finding.estimated_monthly_waste:,.2f}/month exposure."
    )

    return FindingInsightResponse(
        finding_id=finding_id,
        summary=summary,
        risk_level=risk_level,
        decision_status=decision_status,
        flaw_signals=_build_flaw_signals(record, action),
        recommended_next_actions=_build_next_actions(record, action),
        memory_enabled=bool(related_memory),
        related_memory_count=len(related_memory),
        related_memory=related_memory,
        similar_findings=similar_records,
        audit_events=audit_events,
        record=record,
        action=action,
    )


@router.post("/{finding_id}/approve", response_model=RemediationResult)
def approve_finding(
    request: ApprovalRequest,
    finding_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
    remediation_engine: RemediationEngine = Depends(get_remediation_engine),
    audit_logger: AuditLogger = Depends(get_audit_logger),
):
    record = store.update_finding_status(finding_id, FindingStatus.APPROVED)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    decision = store.get_action_for_finding(finding_id)
    if decision is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action decision not found")

    decision.status = ActionStatus.APPROVED
    decision.metadata.update({"approver": request.approver, "approval_comment": request.comment})
    store.save_action_decision(decision)
    audit_logger.record(
        event_type=AuditEventType.FINDING_APPROVED,
        actor=request.approver,
        entity_type="finding",
        entity_id=finding_id,
        message=f"Approved finding {finding_id} for simulated remediation.",
        severity=AuditSeverity.HIGH if record.impact_score >= 80 else AuditSeverity.WARNING,
        metadata={"comment": request.comment, "impact_score": record.impact_score},
    )

    result = remediation_engine.execute(record, decision)
    store.save_remediation_result(result)
    predicted = float(record.finding.estimated_monthly_waste)
    realized = round(predicted * 0.78, 2)
    store.upsert_roi_outcome(
        finding_id=finding_id,
        action_id=decision.action_id,
        predicted_monthly_savings=predicted,
        realized_monthly_savings=realized,
        confidence_score=min(0.95, max(0.5, record.finding.confidence + 0.05)),
        payload={
            "status": "approved",
            "simulated": result.simulated,
            "finding_type": record.finding.finding_type,
            "approved_by": request.approver,
        },
    )
    store.save_memory_episode(
        {
            "finding_id": finding_id,
            "finding_type": record.finding.finding_type,
            "team": record.finding.team,
            "service": record.finding.service,
            "action_type": decision.action_type.value,
            "action_status": decision.status.value,
            "predicted_monthly_savings": predicted,
            "realized_monthly_savings": realized,
            "outcome_label": "approved",
            "notes": request.comment or "Approved from findings API.",
        }
    )
    store.save_integration_event(
        integration="mock.chatops",
        event_type="finding.approved",
        status="queued",
        finding_id=finding_id,
        payload={
            "channel": "finops-war-room",
            "message": f"Finding {finding_id} approved by {request.approver}.",
            "impact_score": record.impact_score,
        },
    )
    if result.status in {ActionStatus.SIMULATED, ActionStatus.EXECUTED}:
        store.update_finding_status(finding_id, FindingStatus.REMEDIATED)
        audit_logger.record(
            event_type=AuditEventType.REMEDIATION_SIMULATED,
            actor=request.approver,
            entity_type="finding",
            entity_id=finding_id,
            message=result.message,
            severity=AuditSeverity.INFO,
            metadata=result.model_dump(mode="json"),
        )
    return result


@router.post("/{finding_id}/reject", response_model=FindingRecord)
def reject_finding(
    request: RejectionRequest,
    finding_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
    audit_logger: AuditLogger = Depends(get_audit_logger),
):
    record = store.update_finding_status(finding_id, FindingStatus.REJECTED)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    decision = store.get_action_for_finding(finding_id)
    if decision is not None:
        decision.status = ActionStatus.REJECTED
        decision.metadata.update({"rejected_by": request.rejected_by, "rejection_reason": request.reason})
        store.save_action_decision(decision)
        store.upsert_roi_outcome(
            finding_id=finding_id,
            action_id=decision.action_id,
            predicted_monthly_savings=float(record.finding.estimated_monthly_waste),
            realized_monthly_savings=0,
            confidence_score=max(0.1, record.finding.confidence - 0.2),
            payload={
                "status": "rejected",
                "reason": request.reason,
                "finding_type": record.finding.finding_type,
            },
        )
        store.save_memory_episode(
            {
                "finding_id": finding_id,
                "finding_type": record.finding.finding_type,
                "team": record.finding.team,
                "service": record.finding.service,
                "action_type": decision.action_type.value,
                "action_status": decision.status.value,
                "predicted_monthly_savings": float(record.finding.estimated_monthly_waste),
                "realized_monthly_savings": 0,
                "outcome_label": "rejected",
                "notes": request.reason,
            }
        )
        store.save_integration_event(
            integration="mock.ticketing",
            event_type="finding.rejected",
            status="created",
            finding_id=finding_id,
            payload={
                "ticket_ref": f"TKT-{finding_id[-6:].upper()}",
                "reason": request.reason,
                "owner": request.rejected_by,
            },
        )
    audit_logger.record(
        event_type=AuditEventType.FINDING_REJECTED,
        actor=request.rejected_by,
        entity_type="finding",
        entity_id=finding_id,
        message=f"Rejected finding {finding_id}.",
        severity=AuditSeverity.WARNING,
        metadata={"reason": request.reason, "impact_score": record.impact_score},
    )
    return record


def _risk_level_from_impact(impact_score: int) -> str:
    if impact_score >= 85:
        return "critical"
    if impact_score >= 65:
        return "high"
    if impact_score >= 40:
        return "medium"
    return "low"


def _build_flaw_signals(record: FindingRecord, action: ActionDecision | None) -> list[str]:
    finding = record.finding
    flaws: list[str] = []

    if finding.environment == "production":
        flaws.append("Production environment: remediation has higher blast radius.")
    if finding.confidence < 0.75:
        flaws.append(f"Lower confidence signal ({finding.confidence:.2f}) needs validation before execution.")
    if not finding.reversible:
        flaws.append("Recommended action is not safely reversible.")
    if finding.requires_approval:
        flaws.append("Governance policy marks this finding as approval-required.")
    if record.impact_score >= 80:
        flaws.append("High-impact finding can materially affect monthly spend if left unresolved.")
    if action:
        flaws.extend(action.risk_notes)

    return list(dict.fromkeys(flaws))


def _build_next_actions(record: FindingRecord, action: ActionDecision | None) -> list[str]:
    actions: list[str] = []
    finding = record.finding

    if action:
        actions.append(action.next_step)

    actions.append(f"Validate evidence packet for {finding.finding_type} and confirm owner ({finding.team or 'unassigned team'}).")

    if finding.status == FindingStatus.OPEN:
        if finding.requires_approval:
            actions.append("Route to FinOps lead and service owner for explicit approval.")
        else:
            actions.append("Approve simulated remediation or convert to a tracked ticket.")
    elif finding.status == FindingStatus.APPROVED:
        actions.append("Execute/confirm remediation simulation and capture proof in audit trail.")
    elif finding.status == FindingStatus.REMEDIATED:
        actions.append("Monitor this domain for regressions and verify savings in next cycle.")
    elif finding.status == FindingStatus.REJECTED:
        actions.append("Capture rejection rationale and document alternate mitigation.")

    return list(dict.fromkeys(actions))
