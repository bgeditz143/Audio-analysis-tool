import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.db import mongo
from app.models import Role, ProcessingStatus, new_call, new_audit, serialize
from app.core.security import get_current_user, can_access_call
from app.services import storage
from app.services.audio_validation import validate_audio
from app.schemas.schemas import CallOut, ReportOut, SentimentOut, ObjectionOut, ComplianceOut, CoverageOut
from app.workers.tasks import analyze_call

router = APIRouter(prefix="/calls", tags=["calls"])


@router.post("/upload", response_model=CallOut, status_code=status.HTTP_201_CREATED)
async def upload_call(
    file: UploadFile = File(...),
    doctor_name: str | None = Form(None),
    auto_analyze: bool = Form(True),
    user: dict = Depends(get_current_user),
):
    data = await file.read()
    result = validate_audio(file.filename, data, file.content_type or "")
    if not result.ok:
        raise HTTPException(status_code=422, detail={"errors": result.errors})

    storage.ensure_bucket()
    key = f"{user['_id']}/{uuid.uuid4()}-{file.filename}"
    storage.upload_bytes(key, data, file.content_type or "application/octet-stream")

    call = new_call(
        uploader_id=user["_id"], filename=file.filename, storage_key=key,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(data), duration_seconds=result.duration_seconds,
        doctor_name=doctor_name,
    )
    mongo.calls().insert_one(call)
    mongo.audit_logs().insert_one(new_audit(
        actor_id=user["_id"], call_id=call["_id"], action="CALL_UPLOADED",
        detail={"filename": file.filename, "duration": result.duration_seconds}))

    if auto_analyze:
        analyze_call.delay(call["_id"])
    return serialize(call)


@router.post("/{call_id}/analyze", response_model=CallOut)
def trigger_analysis(call_id: str, user: dict = Depends(get_current_user)):
    call = _get_authorized_call(call_id, user)
    if call["processing_status"] == ProcessingStatus.PROCESSING.value:
        raise HTTPException(409, "Analysis already in progress")
    analyze_call.delay(call_id)
    mongo.audit_logs().insert_one(new_audit(
        actor_id=user["_id"], call_id=call_id, action="ANALYSIS_REQUESTED"))
    return serialize(call)


@router.get("", response_model=list[CallOut])
def list_calls(user: dict = Depends(get_current_user)):
    query: dict = {}
    if user["role"] == Role.MR.value:
        query["uploader_id"] = user["_id"]
    cursor = mongo.calls().find(query).sort("created_at", -1).limit(100)
    return [serialize(c) for c in cursor]


@router.get("/{call_id}", response_model=CallOut)
def get_call(call_id: str, user: dict = Depends(get_current_user)):
    return serialize(_get_authorized_call(call_id, user))


@router.get("/{call_id}/report", response_model=ReportOut)
def get_report(call_id: str, user: dict = Depends(get_current_user)):
    call = _get_authorized_call(call_id, user)
    a = call.get("analysis")
    if not a:
        raise HTTPException(409, "Analysis not ready")
    sentiment = a.get("sentiment")
    return ReportOut(
        call_id=call["_id"],
        call_status=call.get("call_status"),
        confidence=call.get("confidence"),
        executive_summary=a.get("executive_summary"),
        doctor_sentiment=SentimentOut(**sentiment) if sentiment else None,
        topics=a.get("topics", []),
        objections=[ObjectionOut(**o) for o in a.get("objections", [])],
        coverage_score=a.get("coverage_score"),
        coverage=[CoverageOut(**c) for c in a.get("coverage", [])],
        compliance_alerts=[ComplianceOut(**c) for c in a.get("compliance_alerts", [])],
        quality=a.get("quality", {}),
        recommendations=[r["text"] for r in a.get("recommendations", [])],
        overall_score=call.get("overall_score"),
        next_action=a.get("next_action"),
    )


def _get_authorized_call(call_id: str, user: dict) -> dict:
    call = mongo.calls().find_one({"_id": call_id})
    if not call:
        raise HTTPException(404, "Call not found")
    if not can_access_call(user, call):
        raise HTTPException(403, "Not authorized for this call")
    return call
