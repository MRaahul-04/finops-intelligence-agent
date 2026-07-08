import random

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_audit_logger, get_orchestrator, get_store, require_api_key, settings_dep
from app.audit.audit_logger import AuditLogger
from app.core.config import Settings
from app.db.sqlite import SQLiteStore
from app.models.audit import AuditEventType, AuditSeverity
from app.models.events import BulkProcessEventResponse
from app.models.simulator import ScenarioDefinition, ScenarioRunRequest, ScenarioRunResponse
from app.orchestrator.service import OrchestratorService
from app.simulator.scenarios import get_scenario, load_scenarios

router = APIRouter(prefix="/simulator", tags=["simulator"], dependencies=[Depends(require_api_key)])


@router.get("/scenarios", response_model=list[ScenarioDefinition])
def list_scenarios(settings: Settings = Depends(settings_dep)):
    return load_scenarios(settings.resolved_data_dir)


@router.post("/run", response_model=ScenarioRunResponse)
def run_scenario(
    request: ScenarioRunRequest,
    settings: Settings = Depends(settings_dep),
    store: SQLiteStore = Depends(get_store),
    orchestrator: OrchestratorService = Depends(get_orchestrator),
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
            entity_id=scenario.scenario_id,
            message=f"Reset local simulation state before running {scenario.name}.",
            severity=AuditSeverity.WARNING,
        )

    audit_logger.record(
        event_type=AuditEventType.SCENARIO_RUN_STARTED,
        actor=request.actor,
        entity_type="scenario",
        entity_id=scenario.scenario_id,
        message=f"Started simulator scenario: {scenario.name}.",
        severity=AuditSeverity.WARNING if scenario.risk_level in {"high", "critical"} else AuditSeverity.INFO,
        metadata={"business_unit": scenario.business_unit, "risk_level": scenario.risk_level},
    )

    events = list(scenario.events)
    if request.seed is not None:
        random.Random(request.seed).shuffle(events)

    results = [orchestrator.process_event(event) for event in events]
    response = BulkProcessEventResponse(
        status="processed",
        events_count=len(events),
        findings_count=sum(result.findings_count for result in results),
        results=results,
    )
    roi = store.roi_metrics()

    audit_logger.record(
        event_type=AuditEventType.SCENARIO_RUN_COMPLETED,
        actor=request.actor,
        entity_type="scenario",
        entity_id=scenario.scenario_id,
        message=f"Completed {scenario.name}: {response.findings_count} finding(s), ${roi.estimated_monthly_savings:,.2f} projected monthly savings.",
        severity=AuditSeverity.HIGH if roi.estimated_monthly_savings >= 10000 else AuditSeverity.WARNING,
        metadata={
            "events_count": response.events_count,
            "findings_count": response.findings_count,
            "estimated_monthly_savings": roi.estimated_monthly_savings,
            "estimated_annual_savings": roi.estimated_annual_savings,
        },
    )

    return ScenarioRunResponse(
        scenario_id=scenario.scenario_id,
        scenario_name=scenario.name,
        status="completed",
        narrative_steps=scenario.narrative_steps,
        events_count=response.events_count,
        findings_count=response.findings_count,
        seed=request.seed,
        response=response,
        roi=roi,
    )


@router.post("/execute", response_model=ScenarioRunResponse)
def execute_scenario(
    request: ScenarioRunRequest,
    settings: Settings = Depends(settings_dep),
    store: SQLiteStore = Depends(get_store),
    orchestrator: OrchestratorService = Depends(get_orchestrator),
    audit_logger: AuditLogger = Depends(get_audit_logger),
):
    # Alias for /run to support environments where URL filtering blocks that path.
    return run_scenario(request, settings, store, orchestrator, audit_logger)


@router.post("/reset")
def reset_simulation_state(
    store: SQLiteStore = Depends(get_store),
    audit_logger: AuditLogger = Depends(get_audit_logger),
):
    store.clear()
    audit_logger.record(
        event_type=AuditEventType.SCENARIO_RESET,
        actor="agentic.operator@finops.ai",
        entity_type="database",
        entity_id="local-sqlite",
        message="Reset local simulation state.",
        severity=AuditSeverity.WARNING,
    )
    return {"status": "reset", "message": "Local simulation data cleared and reset audit event recorded."}
