from abc import ABC, abstractmethod

from app.models.events import CostEvent
from app.models.findings import Finding


class BaseAgent(ABC):
    name: str

    @abstractmethod
    def analyze(self, event: CostEvent) -> list[Finding]:
        raise NotImplementedError
