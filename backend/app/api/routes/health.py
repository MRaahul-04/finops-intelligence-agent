from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/healthz")
def healthz():
    return {"status": "ok"}


@router.get("/readyz")
def readyz(request: Request):
    store_ready = hasattr(request.app.state, "store")
    orchestrator_ready = hasattr(request.app.state, "orchestrator")
    return {"status": "ready" if store_ready and orchestrator_ready else "not_ready"}
