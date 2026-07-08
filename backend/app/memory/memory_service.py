from typing import Any

from app.memory.chroma_store import MemoryStore
from app.models.findings import FindingRecord


class MemoryService:
    def __init__(self, store: MemoryStore):
        self.store = store

    def remember_finding(self, record: FindingRecord) -> None:
        self.store.add_finding(record)

    def related_findings(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        return self.store.search(query=query, limit=limit)
