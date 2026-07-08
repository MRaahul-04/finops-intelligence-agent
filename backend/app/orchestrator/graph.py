import logging
from typing import Callable

from app.orchestrator.state import OrchestratorState

logger = logging.getLogger(__name__)


def build_langgraph_or_none(
    analyze_node: Callable[[OrchestratorState], OrchestratorState],
    score_node: Callable[[OrchestratorState], OrchestratorState],
    persist_node: Callable[[OrchestratorState], OrchestratorState],
):
    """Build a LangGraph workflow when langgraph is installed.

    The orchestrator service can run without LangGraph so local demos and tests
    do not fail if the dependency is not available. The node boundaries match
    the future durable workflow design.
    """
    try:
        from langgraph.graph import END, START, StateGraph
    except Exception as exc:  # pragma: no cover - optional dependency
        logger.info("LangGraph unavailable; using procedural orchestrator: %s", exc)
        return None

    workflow = StateGraph(OrchestratorState)
    workflow.add_node("analyze", analyze_node)
    workflow.add_node("score", score_node)
    workflow.add_node("persist", persist_node)
    workflow.add_edge(START, "analyze")
    workflow.add_edge("analyze", "score")
    workflow.add_edge("score", "persist")
    workflow.add_edge("persist", END)
    return workflow.compile()
