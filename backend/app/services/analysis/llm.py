"""LLM analysis layer — single grounded structured call to Groq.

Groq exposes an OpenAI-compatible chat API. We use JSON mode
(`response_format={"type": "json_object"}`) and embed the JSON schema in the
prompt, then validate the returned keys. The transcript passed in should already
be role-labeled and timestamped (see format_transcript_for_llm).
"""
from __future__ import annotations

import json

from functools import lru_cache

from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.services.analysis.prompts import (
    ANALYSIS_JSON_SCHEMA, SYSTEM_PROMPT, build_user_prompt,
)

_REQUIRED_TOP_KEYS = set(ANALYSIS_JSON_SCHEMA["required"])


@lru_cache
def _get_client():
    # Imported + constructed lazily so the app boots without a GROQ_API_KEY set.
    from groq import Groq
    return Groq(api_key=settings.GROQ_API_KEY)


def format_transcript_for_llm(segments: list[dict]) -> str:
    """segments: [{start_seconds, speaker_role, text}] -> '[mm:ss] ROLE: text'"""
    lines = []
    for s in segments:
        m, sec = divmod(int(s["start_seconds"]), 60)
        lines.append(f"[{m:02d}:{sec:02d}] {s['speaker_role']}: {s['text']}")
    return "\n".join(lines)


def _validate(data: dict) -> dict:
    missing = _REQUIRED_TOP_KEYS - data.keys()
    if missing:
        raise ValueError(f"LLM response missing required keys: {sorted(missing)}")
    return data


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, max=20))
def analyze_transcript(transcript_text: str) -> dict:
    resp = _get_client().chat.completions.create(
        model=settings.LLM_MODEL,
        temperature=0.2,
        max_tokens=8000,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(transcript_text)},
        ],
    )
    content = resp.choices[0].message.content
    return _validate(json.loads(content))
