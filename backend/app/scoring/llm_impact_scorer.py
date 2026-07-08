import json
import logging
from typing import Any

from app.core.config import Settings
from app.models.findings import Finding
from app.scoring.impact_scorer import DeterministicImpactScorer, ImpactAssessment

logger = logging.getLogger(__name__)


class LLMImpactScorer:
    """Optional OpenAI-based scorer with deterministic fallback.

    The deterministic scorer is always computed first. The LLM can provide
    richer rationale and business context, but cannot exceed guardrail decisions
    made by the action engine.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.fallback = DeterministicImpactScorer()

    def score(self, finding: Finding, related_memory: list[dict[str, Any]] | None = None) -> ImpactAssessment:
        baseline = self.fallback.score(finding)
        if not self.settings.enable_openai_scoring or not self.settings.openai_api_key:
            return baseline

        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover - optional dependency
            logger.warning("OpenAI SDK unavailable; using deterministic impact score: %s", exc)
            return baseline

        client = OpenAI(api_key=self.settings.openai_api_key.get_secret_value())
        prompt = {
            "task": "Assess FinOps cost leak impact. Return strict JSON only.",
            "baseline": baseline.model_dump(),
            "finding": finding.model_dump(mode="json"),
            "related_memory": related_memory or [],
            "schema": {
                "impact_score": "integer 0-100",
                "priority": "low|medium|high|critical",
                "rationale": "brief audit-safe explanation",
                "business_risk": "brief risk statement",
                "confidence": "float 0-1",
            },
        }

        try:  # pragma: no cover - requires network and valid key
            response = client.responses.create(
                model=self.settings.openai_model,
                input=json.dumps(prompt),
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "impact_assessment",
                        "schema": ImpactAssessment.model_json_schema(),
                        "strict": True,
                    }
                },
            )
            raw_text = response.output_text
            candidate = ImpactAssessment.model_validate_json(raw_text)
            return self._merge_with_baseline(candidate, baseline)
        except Exception as exc:
            logger.warning("LLM impact scoring failed; using deterministic score: %s", exc)
            return baseline

    @staticmethod
    def _merge_with_baseline(candidate: ImpactAssessment, baseline: ImpactAssessment) -> ImpactAssessment:
        # Guardrail: let the LLM explain context, but do not reduce a high-risk baseline by more than 10 points.
        min_allowed = max(baseline.impact_score - 10, 0)
        max_allowed = min(baseline.impact_score + 10, 100)
        score = min(max(candidate.impact_score, min_allowed), max_allowed)
        return ImpactAssessment(
            impact_score=score,
            priority=candidate.priority,
            rationale=candidate.rationale,
            business_risk=candidate.business_risk,
            confidence=min(candidate.confidence, baseline.confidence + 0.05),
        )
