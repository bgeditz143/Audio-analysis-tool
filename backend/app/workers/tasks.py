"""End-to-end analysis pipeline (Celery task).

Steps: load audio -> transcribe+diarize (ElevenLabs) -> map roles ->
LLM analysis (Groq) -> scoring engine -> persist embedded transcript+analysis
into the call document -> audit.
"""
from __future__ import annotations

from app.db import mongo
from app.models import ProcessingStatus, CallStatus, utcnow, new_audit
from app.services import storage
from app.services.transcription import transcribe, map_speaker_roles
from app.services.analysis.llm import analyze_transcript, format_transcript_for_llm
from app.services.analysis import scoring
from app.workers.celery_app import celery


@celery.task(name="analyze_call", bind=True, max_retries=2, default_retry_delay=30)
def analyze_call(self, call_id: str) -> str:
    calls = mongo.calls()
    call = calls.find_one({"_id": call_id})
    if not call:
        return "call-not-found"

    calls.update_one({"_id": call_id},
                     {"$set": {"processing_status": ProcessingStatus.PROCESSING.value,
                               "updated_at": utcnow()}})
    try:
        # 1. Transcription + diarization
        audio = storage.download_bytes(call["storage_key"])
        tr = transcribe(audio, call["mime_type"])
        roles = map_speaker_roles(tr.utterances)

        speakers = [
            {"label": label, "role": roles.get(label, "UNKNOWN"),
             "role_confidence": 0.7 if roles else 0.0}
            for label in {u.speaker for u in tr.utterances}
        ]
        segments = [
            {"start_seconds": u.start, "end_seconds": u.end,
             "speaker_role": roles.get(u.speaker, "UNKNOWN"), "text": u.text}
            for u in tr.utterances
        ]
        transcript_doc = {
            "language": tr.language, "full_text": tr.full_text,
            "provider": "elevenlabs", "speakers": speakers, "segments": segments,
        }

        # 2. LLM analysis (Groq)
        result = analyze_transcript(format_transcript_for_llm(segments))

        # 3. Scoring engine
        score = scoring.compute(
            validation=result["validation"],
            quality=result["quality"],
            coverage=result["coverage"],
            compliance_alerts=result["compliance_alerts"],
            duration_seconds=call.get("duration_seconds"),
        )
        coverage_score = round(
            sum(c["score"] for c in result["coverage"]) / max(len(result["coverage"]), 1)
        )

        analysis_doc = {
            "executive_summary": result["executive_summary"],
            "status_reason": score.reason,
            "next_action": result["next_action"],
            "validation": result["validation"],
            "quality": result["quality"],
            "coverage_score": coverage_score,
            "topics": result["topics"],
            "sentiment": result["doctor_sentiment"],
            "objections": result["objections"],
            "compliance_alerts": result["compliance_alerts"],
            "coverage": result["coverage"],
            "recommendations": sorted(result["recommendations"], key=lambda r: r["priority"]),
            "raw": result,
        }

        # 4. Persist everything atomically on the call document
        calls.update_one({"_id": call_id}, {"$set": {
            "transcript": transcript_doc,
            "analysis": analysis_doc,
            "processing_status": ProcessingStatus.COMPLETED.value,
            "call_status": score.call_status,
            "confidence": score.confidence,
            "overall_score": score.overall_score,
            "updated_at": utcnow(),
        }})
        mongo.audit_logs().insert_one(new_audit(
            actor_id=call["uploader_id"], call_id=call_id, action="ANALYSIS_COMPLETED",
            detail={"status": score.call_status, "overall": score.overall_score}))
        return "completed"

    except Exception as exc:  # noqa: BLE001
        calls.update_one({"_id": call_id},
                         {"$set": {"processing_status": ProcessingStatus.FAILED.value,
                                   "error": str(exc), "updated_at": utcnow()}})
        mongo.audit_logs().insert_one(new_audit(
            actor_id=call["uploader_id"], call_id=call_id, action="ANALYSIS_FAILED",
            detail={"error": str(exc)}))
        raise self.retry(exc=exc)
