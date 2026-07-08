from pydantic import BaseModel, Field

from app.models.findings import Finding, Severity


class ImpactAssessment(BaseModel):
    impact_score: int = Field(ge=0, le=100)
    priority: str
    rationale: str
    business_risk: str
    confidence: float = Field(ge=0, le=1)


class DeterministicImpactScorer:
    """Explainable scoring baseline.

    LLM scoring can enrich this result, but deterministic scoring remains the
    source of truth for guardrails and auditability.
    """

    def score(self, finding: Finding) -> ImpactAssessment:
        score = 0
        waste = finding.estimated_monthly_waste

        if waste >= 10000:
            score += 45
        elif waste >= 5000:
            score += 38
        elif waste >= 1000:
            score += 28
        elif waste >= 500:
            score += 20
        else:
            score += 10

        if finding.confidence >= 0.9:
            score += 25
        elif finding.confidence >= 0.8:
            score += 20
        elif finding.confidence >= 0.7:
            score += 14
        else:
            score += 8

        severity_points = {
            Severity.CRITICAL: 25,
            Severity.HIGH: 20,
            Severity.MEDIUM: 12,
            Severity.LOW: 6,
        }
        score += severity_points[finding.severity]

        if finding.environment == "production":
            score += 8
        if finding.requires_approval:
            score += 5
        if not finding.reversible:
            score += 5

        impact_score = min(score, 100)
        if impact_score >= 85:
            priority = "critical"
        elif impact_score >= 65:
            priority = "high"
        elif impact_score >= 40:
            priority = "medium"
        else:
            priority = "low"

        risk_parts = []
        if finding.environment == "production":
            risk_parts.append("production impact possible")
        if not finding.reversible:
            risk_parts.append("action is not safely reversible")
        if finding.estimated_monthly_waste >= 5000:
            risk_parts.append("material monthly cost exposure")
        business_risk = "; ".join(risk_parts) if risk_parts else "low operational risk"

        rationale = (
            f"Score combines monthly waste ${waste:,.2f}, confidence {finding.confidence:.2f}, "
            f"severity {finding.severity.value}, environment {finding.environment or 'unknown'}, "
            f"and reversibility {finding.reversible}."
        )

        return ImpactAssessment(
            impact_score=impact_score,
            priority=priority,
            rationale=rationale,
            business_risk=business_risk,
            confidence=finding.confidence,
        )
