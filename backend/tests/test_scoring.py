from app.services.analysis import scoring


def _full_coverage(score=80):
    sections = ["Product Introduction", "Product Benefits", "Clinical Evidence",
                "Dosage Discussion", "Safety Information", "Competitive Differentiation",
                "Closing Statement"]
    return [{"section": s, "covered": True, "score": score} for s in sections]


def test_valid_call():
    out = scoring.compute(
        validation={"introduction": 90, "product": 85, "engagement": 80, "completion": 75},
        quality={"communication": 85, "product_knowledge": 80, "engagement": 80,
                 "objection_handling": 70, "closing": 75},
        coverage=_full_coverage(80),
        compliance_alerts=[],
        duration_seconds=300,
    )
    assert out.call_status == "VALID"
    assert out.overall_score >= 70


def test_invalid_when_no_product():
    out = scoring.compute(
        validation={"introduction": 80, "product": 10, "engagement": 60, "completion": 50},
        quality={"communication": 70, "product_knowledge": 30, "engagement": 60,
                 "objection_handling": 40, "closing": 50},
        coverage=_full_coverage(20),
        compliance_alerts=[],
        duration_seconds=300,
    )
    assert out.call_status == "INVALID"


def test_critical_compliance_caps_to_invalid():
    out = scoring.compute(
        validation={"introduction": 90, "product": 90, "engagement": 90, "completion": 90},
        quality={"communication": 90, "product_knowledge": 90, "engagement": 90,
                 "objection_handling": 90, "closing": 90},
        coverage=_full_coverage(90),
        compliance_alerts=[{"severity": "CRITICAL", "type": "OFF_LABEL"}],
        duration_seconds=300,
    )
    assert out.call_status == "INVALID"


def test_too_short_is_invalid():
    out = scoring.compute(
        validation={"introduction": 80, "product": 80, "engagement": 80, "completion": 80},
        quality={"communication": 80, "product_knowledge": 80, "engagement": 80,
                 "objection_handling": 80, "closing": 80},
        coverage=_full_coverage(80),
        compliance_alerts=[],
        duration_seconds=5,
    )
    assert out.call_status == "INVALID"
