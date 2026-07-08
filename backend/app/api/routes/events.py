from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_orchestrator, require_api_key, settings_dep
from app.core.config import Settings
from app.core.exceptions import QueueUnavailableError
from app.models.events import BulkProcessEventResponse, CostEvent, ProcessEventResponse
from app.orchestrator.service import OrchestratorService
from app.queue.redis_queue import RedisEventQueue

router = APIRouter(prefix="/events", tags=["events"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=ProcessEventResponse)
def ingest_event(
    event: CostEvent,
    mode: str = Query(default="sync", pattern="^(sync|queue)$"),
    orchestrator: OrchestratorService = Depends(get_orchestrator),
    settings: Settings = Depends(settings_dep),
):
    if mode == "sync":
        return orchestrator.process_event(event)

    try:
        queue = RedisEventQueue(settings)
        job_id = queue.enqueue_event(event)
    except QueueUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return ProcessEventResponse(
        event_id=event.event_id,
        status="queued",
        findings_count=0,
        findings=[],
        trace_id=job_id,
    )


@router.post("/bulk", response_model=BulkProcessEventResponse)
def ingest_events_bulk(
    events: list[CostEvent],
    orchestrator: OrchestratorService = Depends(get_orchestrator),
):
    results = [orchestrator.process_event(event) for event in events]
    return BulkProcessEventResponse(
        status="processed",
        events_count=len(events),
        findings_count=sum(result.findings_count for result in results),
        results=results,
    )
