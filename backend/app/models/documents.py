"""MongoDB document shapes + factory helpers.

Documents are plain dicts stored via PyMongo. These Pydantic models exist for
validation/typing at the boundaries; the persisted shape mirrors them. String
UUIDs are used as `_id`. Analysis results are embedded in the `calls` document
because they are 1:1 with a call and always read together (idiomatic MongoDB).

Shape of a `calls` document:
{
  _id, uploader_id, filename, storage_key, mime_type, size_bytes,
  duration_seconds, doctor_name, processing_status, call_status,
  confidence, overall_score, error, created_at, updated_at,
  transcript: {
     language, full_text, provider,
     speakers:  [{ label, role, role_confidence }],
     segments:  [{ start_seconds, end_seconds, speaker_role, text }]
  },
  analysis: {
     executive_summary, status_reason, next_action,
     validation: { introduction, product, engagement, completion },
     quality:    { communication, product_knowledge, engagement,
                   objection_handling, closing },
     coverage_score, topics: [{ name, type, relevance }],
     sentiment:  { label, score, reasoning },
     objections: [{ category, severity, quote, timestamp, handling }],
     compliance_alerts: [{ type, severity, quote, timestamp, explanation }],
     coverage:   [{ section, covered, score, evidence }],
     recommendations: [{ category, text, priority }],
     raw: { ... full LLM payload, kept for audit }
  }
}
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.models.enums import Role, ProcessingStatus


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_user(*, email: str, full_name: str, hashed_password: str,
             role: Role = Role.MR, manager_id: str | None = None) -> dict:
    return {
        "_id": new_id(),
        "email": email,
        "full_name": full_name,
        "hashed_password": hashed_password,
        "role": role.value,
        "manager_id": manager_id,
        "is_active": True,
        "created_at": utcnow(),
    }


def new_call(*, uploader_id: str, filename: str, storage_key: str, mime_type: str,
             size_bytes: int, duration_seconds: float | None,
             doctor_name: str | None) -> dict:
    now = utcnow()
    return {
        "_id": new_id(),
        "uploader_id": uploader_id,
        "filename": filename,
        "storage_key": storage_key,
        "mime_type": mime_type,
        "size_bytes": size_bytes,
        "duration_seconds": duration_seconds,
        "doctor_name": doctor_name,
        "processing_status": ProcessingStatus.UPLOADED.value,
        "call_status": None,
        "confidence": None,
        "overall_score": None,
        "error": None,
        "transcript": None,
        "analysis": None,
        "created_at": now,
        "updated_at": now,
    }


def new_audit(*, actor_id: str | None, call_id: str | None,
              action: str, detail: dict | None = None, ip: str | None = None) -> dict:
    return {
        "_id": new_id(),
        "actor_id": actor_id,
        "call_id": call_id,
        "action": action,
        "detail": detail or {},
        "ip": ip,
        "created_at": utcnow(),
    }


def serialize(doc: dict | None) -> dict | None:
    """Map Mongo `_id` -> `id` for API responses."""
    if doc is None:
        return None
    out = dict(doc)
    out["id"] = out.pop("_id")
    return out
