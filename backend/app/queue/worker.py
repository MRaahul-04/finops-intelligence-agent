import json

from app.main import build_app_components
from app.models.events import CostEvent


def process_event_job(event_payload: str):
    components = build_app_components()
    event = CostEvent.model_validate(json.loads(event_payload))
    return components.orchestrator.process_event(event).model_dump(mode="json")
