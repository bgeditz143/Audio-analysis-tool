"""ElevenLabs Scribe-backed transcription + diarization.

The Scribe model returns word-level items each tagged with a `speaker_id` and
timestamps. We group consecutive same-speaker words into utterances, then map
speaker ids to MR / DOCTOR roles heuristically.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

from elevenlabs.client import ElevenLabs

from app.core.config import settings


@dataclass
class Utterance:
    speaker: str          # diarization label, e.g. "speaker_0"
    start: float
    end: float
    text: str


@dataclass
class TranscriptionResult:
    full_text: str
    language: str
    utterances: list[Utterance] = field(default_factory=list)
    raw: dict = field(default_factory=dict)


def _group_words_into_utterances(words: list) -> list[Utterance]:
    """words: ElevenLabs word items with .text/.start/.end/.speaker_id/.type"""
    utterances: list[Utterance] = []
    cur: Utterance | None = None
    for w in words:
        wtype = getattr(w, "type", "word")
        text = getattr(w, "text", "") or ""
        speaker = getattr(w, "speaker_id", None) or "speaker_0"
        start = getattr(w, "start", None)
        end = getattr(w, "end", None)

        if wtype == "spacing":
            if cur is not None:
                cur.text += text
            continue

        if cur is None or cur.speaker != speaker:
            cur = Utterance(speaker=speaker, start=float(start or 0.0),
                            end=float(end or 0.0), text=text)
            utterances.append(cur)
        else:
            cur.text += text
            cur.end = float(end or cur.end)
    # tidy whitespace
    for u in utterances:
        u.text = u.text.strip()
    return [u for u in utterances if u.text]


def transcribe(audio: bytes, mime_type: str) -> TranscriptionResult:
    client = ElevenLabs(api_key=settings.ELEVENLABS_API_KEY)
    result = client.speech_to_text.convert(
        file=io.BytesIO(audio),
        model_id=settings.STT_MODEL,        # "scribe_v1"
        diarize=True,
        timestamps_granularity="word",
        tag_audio_events=False,
    )
    full_text = getattr(result, "text", "") or ""
    language = getattr(result, "language_code", "en") or "en"
    words = getattr(result, "words", []) or []
    utterances = _group_words_into_utterances(words)

    raw = result.dict() if hasattr(result, "dict") else {}
    return TranscriptionResult(
        full_text=full_text, language=language, utterances=utterances, raw=raw
    )


def map_speaker_roles(utterances: list[Utterance]) -> dict[str, str]:
    """Heuristic role mapping: whoever introduces themselves / a company first is
    the MR; the other is the DOCTOR. The LLM layer can override if needed.
    """
    intro_markers = ("i am", "i'm", "this is", "from", "pharma", "representative", "calling")
    scores: dict[str, int] = {}
    for u in utterances[:8]:  # introductions happen early
        low = u.text.lower()
        scores.setdefault(u.speaker, 0)
        scores[u.speaker] += sum(1 for m in intro_markers if m in low)

    speakers = {u.speaker for u in utterances}
    if not scores or not speakers:
        return {sp: "UNKNOWN" for sp in speakers}
    mr_speaker = max(scores, key=scores.get)
    return {sp: ("MR" if sp == mr_speaker else "DOCTOR") for sp in speakers}
