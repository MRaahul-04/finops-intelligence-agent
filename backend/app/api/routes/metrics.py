from fastapi import APIRouter, Depends

from app.api.deps import get_store, require_api_key
from app.db.sqlite import SQLiteStore
from app.models.metrics import RoiMetrics

router = APIRouter(prefix="/metrics", tags=["metrics"], dependencies=[Depends(require_api_key)])


@router.get("/roi", response_model=RoiMetrics)
def roi_metrics(store: SQLiteStore = Depends(get_store)):
    return store.roi_metrics()
