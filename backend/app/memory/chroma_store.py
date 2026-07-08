import logging
from typing import Any, Protocol

from app.core.config import Settings
from app.models.findings import FindingRecord

logger = logging.getLogger(__name__)


class MemoryStore(Protocol):
    def add_finding(self, record: FindingRecord) -> None: ...
    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]: ...


class NoOpMemoryStore:
    def add_finding(self, record: FindingRecord) -> None:
        return None

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        return []


class ChromaMemoryStore:
    """Chroma-backed memory for findings and outcomes.

    Chroma is imported lazily so the core API can still run in environments
    where the vector database dependency is intentionally disabled.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        try:
            import chromadb
        except Exception as exc:  # pragma: no cover - depends on optional package
            logger.warning("Chroma unavailable; falling back to no-op memory: %s", exc)
            self.client = None
            self.collection = None
            return

        try:
            if settings.chroma_mode == "http":
                self.client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
            else:
                settings.resolved_chroma_path.mkdir(parents=True, exist_ok=True)
                self.client = chromadb.PersistentClient(path=str(settings.resolved_chroma_path))

            self.collection = self.client.get_or_create_collection(name=settings.chroma_collection)
        except Exception as exc:  # pragma: no cover - depends on runtime service
            logger.warning("Chroma initialization failed; falling back to no-op memory: %s", exc)
            self.client = None
            self.collection = None

    def add_finding(self, record: FindingRecord) -> None:
        if self.collection is None:
            return

        finding = record.finding
        document = (
            f"{finding.title}\n{finding.description}\n"
            f"Agent: {finding.agent_name}\nType: {finding.finding_type}\n"
            f"Team: {finding.team}\nService: {finding.service}\n"
            f"Waste: {finding.estimated_monthly_waste}\n"
            f"Decision: {record.action_decision.get('action_type')}"
        )
        metadata = {
            "finding_id": finding.finding_id,
            "event_id": finding.event_id,
            "agent_name": finding.agent_name,
            "finding_type": finding.finding_type,
            "severity": finding.severity.value,
            "impact_score": record.impact_score,
            "team": finding.team or "unknown",
            "service": finding.service or "unknown",
        }
        try:
            self.collection.upsert(ids=[finding.finding_id], documents=[document], metadatas=[metadata])
        except Exception as exc:  # pragma: no cover - depends on vector runtime
            logger.warning("Could not write finding to memory: %s", exc)

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if self.collection is None:
            return []
        try:
            result = self.collection.query(query_texts=[query], n_results=limit)
        except Exception as exc:  # pragma: no cover
            logger.warning("Memory search failed: %s", exc)
            return []

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0] if result.get("distances") else [None] * len(documents)
        return [
            {"document": document, "metadata": metadata, "distance": distance}
            for document, metadata, distance in zip(documents, metadatas, distances)
        ]


def build_memory_store(settings: Settings) -> MemoryStore:
    if not settings.enable_chroma:
        return NoOpMemoryStore()
    store = ChromaMemoryStore(settings)
    if getattr(store, "collection", None) is None:
        return NoOpMemoryStore()
    return store
