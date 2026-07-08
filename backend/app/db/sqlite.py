import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4

from app.models.actions import ActionDecision, RemediationResult
from app.models.audit import AuditEvent, AuditEventType, AuditSummary
from app.models.events import CostEvent
from app.models.findings import FindingRecord, FindingStatus
from app.models.metrics import RoiMetrics


class SQLiteStore:
    """Small persistence layer for local and demo workflows."""

    SNAPSHOT_TABLES = [
        "events",
        "findings",
        "actions",
        "remediation_results",
        "audit_events",
        "integration_events",
        "policy_checks",
        "memory_episodes",
        "team_preferences",
        "roi_outcomes",
        "inbox_messages",
        "trace_spans",
    ]
    GENERIC_SNAPSHOT_NAMES = {
        "",
        "manual",
        "snapshot",
        "agentic-ops-snapshot",
        "autopilot-last",
        "innovation-demo",
    }

    def __init__(self, database_path: Path):
        self.database_path = database_path
        self._lock = threading.RLock()

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        if str(self.database_path) != ":memory:":
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.database_path), check_same_thread=False)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def init_db(self) -> None:
        with self._lock, self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    source TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS findings (
                    finding_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    finding_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL,
                    estimated_monthly_waste REAL NOT NULL,
                    impact_score INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(event_id) REFERENCES events(event_id)
                );

                CREATE TABLE IF NOT EXISTS actions (
                    action_id TEXT PRIMARY KEY,
                    finding_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(finding_id) REFERENCES findings(finding_id)
                );

                CREATE TABLE IF NOT EXISTS remediation_results (
                    action_id TEXT PRIMARY KEY,
                    finding_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(action_id) REFERENCES actions(action_id),
                    FOREIGN KEY(finding_id) REFERENCES findings(finding_id)
                );

                CREATE TABLE IF NOT EXISTS audit_events (
                    audit_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    trace_id TEXT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS integration_events (
                    integration_event_id TEXT PRIMARY KEY,
                    integration TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    finding_id TEXT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS policy_checks (
                    policy_check_id TEXT PRIMARY KEY,
                    finding_id TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    message TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS memory_episodes (
                    episode_id TEXT PRIMARY KEY,
                    finding_id TEXT,
                    finding_type TEXT NOT NULL,
                    team TEXT,
                    service TEXT,
                    action_type TEXT,
                    action_status TEXT,
                    predicted_monthly_savings REAL NOT NULL DEFAULT 0,
                    realized_monthly_savings REAL NOT NULL DEFAULT 0,
                    outcome_label TEXT,
                    notes TEXT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS team_preferences (
                    team TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS roi_outcomes (
                    finding_id TEXT PRIMARY KEY,
                    action_id TEXT NOT NULL,
                    predicted_monthly_savings REAL NOT NULL,
                    realized_monthly_savings REAL NOT NULL,
                    confidence_score REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS inbox_messages (
                    message_id TEXT PRIMARY KEY,
                    channel TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS trace_spans (
                    span_id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    parent_span_id TEXT,
                    span_name TEXT NOT NULL,
                    component TEXT NOT NULL,
                    status TEXT NOT NULL,
                    duration_ms REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS simulator_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    snapshot_name TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status);
                CREATE INDEX IF NOT EXISTS idx_findings_agent ON findings(agent_name);
                CREATE INDEX IF NOT EXISTS idx_findings_event ON findings(event_id);
                CREATE INDEX IF NOT EXISTS idx_findings_type ON findings(finding_type);
                CREATE INDEX IF NOT EXISTS idx_actions_finding ON actions(finding_id);
                CREATE INDEX IF NOT EXISTS idx_actions_status ON actions(status);
                CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_events(created_at);
                CREATE INDEX IF NOT EXISTS idx_audit_event_type ON audit_events(event_type);
                CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_events(entity_type, entity_id);
                CREATE INDEX IF NOT EXISTS idx_audit_trace ON audit_events(trace_id);
                CREATE INDEX IF NOT EXISTS idx_integration_events_created ON integration_events(created_at);
                CREATE INDEX IF NOT EXISTS idx_policy_checks_finding ON policy_checks(finding_id);
                CREATE INDEX IF NOT EXISTS idx_memory_finding_type ON memory_episodes(finding_type);
                CREATE INDEX IF NOT EXISTS idx_memory_team ON memory_episodes(team);
                CREATE INDEX IF NOT EXISTS idx_roi_updated ON roi_outcomes(updated_at);
                CREATE INDEX IF NOT EXISTS idx_inbox_created ON inbox_messages(created_at);
                CREATE INDEX IF NOT EXISTS idx_trace_trace_id ON trace_spans(trace_id);
                CREATE INDEX IF NOT EXISTS idx_trace_created ON trace_spans(created_at);
                CREATE INDEX IF NOT EXISTS idx_snapshots_created ON simulator_snapshots(created_at);
                """
            )

    def save_event(self, event: CostEvent) -> None:
        payload = event.model_dump(mode="json")
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO events (event_id, event_type, source, domain, timestamp, payload)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.event_type,
                    event.source,
                    event.domain,
                    event.timestamp.isoformat(),
                    json.dumps(payload),
                ),
            )

    def save_finding_record(self, record: FindingRecord) -> None:
        finding = record.finding
        payload = record.model_dump(mode="json")
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO findings (
                    finding_id, event_id, agent_name, finding_type, severity, status,
                    estimated_monthly_waste, impact_score, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    finding.finding_id,
                    finding.event_id,
                    finding.agent_name,
                    finding.finding_type,
                    finding.severity.value,
                    finding.status.value,
                    finding.estimated_monthly_waste,
                    record.impact_score,
                    json.dumps(payload),
                ),
            )
            decision = ActionDecision.model_validate(record.action_decision)
            conn.execute(
                """
                INSERT OR REPLACE INTO actions (action_id, finding_id, action_type, status, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    decision.action_id,
                    decision.finding_id,
                    decision.action_type.value,
                    decision.status.value,
                    json.dumps(decision.model_dump(mode="json")),
                ),
            )

    def list_finding_records(self, limit: int = 100, status: str | None = None) -> list[FindingRecord]:
        query = "SELECT payload FROM findings"
        params: list[Any] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [FindingRecord.model_validate(json.loads(row["payload"])) for row in rows]

    def get_finding_record(self, finding_id: str) -> FindingRecord | None:
        with self.connect() as conn:
            row = conn.execute("SELECT payload FROM findings WHERE finding_id = ?", (finding_id,)).fetchone()
        if row is None:
            return None
        return FindingRecord.model_validate(json.loads(row["payload"]))

    def get_action_for_finding(self, finding_id: str) -> ActionDecision | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload FROM actions WHERE finding_id = ? ORDER BY updated_at DESC LIMIT 1",
                (finding_id,),
            ).fetchone()
        if row is None:
            return None
        return ActionDecision.model_validate(json.loads(row["payload"]))

    def list_related_finding_records(
        self,
        *,
        finding_id: str,
        finding_type: str,
        agent_name: str,
        limit: int = 5,
    ) -> list[FindingRecord]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT payload
                FROM findings
                WHERE finding_id != ?
                AND (finding_type = ? OR agent_name = ?)
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (finding_id, finding_type, agent_name, limit),
            ).fetchall()

        return [FindingRecord.model_validate(json.loads(row["payload"])) for row in rows]

    def update_finding_status(self, finding_id: str, status: FindingStatus) -> FindingRecord | None:
        record = self.get_finding_record(finding_id)
        if record is None:
            return None
        record.finding.status = status
        with self._lock, self.connect() as conn:
            conn.execute(
                "UPDATE findings SET status = ?, payload = ? WHERE finding_id = ?",
                (status.value, json.dumps(record.model_dump(mode="json")), finding_id),
            )
        return record

    def save_action_decision(self, decision: ActionDecision) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO actions (action_id, finding_id, action_type, status, payload, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    decision.action_id,
                    decision.finding_id,
                    decision.action_type.value,
                    decision.status.value,
                    json.dumps(decision.model_dump(mode="json")),
                ),
            )

    def save_remediation_result(self, result: RemediationResult) -> None:
        with self._lock, self.connect() as conn:
            row = conn.execute("SELECT payload FROM actions WHERE action_id = ?", (result.action_id,)).fetchone()
            if row is not None:
                decision = ActionDecision.model_validate(json.loads(row["payload"]))
                decision.status = result.status
                decision.metadata["last_remediation_result"] = result.model_dump(mode="json")
                conn.execute(
                    """
                    UPDATE actions
                    SET status = ?, payload = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE action_id = ?
                    """,
                    (result.status.value, json.dumps(decision.model_dump(mode="json")), result.action_id),
                )

            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_results (action_id, finding_id, status, payload)
                VALUES (?, ?, ?, ?)
                """,
                (
                    result.action_id,
                    result.finding_id,
                    result.status.value,
                    json.dumps(result.model_dump(mode="json")),
                ),
            )

    def save_audit_event(self, event: AuditEvent) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO audit_events (
                    audit_id, event_type, actor, entity_type, entity_id, severity,
                    message, trace_id, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.audit_id,
                    event.event_type.value,
                    event.actor,
                    event.entity_type,
                    event.entity_id,
                    event.severity.value,
                    event.message,
                    event.trace_id,
                    json.dumps(event.model_dump(mode="json")),
                    event.created_at.isoformat(),
                ),
            )

    def list_audit_events(self, limit: int = 100, event_type: str | None = None) -> list[AuditEvent]:
        query = "SELECT payload FROM audit_events"
        params: list[Any] = []
        if event_type:
            query += " WHERE event_type = ?"
            params.append(event_type)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [AuditEvent.model_validate(json.loads(row["payload"])) for row in rows]

    def list_audit_events_for_entity(self, entity_type: str, entity_id: str, limit: int = 100) -> list[AuditEvent]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT payload
                FROM audit_events
                WHERE entity_type = ? AND entity_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (entity_type, entity_id, limit),
            ).fetchall()
        return [AuditEvent.model_validate(json.loads(row["payload"])) for row in rows]

    def audit_summary(self) -> AuditSummary:
        with self.connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS count FROM audit_events").fetchone()["count"]
            rows = conn.execute("SELECT event_type, severity, created_at FROM audit_events").fetchall()

        event_types = [row["event_type"] for row in rows]
        severities = [row["severity"] for row in rows]
        last_activity = max((row["created_at"] for row in rows), default=None)

        return AuditSummary(
            total_events=total,
            approvals=event_types.count(AuditEventType.FINDING_APPROVED.value),
            rejections=event_types.count(AuditEventType.FINDING_REJECTED.value),
            remediations=event_types.count(AuditEventType.REMEDIATION_SIMULATED.value),
            decisions=event_types.count(AuditEventType.DECISION_RECORDED.value),
            simulator_runs=event_types.count(AuditEventType.SCENARIO_RUN_COMPLETED.value),
            high_risk_events=sum(1 for severity in severities if severity in {"high", "critical"}),
            last_activity_at=last_activity,
        )

    def roi_metrics(self) -> RoiMetrics:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM findings").fetchall()
            action_rows = conn.execute("SELECT action_type FROM actions").fetchall()
            roi_rows = conn.execute(
                """
                SELECT predicted_monthly_savings, realized_monthly_savings
                FROM roi_outcomes
                """
            ).fetchall()

        records = [FindingRecord.model_validate(json.loads(row["payload"])) for row in rows]
        total_estimated = sum(record.finding.estimated_monthly_waste for record in records)
        open_count = sum(1 for record in records if record.finding.status == FindingStatus.OPEN)
        action_types = [row["action_type"] for row in action_rows]
        predicted = sum(float(row["predicted_monthly_savings"]) for row in roi_rows)
        realized = sum(float(row["realized_monthly_savings"]) for row in roi_rows)
        realization_note = (
            "Closed-loop demo mode: realized savings come from simulated outcomes calibrated against past actions."
            if roi_rows
            else "No action outcomes yet. Run autopilot or approve findings to build realized-savings calibration."
        )

        return RoiMetrics(
            findings_count=len(records),
            open_findings_count=open_count,
            estimated_monthly_savings=round(total_estimated, 2),
            estimated_annual_savings=round(total_estimated * 12, 2),
            autonomous_candidates=action_types.count("autonomous"),
            soft_escalation_candidates=action_types.count("soft_escalation"),
            hitl_candidates=action_types.count("human_in_the_loop"),
            realized_monthly_savings=round(realized if roi_rows else predicted * 0.78, 2),
            realization_note=realization_note,
        )

    def save_integration_event(
        self,
        *,
        integration: str,
        event_type: str,
        status: str,
        finding_id: str | None,
        payload: dict[str, Any],
    ) -> str:
        integration_event_id = f"int_{uuid4().hex}"
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO integration_events (
                    integration_event_id, integration, event_type, status, finding_id, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    integration_event_id,
                    integration,
                    event_type,
                    status,
                    finding_id,
                    json.dumps(payload),
                    self._utc_now(),
                ),
            )
        return integration_event_id

    def list_integration_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT integration_event_id, integration, event_type, status, finding_id, payload, created_at
                FROM integration_events
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "integration_event_id": row["integration_event_id"],
                "integration": row["integration"],
                "event_type": row["event_type"],
                "status": row["status"],
                "finding_id": row["finding_id"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_latest_integration_event(
        self,
        *,
        integration: str,
        event_type: str,
        finding_id: str | None,
    ) -> dict[str, Any] | None:
        if finding_id:
            query = """
                SELECT integration_event_id, integration, event_type, status, finding_id, payload, created_at
                FROM integration_events
                WHERE integration = ? AND event_type = ? AND finding_id = ?
                ORDER BY created_at DESC
                LIMIT 1
            """
            params: tuple[Any, ...] = (integration, event_type, finding_id)
        else:
            query = """
                SELECT integration_event_id, integration, event_type, status, finding_id, payload, created_at
                FROM integration_events
                WHERE integration = ? AND event_type = ? AND finding_id IS NULL
                ORDER BY created_at DESC
                LIMIT 1
            """
            params = (integration, event_type)

        with self.connect() as conn:
            row = conn.execute(query, params).fetchone()

        if row is None:
            return None

        return {
            "integration_event_id": row["integration_event_id"],
            "integration": row["integration"],
            "event_type": row["event_type"],
            "status": row["status"],
            "finding_id": row["finding_id"],
            "payload": json.loads(row["payload"]),
            "created_at": row["created_at"],
        }

    def save_policy_check(
        self,
        *,
        finding_id: str,
        rule_id: str,
        outcome: str,
        message: str,
        payload: dict[str, Any],
    ) -> str:
        policy_check_id = f"pol_{uuid4().hex}"
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO policy_checks (
                    policy_check_id, finding_id, rule_id, outcome, message, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (policy_check_id, finding_id, rule_id, outcome, message, json.dumps(payload), self._utc_now()),
            )
        return policy_check_id

    def list_policy_checks_for_finding(self, finding_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT policy_check_id, finding_id, rule_id, outcome, message, payload, created_at
                FROM policy_checks
                WHERE finding_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (finding_id, limit),
            ).fetchall()
        return [
            {
                "policy_check_id": row["policy_check_id"],
                "finding_id": row["finding_id"],
                "rule_id": row["rule_id"],
                "outcome": row["outcome"],
                "message": row["message"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def save_memory_episode(self, payload: dict[str, Any]) -> str:
        episode_id = payload.get("episode_id") or f"mem_{uuid4().hex}"
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO memory_episodes (
                    episode_id, finding_id, finding_type, team, service, action_type, action_status,
                    predicted_monthly_savings, realized_monthly_savings, outcome_label, notes, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    payload.get("finding_id"),
                    payload.get("finding_type", "unknown"),
                    payload.get("team"),
                    payload.get("service"),
                    payload.get("action_type"),
                    payload.get("action_status"),
                    float(payload.get("predicted_monthly_savings") or 0),
                    float(payload.get("realized_monthly_savings") or 0),
                    payload.get("outcome_label"),
                    payload.get("notes"),
                    json.dumps(payload),
                    payload.get("created_at") or self._utc_now(),
                ),
            )
        return episode_id

    def list_memory_episodes(self, limit: int = 100, team: str | None = None) -> list[dict[str, Any]]:
        query = """
            SELECT episode_id, finding_id, finding_type, team, service, action_type, action_status,
                   predicted_monthly_savings, realized_monthly_savings, outcome_label, notes, payload, created_at
            FROM memory_episodes
        """
        params: list[Any] = []
        if team:
            query += " WHERE team = ?"
            params.append(team)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                "episode_id": row["episode_id"],
                "finding_id": row["finding_id"],
                "finding_type": row["finding_type"],
                "team": row["team"],
                "service": row["service"],
                "action_type": row["action_type"],
                "action_status": row["action_status"],
                "predicted_monthly_savings": row["predicted_monthly_savings"],
                "realized_monthly_savings": row["realized_monthly_savings"],
                "outcome_label": row["outcome_label"],
                "notes": row["notes"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def similar_memory(
        self,
        *,
        finding_type: str,
        team: str | None,
        service: str | None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT payload, created_at
                FROM memory_episodes
                WHERE finding_type = ?
                AND (team = ? OR ? IS NULL OR team IS NULL)
                AND (service = ? OR ? IS NULL OR service IS NULL)
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (finding_type, team, team, service, service, limit),
            ).fetchall()
        return [{**json.loads(row["payload"]), "created_at": row["created_at"]} for row in rows]

    def upsert_team_preference(self, team: str, preference: dict[str, Any]) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO team_preferences (team, payload, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(team) DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at
                """,
                (team, json.dumps(preference), self._utc_now()),
            )

    def get_team_preference(self, team: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload, updated_at FROM team_preferences WHERE team = ?",
                (team,),
            ).fetchone()
        if row is None:
            return None
        return {"team": team, "updated_at": row["updated_at"], "preference": json.loads(row["payload"])}

    def list_team_preferences(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT team, payload, updated_at FROM team_preferences ORDER BY team ASC").fetchall()
        return [
            {"team": row["team"], "updated_at": row["updated_at"], "preference": json.loads(row["payload"])}
            for row in rows
        ]

    def upsert_roi_outcome(
        self,
        *,
        finding_id: str,
        action_id: str,
        predicted_monthly_savings: float,
        realized_monthly_savings: float,
        confidence_score: float,
        payload: dict[str, Any],
    ) -> None:
        now = self._utc_now()
        with self._lock, self.connect() as conn:
            row = conn.execute("SELECT finding_id FROM roi_outcomes WHERE finding_id = ?", (finding_id,)).fetchone()
            created_at = now if row is None else conn.execute(
                "SELECT created_at FROM roi_outcomes WHERE finding_id = ?",
                (finding_id,),
            ).fetchone()["created_at"]
            conn.execute(
                """
                INSERT OR REPLACE INTO roi_outcomes (
                    finding_id, action_id, predicted_monthly_savings, realized_monthly_savings,
                    confidence_score, payload, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    finding_id,
                    action_id,
                    predicted_monthly_savings,
                    realized_monthly_savings,
                    confidence_score,
                    json.dumps(payload),
                    created_at,
                    now,
                ),
            )

    def get_roi_outcome(self, finding_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT finding_id, action_id, predicted_monthly_savings, realized_monthly_savings,
                       confidence_score, payload, created_at, updated_at
                FROM roi_outcomes
                WHERE finding_id = ?
                """,
                (finding_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "finding_id": row["finding_id"],
            "action_id": row["action_id"],
            "predicted_monthly_savings": row["predicted_monthly_savings"],
            "realized_monthly_savings": row["realized_monthly_savings"],
            "confidence_score": row["confidence_score"],
            "payload": json.loads(row["payload"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_roi_outcomes(self, limit: int = 500) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT finding_id, action_id, predicted_monthly_savings, realized_monthly_savings,
                       confidence_score, payload, created_at, updated_at
                FROM roi_outcomes
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "finding_id": row["finding_id"],
                "action_id": row["action_id"],
                "predicted_monthly_savings": row["predicted_monthly_savings"],
                "realized_monthly_savings": row["realized_monthly_savings"],
                "confidence_score": row["confidence_score"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]

    def save_inbox_message(
        self,
        *,
        channel: str,
        sender: str,
        message_type: str,
        content: str,
        payload: dict[str, Any] | None = None,
    ) -> str:
        message_id = f"msg_{uuid4().hex}"
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO inbox_messages (message_id, channel, sender, message_type, content, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (message_id, channel, sender, message_type, content, json.dumps(payload or {}), self._utc_now()),
            )
        return message_id

    def list_inbox_messages(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT message_id, channel, sender, message_type, content, payload, created_at
                FROM inbox_messages
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "message_id": row["message_id"],
                "channel": row["channel"],
                "sender": row["sender"],
                "message_type": row["message_type"],
                "content": row["content"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def save_trace_span(
        self,
        *,
        trace_id: str,
        span_name: str,
        component: str,
        duration_ms: float,
        status: str = "ok",
        parent_span_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> str:
        span_id = f"spn_{uuid4().hex}"
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO trace_spans (
                    span_id, trace_id, parent_span_id, span_name, component, status, duration_ms, payload, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    span_id,
                    trace_id,
                    parent_span_id,
                    span_name,
                    component,
                    status,
                    duration_ms,
                    json.dumps(payload or {}),
                    self._utc_now(),
                ),
            )
        return span_id

    def list_trace_spans(self, limit: int = 500, trace_id: str | None = None) -> list[dict[str, Any]]:
        query = """
            SELECT span_id, trace_id, parent_span_id, span_name, component, status, duration_ms, payload, created_at
            FROM trace_spans
        """
        params: list[Any] = []
        if trace_id:
            query += " WHERE trace_id = ?"
            params.append(trace_id)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                "span_id": row["span_id"],
                "trace_id": row["trace_id"],
                "parent_span_id": row["parent_span_id"],
                "span_name": row["span_name"],
                "component": row["component"],
                "status": row["status"],
                "duration_ms": row["duration_ms"],
                "payload": json.loads(row["payload"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    @staticmethod
    def _safe_rows(payload: dict[str, Any], table_name: str) -> list[dict[str, Any]]:
        tables = payload.get("tables", {})
        if not isinstance(tables, dict):
            return []
        rows = tables.get(table_name, [])
        if not isinstance(rows, list):
            return []
        return [row for row in rows if isinstance(row, dict)]

    @staticmethod
    def _latest_row(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
        if not rows:
            return None

        def sort_key(row: dict[str, Any]) -> str:
            created_at = row.get("created_at")
            if isinstance(created_at, str):
                return created_at
            timestamp = row.get("timestamp")
            return timestamp if isinstance(timestamp, str) else ""

        return max(rows, key=sort_key)

    @staticmethod
    def _humanize_label(value: str) -> str:
        normalized = value.replace(".", " ").replace("_", " ").replace("-", " ").strip()
        if not normalized:
            return ""
        return " ".join(part.capitalize() for part in normalized.split())

    @staticmethod
    def _trim_text(value: str, limit: int = 56) -> str:
        text = value.strip()
        if len(text) <= limit:
            return text
        return f"{text[: limit - 3].rstrip()}..."

    def _build_snapshot_metadata(self, snapshot_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        findings = self._safe_rows(payload, "findings")
        actions = self._safe_rows(payload, "actions")
        integrations = self._safe_rows(payload, "integration_events")
        inbox_messages = self._safe_rows(payload, "inbox_messages")
        traces = self._safe_rows(payload, "trace_spans")
        memory_episodes = self._safe_rows(payload, "memory_episodes")

        counts = {
            "findings": len(findings),
            "decisions": len(actions),
            "integration_updates": len(integrations),
            "inbox_messages": len(inbox_messages),
            "trace_records": len(traces),
        }

        latest_action = self._latest_row(actions)
        latest_integration = self._latest_row(integrations)
        latest_memory = self._latest_row(memory_episodes)
        command_messages = [row for row in inbox_messages if row.get("message_type") == "command"]
        latest_command = self._latest_row(command_messages)

        normalized_name = snapshot_name.strip().lower()
        latest_integration_event = str(latest_integration.get("event_type", "")) if latest_integration else ""
        latest_memory_label = str(latest_memory.get("outcome_label", "")) if latest_memory else ""

        activity_type = "state_capture"
        activity_label = "State Capture"
        detail = ""

        if (
            "autopilot" in normalized_name
            or latest_integration_event.startswith("autopilot.")
            or latest_memory_label.startswith("autopilot")
        ):
            activity_type = "autopilot_run"
            activity_label = "Autopilot Run"
            scenario_text = str(latest_memory.get("notes", "")) if latest_memory else ""
            detail = self._trim_text(scenario_text.replace("Scenario", "").strip()) if scenario_text else ""
        elif latest_command:
            activity_type = "ai_inbox_request"
            activity_label = "AI Ops Console Request"
            detail = self._trim_text(str(latest_command.get("content", "")))
        elif counts["integration_updates"] > 0 and counts["findings"] == 0 and counts["decisions"] == 0:
            activity_type = "integration_sync"
            activity_label = "Integration Sync"
            if latest_integration_event:
                detail = self._humanize_label(latest_integration_event)
        elif counts["decisions"] > 0:
            activity_type = "decision_workflow"
            activity_label = "Decision Workflow"
            if latest_action:
                action_type = self._humanize_label(str(latest_action.get("action_type", "")))
                action_status = self._humanize_label(str(latest_action.get("status", "")))
                detail = f"{action_type} ({action_status})".strip()
        elif counts["findings"] > 0:
            activity_type = "finding_analysis"
            activity_label = "Finding Analysis"
            latest_finding = self._latest_row(findings)
            if latest_finding:
                detail = self._humanize_label(str(latest_finding.get("finding_type", "")))

        display_name = f"{activity_label}: {detail}" if detail else activity_label
        if snapshot_name.strip() and normalized_name not in self.GENERIC_SNAPSHOT_NAMES:
            display_name = snapshot_name.strip()

        summary_parts: list[str] = []
        if counts["findings"]:
            summary_parts.append(f'{counts["findings"]} findings')
        if counts["decisions"]:
            summary_parts.append(f'{counts["decisions"]} decisions')
        if counts["integration_updates"]:
            summary_parts.append(f'{counts["integration_updates"]} integration updates')
        if counts["inbox_messages"]:
            summary_parts.append(f'{counts["inbox_messages"]} inbox messages')

        summary = "Includes " + ", ".join(summary_parts[:3]) if summary_parts else "No captured activity in this snapshot."

        latest_signal = ""
        if latest_integration and latest_integration_event:
            integration_name = str(latest_integration.get("integration", "")).strip()
            source_label = self._humanize_label(latest_integration_event)
            latest_signal = f"Latest update: {source_label}"
            if integration_name:
                latest_signal += f" via {integration_name}"
        elif latest_action:
            latest_signal = f'Latest decision: {self._humanize_label(str(latest_action.get("action_type", "")))}'
        elif latest_command:
            latest_signal = f'Latest request: "{self._trim_text(str(latest_command.get("content", "")), 64)}"'

        return {
            "display_name": display_name,
            "activity_type": activity_type,
            "activity_label": activity_label,
            "summary": summary,
            "latest_signal": latest_signal,
            "counts": counts,
        }

    def create_snapshot(self, snapshot_name: str, payload: dict[str, Any]) -> str:
        snapshot_id = f"snp_{uuid4().hex}"
        metadata = self._build_snapshot_metadata(snapshot_name or "", payload)
        resolved_name = snapshot_name.strip() if snapshot_name and snapshot_name.strip() else metadata["display_name"]
        if resolved_name.lower() in self.GENERIC_SNAPSHOT_NAMES:
            resolved_name = metadata["display_name"]

        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO simulator_snapshots (snapshot_id, snapshot_name, payload, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (snapshot_id, resolved_name, json.dumps(payload), self._utc_now()),
            )
        return snapshot_id

    def list_snapshots(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT snapshot_id, snapshot_name, payload, created_at
                FROM simulator_snapshots
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        snapshots: list[dict[str, Any]] = []
        for row in rows:
            payload_raw = row["payload"]
            payload: dict[str, Any] = {}
            if isinstance(payload_raw, str):
                try:
                    loaded = json.loads(payload_raw)
                    if isinstance(loaded, dict):
                        payload = loaded
                except json.JSONDecodeError:
                    payload = {}

            metadata = self._build_snapshot_metadata(str(row["snapshot_name"]), payload)
            snapshots.append(
                {
                    "snapshot_id": row["snapshot_id"],
                    "snapshot_name": row["snapshot_name"],
                    "display_name": metadata["display_name"],
                    "activity_type": metadata["activity_type"],
                    "activity_label": metadata["activity_label"],
                    "summary": metadata["summary"],
                    "latest_signal": metadata["latest_signal"],
                    "counts": metadata["counts"],
                    "created_at": row["created_at"],
                }
            )
        return snapshots

    def get_snapshot(self, snapshot_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT snapshot_id, snapshot_name, payload, created_at
                FROM simulator_snapshots
                WHERE snapshot_id = ?
                """,
                (snapshot_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "snapshot_id": row["snapshot_id"],
            "snapshot_name": row["snapshot_name"],
            "payload": json.loads(row["payload"]),
            "created_at": row["created_at"],
        }

    def export_runtime_state(self) -> dict[str, Any]:
        with self.connect() as conn:
            state: dict[str, Any] = {"version": "innovation-v1", "captured_at": self._utc_now(), "tables": {}}
            for table in self.SNAPSHOT_TABLES:
                rows = conn.execute(f"SELECT * FROM {table}").fetchall()
                state["tables"][table] = [dict(row) for row in rows]
        return state

    def restore_runtime_state(self, payload: dict[str, Any]) -> None:
        tables = payload.get("tables")
        if not isinstance(tables, dict):
            raise ValueError("Invalid snapshot payload: tables map missing")

        with self._lock, self.connect() as conn:
            for table in self.SNAPSHOT_TABLES:
                conn.execute(f"DELETE FROM {table}")

            for table in self.SNAPSHOT_TABLES:
                table_rows = tables.get(table, [])
                if not isinstance(table_rows, list) or not table_rows:
                    continue
                allowed_columns = self._table_columns(conn, table)
                if not allowed_columns:
                    continue
                columns = [column for column in allowed_columns if column in table_rows[0]]
                if not columns:
                    continue
                placeholders = ", ".join(["?"] * len(columns))
                column_sql = ", ".join(columns)
                values = [
                    tuple(row.get(column) for column in columns)
                    for row in table_rows
                    if isinstance(row, dict)
                ]
                conn.executemany(
                    f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                    values,
                )

    @staticmethod
    def _table_columns(conn: sqlite3.Connection, table: str) -> list[str]:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        return [row["name"] for row in rows]

    def clear(self) -> None:
        with self._lock, self.connect() as conn:
            conn.execute("DELETE FROM remediation_results")
            conn.execute("DELETE FROM actions")
            conn.execute("DELETE FROM findings")
            conn.execute("DELETE FROM events")
            conn.execute("DELETE FROM audit_events")
            conn.execute("DELETE FROM integration_events")
            conn.execute("DELETE FROM policy_checks")
            conn.execute("DELETE FROM memory_episodes")
            conn.execute("DELETE FROM team_preferences")
            conn.execute("DELETE FROM roi_outcomes")
            conn.execute("DELETE FROM inbox_messages")
            conn.execute("DELETE FROM trace_spans")
