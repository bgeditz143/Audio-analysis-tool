"""Deterministic scoring engine: combines rule signals + LLM sub-scores into
the overall score, final call status, and confidence. Auditable and reproducible.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.core.config import settings

# Weights for the overall score (must sum to 1.0).
OVERALL_WEIGHTS = {
    "introduction": 0.10,
    "product": 0.25,
    "engagement": 0.20,
    "completion": 0.10,
    "coverage": 0.20,
    "communication": 0.15,
}


@dataclass
class ScoringOutput:
    overall_score: int
    call_status: str          # VALID / PARTIALLY_VALID / INVALID
    confidence: int
    reason: str


def _coverage_overall(coverage: list[dict]) -> int:
    if not coverage:
        return 0
    return round(sum(c["score"] for c in coverage) / len(coverage))


def compute(
    *,
    validation: dict,        # introduction/product/engagement/completion
    quality: dict,           # communication/product_knowledge/engagement/...
    coverage: list[dict],
    compliance_alerts: list[dict],
    duration_seconds: float | None,
) -> ScoringOutput:
    coverage_score = _coverage_overall(coverage)

    components = {
        "introduction": validation.get("introduction", 0),
        "product": validation.get("product", 0),
        "engagement": validation.get("engagement", 0),
        "completion": validation.get("completion", 0),
        "coverage": coverage_score,
        "communication": quality.get("communication", 0),
    }
    overall = round(sum(components[k] * w for k, w in OVERALL_WEIGHTS.items()))

    # Critical compliance issues cap the call.
    has_critical = any(a.get("severity") == "CRITICAL" for a in compliance_alerts)
    too_short = (duration_seconds or 0) < settings.MIN_DURATION_SECONDS

    product_discussed = components["product"] >= 50
    engaged = components["engagement"] >= 50
    intro_ok = components["introduction"] >= 50

    if not product_discussed or too_short or has_critical:
        status = "INVALID"
        reason = (
            "Critical compliance violation present." if has_critical
            else "Call too short." if too_short
            else "No meaningful product discussion."
        )
    elif intro_ok and engaged and components["completion"] >= 50 and overall >= 70:
        status = "VALID"
        reason = "Product discussion completed with meaningful doctor engagement."
    else:
        status = "PARTIALLY_VALID"
        reason = "Product discussed but engagement or call structure was incomplete."

    # Confidence: how decisively signals agree, lightly penalized by missing duration.
    spread = max(components.values()) - min(components.values())
    confidence = max(40, min(99, 100 - spread // 2 - (0 if duration_seconds else 10)))

    return ScoringOutput(
        overall_score=overall, call_status=status, confidence=confidence, reason=reason
    )
