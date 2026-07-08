import json
from fastapi import APIRouter, Depends

from app.api.deps import require_api_key, settings_dep
from app.core.config import Settings

router = APIRouter(prefix="/policies", tags=["policies"], dependencies=[Depends(require_api_key)])


@router.get("")
def get_policies(settings: Settings = Depends(settings_dep)):
    policy_path = settings.resolved_data_dir / "policies.json"
    if not policy_path.exists():
        return {"policies": []}
    with policy_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
