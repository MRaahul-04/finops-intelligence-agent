import random
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field

from app.actions.decision_engine import ActionDecisionEngine
from app.actions.remediation import RemediationEngine
from app.api.deps import (
    get_audit_logger,
    get_orchestrator,
    get_remediation_engine,
    get_store,
    require_api_key,
    settings_dep,
)
from app.audit.audit_logger import AuditLogger
from app.core.config import Settings
from app.db.sqlite import SQLiteStore
from app.models.actions import ActionStatus, ActionType
from app.models.audit import AuditEventType, AuditSeverity
from app.models.findings import FindingStatus
from app.orchestrator.service import OrchestratorService
from app.scoring.impact_scorer import DeterministicImpactScorer
from app.simulator.scenarios import get_scenario

router = APIRouter(prefix="/innovation", tags=["innovation"], dependencies=[Depends(require_api_key)])


class MockDispatchRequest(BaseModel):
    integrations: list[str] = Field(default_factory=lambda: ["slack", "jira", "aws_cost_explorer"])
    limit: int = Field(default=5, ge=1, le=50)


class AutopilotRunRequest(BaseModel):
    scenario_id: str = "full-enterprise-cost-war-room"
    reset_before_run: bool = True
    actor: str = "agentic.autopilot@finops.ai"
    seed: int = 7
    approve_top: int = Field(default=1, ge=0, le=10)
    reject_next: int = Field(default=1, ge=0, le=10)


class PolicySandboxRequest(BaseModel):
    action_auto_enabled: bool | None = None
    auto_remediate_max_monthly_waste: float | None = None
    hitl_monthly_waste_threshold: float | None = None
    force_hitl_teams: list[str] = Field(default_factory=list)
    limit: int = Field(default=100, ge=1, le=500)


class TeamPreferenceRequest(BaseModel):
    team: str
    preference: dict[str, Any]


class InboxMessageRequest(BaseModel):
    channel: str = "agent-inbox"
    sender: str = "finops.operator@agentic.local"
    message_type: str = "note"
    content: str
    payload: dict[str, Any] = Field(default_factory=dict)


class InboxCommandRequest(BaseModel):
    command: str
    actor: str = "finops.operator@agentic.local"


class SnapshotRequest(BaseModel):
    snapshot_name: str | None = None


def _integration_event_key(event: dict[str, Any]) -> tuple[str, str, str]:
    # finding.dispatch should collapse per finding+integration+event_type.
    # For events without finding_id, keep each row unique.
    entity_id = str(event.get("finding_id") or event.get("integration_event_id") or "")
    return (entity_id, str(event.get("integration") or ""), str(event.get("event_type") or ""))


def _latest_integration_state(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    # events arrive newest-first; first one wins for current state.
    for event in events:
        key = _integration_event_key(event)
        if key not in latest:
            latest[key] = event
    return list(latest.values())


def _integration_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    by_integration: dict[str, int] = defaultdict(int)
    by_status: dict[str, int] = defaultdict(int)
    for event in events:
        by_integration[str(event.get("integration") or "unknown")] += 1
        by_status[str(event.get("status") or "unknown")] += 1

    return {
        "total": len(events),
        "by_integration": dict(by_integration),
        "by_status": dict(by_status),
    }


SUPPORTED_INBOX_COMMANDS = [
    "show top 5 risky findings this week",
    "show top 10 risky findings this month",
    "show executive summary",
    "show open findings by team",
    "show remediated findings this month",
    "show highest savings findings",
    "help",
]


def _inbox_help_payload(command: str = "") -> dict[str, Any]:
    guidance = "I could not match that request. Try one of the supported AI Ops Console commands below."
    if not command:
        guidance = "Here are the AI Ops Console commands you can use."
    return {
        "intent": "help",
        "message": guidance,
        "supported_commands": SUPPORTED_INBOX_COMMANDS,
        "notes": [
            "You can replace the number in top commands, for example: top 3, top 8, top 12.",
            "Use 'week', 'month', or 'today' to control the time window.",
        ],
    }


def _inbox_extract_limit(command: str, default_limit: int = 5, max_limit: int = 20) -> int:
    match = re.search(r"\btop\s+(\d{1,2})\b", command)
    if match:
        return max(1, min(max_limit, int(match.group(1))))
    if "top ten" in command:
        return min(max_limit, 10)
    return default_limit


def _inbox_extract_window_days(command: str, default_days: int = 30) -> int:
    if "today" in command:
        return 1
    if "week" in command:
        return 7
    if "month" in command:
        return 30
    return default_days


@router.get("/feasibility")
def innovation_feasibility():
    return {
        "possible_without_auth_changes": True,
        "notes": "All capabilities run in local simulation mode under the existing agentic control plane.",
        "items": {
            "9_memory_learning": "Enabled through local episodic and semantic memory loops.",
            "10_policy_engine_guardrails": "Enabled through local policy-as-code checks and decision enforcement.",
            "11_closed_loop_roi": "Enabled through predicted vs realized savings feedback loops.",
            "12_chatops_agent_inbox": "Enabled through a local agent inbox and natural-language command parser.",
            "13_observability_evals": "Enabled through local trace spans and evaluation metrics endpoints.",
        },
    }


@router.get("/mock-integrations")
def list_mock_integrations(
    limit: int = Query(default=200, ge=1, le=500),
    store: SQLiteStore = Depends(get_store),
):
    history_events = store.list_integration_events(limit=limit)
    current_events = _latest_integration_state(history_events)
    return {
        "events": current_events,
        "current_events": current_events,
        "history_events": history_events,
        "summary": _integration_summary(current_events),
        "history_summary": _integration_summary(history_events),
    }


@router.post("/mock-integrations/dispatch")
def dispatch_mock_integrations(
    request: MockDispatchRequest,
    store: SQLiteStore = Depends(get_store),
):
    findings = sorted(store.list_finding_records(limit=request.limit), key=lambda item: item.impact_score, reverse=True)
    dispatched: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for record in findings:
        for integration in request.integrations:
            payload = {
                "finding_id": record.finding.finding_id,
                "title": record.finding.title,
                "impact_score": record.impact_score,
                "estimated_monthly_waste": record.finding.estimated_monthly_waste,
                "recommended_action": record.finding.recommended_action,
                "insight_url": f"/api/v1/findings/{record.finding.finding_id}/insight",
            }
            latest = store.get_latest_integration_event(
                integration=integration,
                event_type="finding.dispatch",
                finding_id=record.finding.finding_id,
            )
            if latest and latest.get("status") in {"queued", "sent"}:
                skipped.append(
                    {
                        "integration": integration,
                        "finding_id": record.finding.finding_id,
                        "reason": f'already_{latest.get("status")}',
                        "existing_integration_event_id": latest.get("integration_event_id"),
                    }
                )
                continue

            event_id = store.save_integration_event(
                integration=integration,
                event_type="finding.dispatch",
                status="queued",
                finding_id=record.finding.finding_id,
                payload=payload,
            )
            dispatched.append({"integration_event_id": event_id, "integration": integration, "payload": payload})

    return {
        "status": "ok",
        "dispatched_count": len(dispatched),
        "skipped_count": len(skipped),
        "total_considered": len(dispatched) + len(skipped),
        "events": dispatched,
        "skipped": skipped,
    }


@router.post("/autopilot/run")
def run_autopilot(
    request: AutopilotRunRequest,
    settings: Settings = Depends(settings_dep),
    store: SQLiteStore = Depends(get_store),
    orchestrator: OrchestratorService = Depends(get_orchestrator),
    remediation_engine: RemediationEngine = Depends(get_remediation_engine),
    audit_logger: AuditLogger = Depends(get_audit_logger),
):
    scenario = get_scenario(settings.resolved_data_dir, request.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found")

    if request.reset_before_run:
        store.clear()
        audit_logger.record(
            event_type=AuditEventType.SCENARIO_RESET,
            actor=request.actor,
            entity_type="scenario",
            entity_id=request.scenario_id,
            message=f"Agentic autopilot reset state before scenario {request.scenario_id}.",
            severity=AuditSeverity.WARNING,
        )

    events = list(scenario.events)
    random.Random(request.seed).shuffle(events)
    for event in events:
        orchestrator.process_event(event)

    ranked_open = sorted(store.list_finding_records(limit=500, status=FindingStatus.OPEN.value), key=lambda item: item.impact_score, reverse=True)
    approved: list[str] = []
    rejected: list[str] = []

    for record in ranked_open[: request.approve_top]:
        finding_id = record.finding.finding_id
        decision = store.get_action_for_finding(finding_id)
        if decision is None:
            continue

        store.update_finding_status(finding_id, FindingStatus.APPROVED)
        decision.status = ActionStatus.APPROVED
        decision.metadata.update({"approver": request.actor, "approval_comment": "Autopilot approval"})
        store.save_action_decision(decision)

        result = remediation_engine.execute(record, decision)
        store.save_remediation_result(result)
        if result.status in {ActionStatus.SIMULATED, ActionStatus.EXECUTED}:
            store.update_finding_status(finding_id, FindingStatus.REMEDIATED)

        predicted = float(record.finding.estimated_monthly_waste)
        realized = round(predicted * settings.demo_realized_savings_ratio, 2)
        store.upsert_roi_outcome(
            finding_id=finding_id,
            action_id=decision.action_id,
            predicted_monthly_savings=predicted,
            realized_monthly_savings=realized,
            confidence_score=min(0.96, max(0.55, record.finding.confidence + 0.05)),
            payload={"mode": "autopilot", "status": "approved", "scenario_id": request.scenario_id},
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
                "outcome_label": "autopilot_approved",
                "notes": f"Scenario {request.scenario_id}",
            }
        )
        store.save_integration_event(
            integration="mock.chatops",
            event_type="autopilot.approved",
            status="queued",
            finding_id=finding_id,
            payload={"actor": request.actor, "impact_score": record.impact_score},
        )
        approved.append(finding_id)

    for record in ranked_open[request.approve_top : request.approve_top + request.reject_next]:
        finding_id = record.finding.finding_id
        decision = store.get_action_for_finding(finding_id)
        if decision is None:
            continue

        store.update_finding_status(finding_id, FindingStatus.REJECTED)
        decision.status = ActionStatus.REJECTED
        decision.metadata.update({"rejected_by": request.actor, "rejection_reason": "Autopilot rejection"})
        store.save_action_decision(decision)
        store.upsert_roi_outcome(
            finding_id=finding_id,
            action_id=decision.action_id,
            predicted_monthly_savings=float(record.finding.estimated_monthly_waste),
            realized_monthly_savings=0,
            confidence_score=max(0.1, record.finding.confidence - 0.2),
            payload={"mode": "autopilot", "status": "rejected", "scenario_id": request.scenario_id},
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
                "outcome_label": "autopilot_rejected",
                "notes": f"Scenario {request.scenario_id}",
            }
        )
        store.save_integration_event(
            integration="mock.ticketing",
            event_type="autopilot.rejected",
            status="created",
            finding_id=finding_id,
            payload={"actor": request.actor, "impact_score": record.impact_score},
        )
        rejected.append(finding_id)

    narrative = _build_executive_narrative(store)
    snapshot_name = f"Autopilot run ({request.scenario_id}) - {len(approved)} approved, {len(rejected)} rejected"
    snapshot_id = store.create_snapshot(snapshot_name, store.export_runtime_state())
    roi = store.roi_metrics()
    return {
        "status": "completed",
        "scenario_id": request.scenario_id,
        "seed": request.seed,
        "events_processed": len(events),
        "approved_findings": approved,
        "rejected_findings": rejected,
        "snapshot_id": snapshot_id,
        "narrative": narrative,
        "roi": roi.model_dump(mode="json"),
    }


@router.get("/executive-narrative")
def executive_narrative(store: SQLiteStore = Depends(get_store)):
    return _build_executive_narrative(store)


@router.post("/policy-sandbox/preview")
def policy_sandbox_preview(
    request: PolicySandboxRequest,
    settings: Settings = Depends(settings_dep),
    store: SQLiteStore = Depends(get_store),
):
    sandbox_settings = settings.model_copy(
        deep=True,
        update={
            "action_auto_enabled": request.action_auto_enabled if request.action_auto_enabled is not None else settings.action_auto_enabled,
            "auto_remediate_max_monthly_waste": request.auto_remediate_max_monthly_waste
            if request.auto_remediate_max_monthly_waste is not None
            else settings.auto_remediate_max_monthly_waste,
            "hitl_monthly_waste_threshold": request.hitl_monthly_waste_threshold
            if request.hitl_monthly_waste_threshold is not None
            else settings.hitl_monthly_waste_threshold,
        },
    )
    decision_engine = ActionDecisionEngine(sandbox_settings)
    scorer = DeterministicImpactScorer()

    previews: list[dict[str, Any]] = []
    changed = 0
    for record in store.list_finding_records(limit=request.limit):
        impact = scorer.score(record.finding)
        decision = decision_engine.decide(record.finding, impact)
        if record.finding.team and record.finding.team in request.force_hitl_teams:
            decision.action_type = ActionType.HUMAN_IN_THE_LOOP
            decision.reason = "Policy sandbox override: selected team forced to HITL."
            decision.next_step = "Send to team lead for manual approval."

        current_action = record.action_decision.get("action_type")
        has_changed = current_action != decision.action_type.value
        if has_changed:
            changed += 1

        previews.append(
            {
                "finding_id": record.finding.finding_id,
                "title": record.finding.title,
                "impact_score": record.impact_score,
                "team": record.finding.team,
                "current_action_type": current_action,
                "sandbox_action_type": decision.action_type.value,
                "changed": has_changed,
                "reason": decision.reason,
                "policy_checks": decision.metadata.get("policy_checks", []),
            }
        )

    return {
        "changed_count": changed,
        "total": len(previews),
        "sandbox_settings": {
            "action_auto_enabled": sandbox_settings.action_auto_enabled,
            "auto_remediate_max_monthly_waste": sandbox_settings.auto_remediate_max_monthly_waste,
            "hitl_monthly_waste_threshold": sandbox_settings.hitl_monthly_waste_threshold,
            "force_hitl_teams": request.force_hitl_teams,
        },
        "previews": previews,
    }


@router.get("/savings-confidence")
def savings_confidence(store: SQLiteStore = Depends(get_store)):
    outcomes = store.list_roi_outcomes(limit=1000)
    roi = store.roi_metrics()
    base = roi.estimated_monthly_savings
    calibration_ratio = (
        mean(
            (
                float(item["realized_monthly_savings"]) / float(item["predicted_monthly_savings"])
                for item in outcomes
                if float(item["predicted_monthly_savings"]) > 0
            )
        )
        if outcomes
        else 0.78
    )
    confidence_index = round(max(0.35, min(0.98, calibration_ratio)), 3)
    best_case = round(base * min(1.35, calibration_ratio + 0.2), 2)
    worst_case = round(base * max(0.45, calibration_ratio - 0.22), 2)

    by_finding_type: dict[str, dict[str, float]] = defaultdict(lambda: {"predicted": 0.0, "realized": 0.0, "count": 0.0})
    for item in outcomes:
        finding_type = str(item.get("payload", {}).get("finding_type", "unknown"))
        by_finding_type[finding_type]["predicted"] += float(item["predicted_monthly_savings"])
        by_finding_type[finding_type]["realized"] += float(item["realized_monthly_savings"])
        by_finding_type[finding_type]["count"] += 1

    return {
        "estimated_monthly_base": round(base, 2),
        "best_case_monthly": best_case,
        "worst_case_monthly": worst_case,
        "confidence_index": confidence_index,
        "calibration_ratio": round(calibration_ratio, 3),
        "outcomes_tracked": len(outcomes),
        "calibration_by_finding_type": by_finding_type,
    }


@router.get("/root-cause-clusters")
def root_cause_clusters(
    limit: int = Query(default=200, ge=1, le=500),
    store: SQLiteStore = Depends(get_store),
):
    findings = store.list_finding_records(limit=limit)
    clusters: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "cluster_id": "",
            "label": "",
            "findings_count": 0,
            "estimated_monthly_waste": 0.0,
            "avg_impact_score": 0.0,
            "finding_ids": [],
        }
    )

    for record in findings:
        cluster_id, label = _cluster_for_finding_type(record.finding.finding_type)
        bucket = clusters[cluster_id]
        bucket["cluster_id"] = cluster_id
        bucket["label"] = label
        bucket["findings_count"] += 1
        bucket["estimated_monthly_waste"] += float(record.finding.estimated_monthly_waste)
        bucket["avg_impact_score"] += float(record.impact_score)
        bucket["finding_ids"].append(record.finding.finding_id)

    cluster_list = []
    for value in clusters.values():
        count = max(1, value["findings_count"])
        value["avg_impact_score"] = round(value["avg_impact_score"] / count, 2)
        value["estimated_monthly_waste"] = round(value["estimated_monthly_waste"], 2)
        cluster_list.append(value)

    cluster_list.sort(key=lambda item: (item["estimated_monthly_waste"], item["avg_impact_score"]), reverse=True)
    return {"clusters": cluster_list, "total_clusters": len(cluster_list)}


@router.get("/evidence-pack/{finding_id}")
def evidence_pack(
    finding_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
):
    record = store.get_finding_record(finding_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")
    action = store.get_action_for_finding(finding_id)
    policy_checks = store.list_policy_checks_for_finding(finding_id, limit=50)
    audit_events = store.list_audit_events_for_entity("finding", finding_id, limit=50)
    roi_outcome = store.get_roi_outcome(finding_id)
    memory = store.similar_memory(
        finding_type=record.finding.finding_type,
        team=record.finding.team,
        service=record.finding.service,
        limit=5,
    )
    return {
        "finding_id": finding_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "record": record.model_dump(mode="json"),
        "action": action.model_dump(mode="json") if action else None,
        "policy_checks": policy_checks,
        "audit_events": [event.model_dump(mode="json") for event in audit_events],
        "related_memory": memory,
        "roi_outcome": roi_outcome,
    }


@router.get("/memory/overview")
def memory_overview(
    limit: int = Query(default=100, ge=1, le=500),
    store: SQLiteStore = Depends(get_store),
):
    episodes = store.list_memory_episodes(limit=limit)
    preferences = store.list_team_preferences()
    success_rate = (
        sum(1 for episode in episodes if float(episode.get("realized_monthly_savings") or 0) > 0) / len(episodes)
        if episodes
        else 0
    )
    return {
        "episodes": episodes,
        "team_preferences": preferences,
        "summary": {
            "episodes_count": len(episodes),
            "team_preferences_count": len(preferences),
            "action_success_rate": round(success_rate, 3),
        },
    }


@router.get("/memory/preferences")
def list_memory_preferences(store: SQLiteStore = Depends(get_store)):
    return {"preferences": store.list_team_preferences()}


@router.post("/memory/preferences")
def upsert_memory_preference(
    request: TeamPreferenceRequest,
    store: SQLiteStore = Depends(get_store),
):
    store.upsert_team_preference(request.team, request.preference)
    return {"status": "saved", "team": request.team, "preference": request.preference}


@router.get("/inbox/messages")
def list_inbox_messages(
    limit: int = Query(default=200, ge=1, le=500),
    store: SQLiteStore = Depends(get_store),
):
    return {"messages": store.list_inbox_messages(limit=limit)}


@router.post("/inbox/messages")
def create_inbox_message(
    request: InboxMessageRequest,
    store: SQLiteStore = Depends(get_store),
):
    message_id = store.save_inbox_message(
        channel=request.channel,
        sender=request.sender,
        message_type=request.message_type,
        content=request.content,
        payload=request.payload,
    )
    return {"status": "saved", "message_id": message_id}


@router.post("/inbox/command")
def run_inbox_command(
    request: InboxCommandRequest,
    store: SQLiteStore = Depends(get_store),
):
    command = request.command.strip().lower()
    command_message_id = store.save_inbox_message(
        channel="agent-inbox",
        sender=request.actor,
        message_type="command",
        content=request.command,
        payload={},
    )
    response_payload: dict[str, Any]
    findings = store.list_finding_records(limit=500)
    now = datetime.now(timezone.utc)

    is_help = any(token in command for token in {"help", "commands", "examples", "what can i ask", "options"})
    is_summary = "summary" in command or ("overview" in command and "finding" in command)
    is_risky = "risky" in command or "risk" in command
    is_open_by_team = ("open" in command and "team" in command) or "open findings by team" in command
    is_remediated = "remediated" in command or ("fixed" in command and "finding" in command)
    is_savings = any(
        phrase in command
        for phrase in {
            "highest savings",
            "most savings",
            "top savings",
            "largest savings",
            "highest waste",
            "most waste",
        }
    )

    if is_help:
        response_payload = _inbox_help_payload()
    elif is_risky and ("top" in command or "show" in command or "list" in command or "findings" in command):
        limit = _inbox_extract_limit(command, default_limit=5)
        days = _inbox_extract_window_days(command, default_days=30)
        since = now - timedelta(days=days)
        risky = [record for record in findings if record.finding.created_at >= since]
        risky.sort(key=lambda item: (item.impact_score, item.finding.estimated_monthly_waste), reverse=True)
        top = risky[:limit]
        response_payload = {
            "intent": "top_risky_findings",
            "message": f"Showing top {len(top)} risky findings from the last {days} day(s).",
            "window_days": days,
            "items": [
                {
                    "finding_id": item.finding.finding_id,
                    "title": item.finding.title,
                    "impact_score": item.impact_score,
                    "estimated_monthly_waste": item.finding.estimated_monthly_waste,
                    "status": item.finding.status.value,
                }
                for item in top
            ],
        }
    elif is_open_by_team:
        team_stats: dict[str, dict[str, Any]] = {}
        for record in findings:
            if record.finding.status != FindingStatus.OPEN:
                continue
            team = record.finding.team or "Unassigned"
            bucket = team_stats.setdefault(
                team,
                {"team": team, "open_findings": 0, "estimated_monthly_waste": 0.0, "top_impact_score": 0},
            )
            bucket["open_findings"] += 1
            bucket["estimated_monthly_waste"] += float(record.finding.estimated_monthly_waste)
            bucket["top_impact_score"] = max(int(bucket["top_impact_score"]), int(record.impact_score))

        items = sorted(
            team_stats.values(),
            key=lambda item: (float(item["estimated_monthly_waste"]), int(item["open_findings"])),
            reverse=True,
        )
        response_payload = {
            "intent": "open_findings_by_team",
            "message": f"Showing open findings by team ({sum(item['open_findings'] for item in items)} total open findings).",
            "items": items[:10],
        }
    elif is_remediated:
        days = _inbox_extract_window_days(command, default_days=30)
        limit = _inbox_extract_limit(command, default_limit=10)
        since = now - timedelta(days=days)
        remediated = [
            record
            for record in findings
            if record.finding.status == FindingStatus.REMEDIATED and record.finding.created_at >= since
        ]
        remediated.sort(key=lambda item: item.finding.estimated_monthly_waste, reverse=True)
        response_payload = {
            "intent": "remediated_findings",
            "message": f"Showing remediated findings from the last {days} day(s).",
            "window_days": days,
            "items": [
                {
                    "finding_id": item.finding.finding_id,
                    "title": item.finding.title,
                    "team": item.finding.team or "Unassigned",
                    "estimated_monthly_waste": item.finding.estimated_monthly_waste,
                    "impact_score": item.impact_score,
                    "status": item.finding.status.value,
                }
                for item in remediated[:limit]
            ],
        }
    elif is_savings:
        limit = _inbox_extract_limit(command, default_limit=5)
        ranked = sorted(findings, key=lambda item: item.finding.estimated_monthly_waste, reverse=True)
        response_payload = {
            "intent": "highest_savings_findings",
            "message": f"Showing top {min(limit, len(ranked))} findings by potential monthly savings.",
            "items": [
                {
                    "finding_id": item.finding.finding_id,
                    "title": item.finding.title,
                    "team": item.finding.team or "Unassigned",
                    "estimated_monthly_waste": item.finding.estimated_monthly_waste,
                    "impact_score": item.impact_score,
                    "status": item.finding.status.value,
                }
                for item in ranked[:limit]
            ],
        }
    elif is_summary:
        response_payload = {
            "intent": "executive_summary",
            "message": "Showing executive summary for current findings.",
            "summary": _build_executive_narrative(store),
        }
    else:
        response_payload = _inbox_help_payload(command)

    bot_text = response_payload.get("message") or f"Command `{request.command}` processed."
    response_message_id = store.save_inbox_message(
        channel="agent-inbox",
        sender="finops.agent.bot",
        message_type="command_response",
        content=bot_text,
        payload=response_payload,
    )
    return {
        "status": "ok",
        "command_message_id": command_message_id,
        "response_message_id": response_message_id,
        "response": response_payload,
    }


@router.get("/observability/traces")
def trace_observability(
    limit: int = Query(default=500, ge=1, le=2000),
    trace_id: str | None = Query(default=None),
    store: SQLiteStore = Depends(get_store),
):
    spans = store.list_trace_spans(limit=limit, trace_id=trace_id)
    component_buckets: dict[str, list[float]] = defaultdict(list)
    for span in spans:
        component_buckets[span["component"]].append(float(span["duration_ms"]))

    component_summary = {
        component: {
            "count": len(durations),
            "avg_duration_ms": round(mean(durations), 2),
            "max_duration_ms": round(max(durations), 2),
        }
        for component, durations in component_buckets.items()
    }
    return {"spans": spans, "summary": {"total_spans": len(spans), "by_component": component_summary}}


@router.get("/evals/quality")
def quality_evals(
    store: SQLiteStore = Depends(get_store),
):
    findings = store.list_finding_records(limit=1000)
    approvals = sum(1 for item in findings if item.finding.status == FindingStatus.APPROVED or item.finding.status == FindingStatus.REMEDIATED)
    rejections = sum(1 for item in findings if item.finding.status == FindingStatus.REJECTED)
    remediated = sum(1 for item in findings if item.finding.status == FindingStatus.REMEDIATED)
    outcomes = store.list_roi_outcomes(limit=1000)
    precision_proxy = approvals / max(approvals + rejections, 1)
    false_positive_rate = rejections / max(approvals + rejections, 1)
    action_success_rate = remediated / max(approvals, 1)
    calibration_error = (
        mean(
            abs(float(item["realized_monthly_savings"]) - float(item["predicted_monthly_savings"]))
            / max(float(item["predicted_monthly_savings"]), 1.0)
            for item in outcomes
        )
        if outcomes
        else 0.5
    )

    grade = "A" if precision_proxy >= 0.85 and action_success_rate >= 0.7 else "B" if precision_proxy >= 0.7 else "C"
    return {
        "summary": {
            "grade": grade,
            "total_findings": len(findings),
            "approved_or_remediated": approvals,
            "rejected": rejections,
        },
        "metrics": {
            "precision_proxy": round(precision_proxy, 3),
            "false_positive_rate": round(false_positive_rate, 3),
            "action_success_rate": round(action_success_rate, 3),
            "calibration_error": round(calibration_error, 3),
        },
    }


@router.post("/snapshots")
def create_snapshot(
    request: SnapshotRequest,
    store: SQLiteStore = Depends(get_store),
):
    snapshot_id = store.create_snapshot(request.snapshot_name or "", store.export_runtime_state())
    snapshot = store.get_snapshot(snapshot_id)
    snapshot_name = snapshot["snapshot_name"] if snapshot else (request.snapshot_name or "")
    return {"status": "saved", "snapshot_id": snapshot_id, "snapshot_name": snapshot_name}


@router.get("/snapshots")
def list_snapshots(
    limit: int = Query(default=20, ge=1, le=100),
    store: SQLiteStore = Depends(get_store),
):
    return {"snapshots": store.list_snapshots(limit=limit)}


@router.post("/snapshots/{snapshot_id}/restore")
def restore_snapshot(
    snapshot_id: str = Path(...),
    store: SQLiteStore = Depends(get_store),
):
    snapshot = store.get_snapshot(snapshot_id)
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found")
    store.restore_runtime_state(snapshot["payload"])
    return {"status": "restored", "snapshot_id": snapshot_id, "snapshot_name": snapshot["snapshot_name"]}


def _build_executive_narrative(store: SQLiteStore) -> dict[str, Any]:
    findings = store.list_finding_records(limit=500)
    roi = store.roi_metrics()
    if not findings:
        return {
            "headline": "No active findings yet",
            "summary": "Run a scenario to generate findings and decision evidence.",
            "highlights": [],
        }

    top = sorted(findings, key=lambda item: item.impact_score, reverse=True)[:3]
    top_actions = [item.action_decision.get("action_type", "unknown") for item in top]
    highlights = [
        {
            "finding_id": item.finding.finding_id,
            "title": item.finding.title,
            "impact_score": item.impact_score,
            "estimated_monthly_waste": item.finding.estimated_monthly_waste,
            "action_type": item.action_decision.get("action_type"),
        }
        for item in top
    ]

    return {
        "headline": f"{len(findings)} findings identified with {roi.estimated_monthly_savings:,.0f} USD projected monthly savings",
        "summary": (
            f"Top findings are concentrated in {', '.join(sorted({item.finding.finding_type for item in top}))}. "
            f"Recommended actions lean toward {', '.join(sorted(set(top_actions)))}."
        ),
        "highlights": highlights,
            "next_actions": [
            "Run policy sandbox to compare alternate thresholds.",
            "Use integration signals to validate escalation payloads.",
            "Capture an evidence pack for the highest impact finding.",
        ],
    }


def _cluster_for_finding_type(finding_type: str) -> tuple[str, str]:
    mapping = {
        "idle_compute_resource": ("resource_hygiene", "Resource Hygiene"),
        "overprovisioned_compute_resource": ("rightsizing", "Rightsizing Opportunities"),
        "missing_ownership_tags": ("governance", "Governance Gaps"),
        "unused_saas_seats": ("license_waste", "License Waste"),
        "inactive_license_assignment": ("license_waste", "License Waste"),
        "bench_utilization_drift": ("workforce_utilization", "Workforce Utilization"),
        "low_billable_utilization": ("workforce_utilization", "Workforce Utilization"),
        "vendor_rate_card_variance": ("vendor_dispute", "Vendor Cost Variance"),
        "unclaimed_sla_credits": ("vendor_dispute", "Vendor Cost Variance"),
    }
    if finding_type in mapping:
        return mapping[finding_type]
    return "other", "Other Cost Signals"
