from contextlib import asynccontextmanager
from dataclasses import dataclass

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.actions.decision_engine import ActionDecisionEngine
from app.actions.remediation import RemediationEngine
from app.audit.audit_logger import AuditLogger
from app.agents.cloud_cost_agent import CloudCostAgent
from app.agents.license_optimization_agent import LicenseOptimizationAgent
from app.agents.vendor_contract_agent import VendorContractAgent
from app.agents.workforce_utilization_agent import WorkforceUtilizationAgent
from app.api.routes import audit, events, findings, health, innovation, metrics, policies, simulator
from app.core.config import Settings, get_settings
from app.core.exceptions import FinOpsError
from app.core.logging import configure_logging
from app.db.sqlite import SQLiteStore
from app.memory.chroma_store import build_memory_store
from app.memory.memory_service import MemoryService
from app.orchestrator.service import OrchestratorService
from app.scoring.llm_impact_scorer import LLMImpactScorer


@dataclass
class AppComponents:
    settings: Settings
    store: SQLiteStore
    memory: MemoryService
    orchestrator: OrchestratorService
    remediation_engine: RemediationEngine
    audit_logger: AuditLogger


def build_app_components(settings: Settings | None = None) -> AppComponents:
    settings = settings or get_settings()
    store = SQLiteStore(settings.resolved_database_path)
    store.init_db()
    memory = MemoryService(build_memory_store(settings))
    scorer = LLMImpactScorer(settings)
    decision_engine = ActionDecisionEngine(settings)
    remediation_engine = RemediationEngine()
    audit_logger = AuditLogger(store)
    agents = [
        CloudCostAgent(),
        LicenseOptimizationAgent(),
        WorkforceUtilizationAgent(),
        VendorContractAgent(),
    ]
    orchestrator = OrchestratorService(
        agents=agents,
        scorer=scorer,
        decision_engine=decision_engine,
        store=store,
        memory=memory,
        audit_logger=audit_logger,
        use_langgraph=True,
    )
    return AppComponents(
        settings=settings,
        store=store,
        memory=memory,
        orchestrator=orchestrator,
        remediation_engine=remediation_engine,
        audit_logger=audit_logger,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    components = build_app_components(settings)
    app.state.settings = components.settings
    app.state.store = components.store
    app.state.memory = components.memory
    app.state.orchestrator = components.orchestrator
    app.state.remediation_engine = components.remediation_engine
    app.state.audit_logger = components.audit_logger
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0-sprint1",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(FinOpsError)
    async def finops_exception_handler(request: Request, exc: FinOpsError):
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})

    app.include_router(health.router)
    app.include_router(events.router, prefix=settings.api_v1_prefix)
    app.include_router(findings.router, prefix=settings.api_v1_prefix)
    app.include_router(metrics.router, prefix=settings.api_v1_prefix)
    app.include_router(policies.router, prefix=settings.api_v1_prefix)
    app.include_router(audit.router, prefix=settings.api_v1_prefix)
    app.include_router(simulator.router, prefix=settings.api_v1_prefix)
    app.include_router(innovation.router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
