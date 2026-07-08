import logging
from time import perf_counter
from uuid import uuid4

from app.actions.decision_engine import ActionDecisionEngine
from app.audit.audit_logger import AuditLogger
from app.agents.base import BaseAgent
from app.memory.memory_service import MemoryService
from app.models.actions import ActionDecision, ActionType
from app.models.audit import AuditEventType, AuditSeverity
from app.models.events import CostEvent, ProcessEventResponse
from app.models.findings import Finding, FindingRecord
from app.orchestrator.graph import build_langgraph_or_none
from app.orchestrator.state import OrchestratorState
from app.scoring.llm_impact_scorer import LLMImpactScorer
from app.scoring.impact_scorer import ImpactAssessment
from app.db.sqlite import SQLiteStore

logger = logging.getLogger(__name__)


class OrchestratorService:
    def __init__(
        self,
        agents: list[BaseAgent],
        scorer: LLMImpactScorer,
        decision_engine: ActionDecisionEngine,
        store: SQLiteStore,
        memory: MemoryService,
        audit_logger: AuditLogger | None = None,
        use_langgraph: bool = True,
    ):
        self.agents = agents
        self.scorer = scorer
        self.decision_engine = decision_engine
        self.store = store
        self.memory = memory
        self.audit_logger = audit_logger
        self.graph = build_langgraph_or_none(self._analyze_node, self._score_node, self._persist_node) if use_langgraph else None

    def process_event(self, event: CostEvent) -> ProcessEventResponse:
        trace_id = f"trc_{uuid4().hex}"
        state: OrchestratorState = {"trace_id": trace_id, "event": event, "metadata": {}}

        if self.graph is not None:
            final_state = self.graph.invoke(state)
        else:
            final_state = self._persist_node(self._score_node(self._analyze_node(state)))

        records = final_state.get("records", [])
        logger.info(
            "Processed event",
            extra={"extra": {"event_id": event.event_id, "findings_count": len(records), "trace_id": trace_id}},
        )
        if self.audit_logger is not None:
            self.audit_logger.record(
                event_type=AuditEventType.EVENT_INGESTED,
                entity_type="event",
                entity_id=event.event_id,
                message=f"Processed {event.domain} event and generated {len(records)} finding(s).",
                severity=AuditSeverity.INFO,
                trace_id=trace_id,
                metadata={"domain": event.domain, "event_type": event.event_type, "findings_count": len(records)},
            )
            for record in records:
                action_type = record.action_decision.get("action_type")
                self.audit_logger.record(
                    event_type=AuditEventType.FINDING_CREATED,
                    entity_type="finding",
                    entity_id=record.finding.finding_id,
                    message=f"{record.finding.agent_name} created {record.finding.severity.value} finding: {record.finding.title}",
                    severity=AuditSeverity.HIGH if record.impact_score >= 80 else AuditSeverity.WARNING,
                    trace_id=trace_id,
                    metadata={
                        "agent_name": record.finding.agent_name,
                        "impact_score": record.impact_score,
                        "estimated_monthly_waste": record.finding.estimated_monthly_waste,
                        "action_type": record.action_decision.get("action_type"),
                    },
                )
                decision_severity = (
                    AuditSeverity.HIGH
                    if action_type == ActionType.HUMAN_IN_THE_LOOP.value
                    else AuditSeverity.WARNING
                    if action_type == ActionType.SOFT_ESCALATION.value
                    else AuditSeverity.INFO
                )
                self.audit_logger.record(
                    event_type=AuditEventType.DECISION_RECORDED,
                    entity_type="finding",
                    entity_id=record.finding.finding_id,
                    message=f"Decision set to {action_type}.",
                    severity=decision_severity,
                    trace_id=trace_id,
                    metadata={
                        "action_type": action_type,
                        "decision_reason": record.action_decision.get("reason"),
                        "next_step": record.action_decision.get("next_step"),
                        "risk_notes": record.action_decision.get("risk_notes", []),
                    },
                )
        return ProcessEventResponse(
            event_id=event.event_id,
            status="processed",
            findings_count=len(records),
            findings=[record.model_dump(mode="json") for record in records],
            trace_id=trace_id,
        )

    def _analyze_node(self, state: OrchestratorState) -> OrchestratorState:
        event = state["event"]
        trace_id = state["trace_id"]
        node_started = perf_counter()
        findings: list[Finding] = []
        for agent in self._route_agents(event):
            agent_started = perf_counter()
            try:
                agent_findings = agent.analyze(event)
                findings.extend(agent_findings)
                self.store.save_trace_span(
                    trace_id=trace_id,
                    span_name=f"agent.analyze.{agent.name}",
                    component=agent.name,
                    duration_ms=round((perf_counter() - agent_started) * 1000, 2),
                    payload={"event_id": event.event_id, "findings_generated": len(agent_findings)},
                )
            except Exception as exc:
                self.store.save_trace_span(
                    trace_id=trace_id,
                    span_name=f"agent.analyze.{agent.name}",
                    component=agent.name,
                    status="error",
                    duration_ms=round((perf_counter() - agent_started) * 1000, 2),
                    payload={"event_id": event.event_id, "error": str(exc)},
                )
                logger.exception("Agent failed", extra={"extra": {"agent": agent.name, "event_id": event.event_id, "error": str(exc)}})
        state["findings"] = self._deduplicate_findings(findings)
        self.store.save_trace_span(
            trace_id=trace_id,
            span_name="orchestrator.analyze",
            component="orchestrator",
            duration_ms=round((perf_counter() - node_started) * 1000, 2),
            payload={"event_id": event.event_id, "findings_after_dedupe": len(state["findings"])},
        )
        return state

    def _score_node(self, state: OrchestratorState) -> OrchestratorState:
        trace_id = state["trace_id"]
        node_started = perf_counter()
        findings = state.get("findings", [])
        impacts: list[ImpactAssessment] = []
        records: list[FindingRecord] = []

        for finding in findings:
            started = perf_counter()
            memory_query = f"{finding.finding_type} {finding.team or ''} {finding.service or ''}"
            related = self.memory.related_findings(memory_query, limit=3)
            episodic_related = self.store.similar_memory(
                finding_type=finding.finding_type,
                team=finding.team,
                service=finding.service,
                limit=3,
            )
            impact = self.scorer.score(finding, related_memory=related)
            decision = self.decision_engine.decide(finding, impact)
            team_preference = self.store.get_team_preference(finding.team) if finding.team else None
            if team_preference is not None:
                preference = team_preference.get("preference", {})
                decision.metadata["team_preference"] = preference
                if preference.get("force_hitl") and decision.action_type != ActionType.HUMAN_IN_THE_LOOP:
                    decision.action_type = ActionType.HUMAN_IN_THE_LOOP
                    decision.reason = "Team preference policy escalated action to human review."
                    decision.next_step = "Route to team-defined HITL approver group."
                    decision.risk_notes.append("Team preference forced HITL")

            decision.metadata["business_risk"] = impact.business_risk
            decision.metadata["impact_rationale"] = impact.rationale
            decision.metadata["memory"] = {
                "query": memory_query,
                "related_count": len(related),
                "related": self._memory_snapshot(related),
                "episodic_related_count": len(episodic_related),
                "episodic_related": episodic_related,
            }
            for check in decision.metadata.get("policy_checks", []):
                self.store.save_policy_check(
                    finding_id=finding.finding_id,
                    rule_id=check.get("rule_id", "unknown_rule"),
                    outcome=check.get("outcome", "pass"),
                    message=check.get("message", ""),
                    payload={"finding_type": finding.finding_type, "impact_score": impact.impact_score},
                )
            impacts.append(impact)
            records.append(
                FindingRecord(
                    finding=finding,
                    impact_score=impact.impact_score,
                    impact_rationale=impact.rationale,
                    action_decision=decision.model_dump(mode="json"),
                )
            )
            self.store.save_trace_span(
                trace_id=trace_id,
                span_name="orchestrator.score.finding",
                component="scoring",
                duration_ms=round((perf_counter() - started) * 1000, 2),
                payload={
                    "finding_id": finding.finding_id,
                    "impact_score": impact.impact_score,
                    "action_type": decision.action_type.value,
                },
            )

        state["impact_assessments"] = impacts
        state["records"] = records
        self.store.save_trace_span(
            trace_id=trace_id,
            span_name="orchestrator.score",
            component="orchestrator",
            duration_ms=round((perf_counter() - node_started) * 1000, 2),
            payload={"findings_scored": len(records)},
        )
        return state

    def _persist_node(self, state: OrchestratorState) -> OrchestratorState:
        event = state["event"]
        trace_id = state["trace_id"]
        node_started = perf_counter()
        self.store.save_event(event)
        for record in state.get("records", []):
            self.store.save_finding_record(record)
            self.memory.remember_finding(record)
            decision = ActionDecision.model_validate(record.action_decision)
            self.store.save_memory_episode(
                {
                    "finding_id": record.finding.finding_id,
                    "finding_type": record.finding.finding_type,
                    "team": record.finding.team,
                    "service": record.finding.service,
                    "action_type": decision.action_type.value,
                    "action_status": decision.status.value,
                    "predicted_monthly_savings": record.finding.estimated_monthly_waste,
                    "realized_monthly_savings": 0,
                    "outcome_label": "proposed",
                    "notes": "Initial decision captured by orchestrator.",
                }
            )
            self.store.save_trace_span(
                trace_id=trace_id,
                span_name="orchestrator.persist.finding",
                component="persistence",
                duration_ms=0.5,
                payload={"finding_id": record.finding.finding_id},
            )
        self.store.save_trace_span(
            trace_id=trace_id,
            span_name="orchestrator.persist",
            component="orchestrator",
            duration_ms=round((perf_counter() - node_started) * 1000, 2),
            payload={"records_persisted": len(state.get("records", [])), "event_id": event.event_id},
        )
        return state

    def _route_agents(self, event: CostEvent) -> list[BaseAgent]:
        if event.domain == "unknown":
            return self.agents
        return [agent for agent in self.agents if event.domain in agent.name]

    @staticmethod
    def _deduplicate_findings(findings: list[Finding]) -> list[Finding]:
        seen: set[str] = set()
        deduped: list[Finding] = []
        for finding in findings:
            key = finding.dedupe_key()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(finding)
        return deduped

    @staticmethod
    def _memory_snapshot(related: list[dict]) -> list[dict]:
        snapshot: list[dict] = []
        for item in related:
            metadata = item.get("metadata", {}) if isinstance(item, dict) else {}
            snapshot.append(
                {
                    "finding_id": metadata.get("finding_id"),
                    "agent_name": metadata.get("agent_name"),
                    "finding_type": metadata.get("finding_type"),
                    "impact_score": metadata.get("impact_score"),
                    "distance": item.get("distance") if isinstance(item, dict) else None,
                }
            )
        return snapshot
