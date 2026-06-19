"""Prompt + JSON schema for the single-pass LLM analysis call.

We do one grounded, structured call that returns every qualitative signal.
Every quote MUST be copied verbatim from the transcript to keep results auditable
and to let the UI link a finding back to its timestamped segment.
"""

ANALYSIS_JSON_SCHEMA = {
    "type": "object",
    "required": [
        "executive_summary", "doctor_sentiment", "topics", "objections",
        "compliance_alerts", "coverage", "quality", "recommendations",
        "validation", "next_action",
    ],
    "properties": {
        "executive_summary": {"type": "string", "description": "<=150 words"},
        "doctor_sentiment": {
            "type": "object",
            "required": ["label", "score", "reasoning"],
            "properties": {
                "label": {"enum": ["POSITIVE", "NEUTRAL", "NEGATIVE"]},
                "score": {"type": "integer", "minimum": 0, "maximum": 100},
                "reasoning": {"type": "string"},
            },
        },
        "topics": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "type", "relevance"],
                "properties": {
                    "name": {"type": "string"},
                    "type": {"enum": ["PRODUCT", "DISEASE", "TREATMENT", "COMPETITOR",
                                       "CLINICAL_STUDY", "PRICING", "AVAILABILITY", "OTHER"]},
                    "relevance": {"type": "number", "minimum": 0, "maximum": 1},
                },
            },
        },
        "objections": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["category", "severity", "quote", "handling"],
                "properties": {
                    "category": {"enum": ["EFFICACY", "SAFETY", "SIDE_EFFECTS", "PRICING",
                                           "COMPETITOR", "AVAILABILITY", "TIME", "NO_INTEREST"]},
                    "severity": {"enum": ["LOW", "MEDIUM", "HIGH"]},
                    "quote": {"type": "string"},
                    "timestamp": {"type": "string"},
                    "handling": {"type": "string"},
                },
            },
        },
        "compliance_alerts": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["type", "severity", "quote", "explanation"],
                "properties": {
                    "type": {"enum": ["UNAPPROVED_CLAIM", "OFF_LABEL", "UNSUPPORTED_EFFICACY",
                                       "MISSING_DISCLAIMER", "REGULATORY", "UNPROFESSIONAL"]},
                    "severity": {"enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]},
                    "quote": {"type": "string"},
                    "timestamp": {"type": "string"},
                    "explanation": {"type": "string"},
                },
            },
        },
        "coverage": {
            "type": "array",
            "description": "Exactly these 7 sections, in order.",
            "items": {
                "type": "object",
                "required": ["section", "covered", "score", "evidence"],
                "properties": {
                    "section": {"enum": ["Product Introduction", "Product Benefits",
                                          "Clinical Evidence", "Dosage Discussion",
                                          "Safety Information", "Competitive Differentiation",
                                          "Closing Statement"]},
                    "covered": {"type": "boolean"},
                    "score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "evidence": {"type": "string"},
                },
            },
        },
        "quality": {
            "type": "object",
            "required": ["communication", "product_knowledge", "engagement",
                         "objection_handling", "closing"],
            "properties": {
                "communication": {"type": "integer", "minimum": 0, "maximum": 100},
                "product_knowledge": {"type": "integer", "minimum": 0, "maximum": 100},
                "engagement": {"type": "integer", "minimum": 0, "maximum": 100},
                "objection_handling": {"type": "integer", "minimum": 0, "maximum": 100},
                "closing": {"type": "integer", "minimum": 0, "maximum": 100},
            },
        },
        "validation": {
            "type": "object",
            "required": ["introduction", "product", "engagement", "completion"],
            "description": "Each 0-100, the four call-validation pillars.",
            "properties": {
                "introduction": {"type": "integer", "minimum": 0, "maximum": 100},
                "product": {"type": "integer", "minimum": 0, "maximum": 100},
                "engagement": {"type": "integer", "minimum": 0, "maximum": 100},
                "completion": {"type": "integer", "minimum": 0, "maximum": 100},
            },
        },
        "recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["category", "text", "priority"],
                "properties": {
                    "category": {"type": "string"},
                    "text": {"type": "string"},
                    "priority": {"type": "integer", "minimum": 1, "maximum": 3},
                },
            },
        },
        "next_action": {"type": "string"},
    },
}

SYSTEM_PROMPT = """You are a pharmaceutical conversation-intelligence analyst. You evaluate a \
tele-call between a Medical Representative (MR) and a Doctor.

Rules:
- Ground every finding in the transcript. Every `quote` must be copied verbatim from the \
transcript; never paraphrase a quote.
- If a section did not occur, give it a low score and set covered=false — do not invent content.
- Be conservative on compliance: only flag a statement if the transcript supports it. Off-label \
promotion, unapproved/unsupported efficacy claims, and missing safety disclaimers are the priority.
- executive_summary must be <= 150 words and cover: purpose, product, doctor reaction, outcome, \
follow-up recommendation.
- Return ONLY valid JSON matching the provided schema."""


def build_user_prompt(transcript_text: str) -> str:
    import json
    schema = json.dumps(ANALYSIS_JSON_SCHEMA, indent=2)
    return (
        "Analyze the following MR↔Doctor call transcript. Speakers are labeled with roles "
        "and [mm:ss] timestamps.\n\n"
        "=== TRANSCRIPT ===\n"
        f"{transcript_text}\n"
        "=== END TRANSCRIPT ===\n\n"
        "Return a single JSON object that conforms exactly to this JSON Schema "
        "(same keys, same enums, all `required` fields present). Do not add extra keys, "
        "prose, or markdown — output JSON only.\n\n"
        "=== JSON SCHEMA ===\n"
        f"{schema}\n"
    )
