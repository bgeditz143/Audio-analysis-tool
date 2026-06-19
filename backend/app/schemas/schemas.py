from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr


# ---- auth ----
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str

    class Config:
        from_attributes = True


# ---- calls ----
class CallOut(BaseModel):
    id: str
    filename: str
    duration_seconds: float | None
    doctor_name: str | None
    processing_status: str
    call_status: str | None
    confidence: int | None
    overall_score: int | None
    created_at: datetime

    class Config:
        from_attributes = True


class SegmentOut(BaseModel):
    start_seconds: float
    end_seconds: float
    speaker_role: str
    text: str


class ObjectionOut(BaseModel):
    category: str
    severity: str
    quote: str
    timestamp: str | None
    handling: str | None

    class Config:
        from_attributes = True


class ComplianceOut(BaseModel):
    type: str
    severity: str
    quote: str
    timestamp: str | None
    explanation: str | None

    class Config:
        from_attributes = True


class CoverageOut(BaseModel):
    section: str
    covered: bool
    score: int
    evidence: str | None

    class Config:
        from_attributes = True


class SentimentOut(BaseModel):
    label: str
    score: int
    reasoning: str | None


class ReportOut(BaseModel):
    """The canonical final output contract (see ARCHITECTURE.md §5)."""
    call_id: str
    call_status: str | None
    confidence: int | None
    executive_summary: str | None
    doctor_sentiment: SentimentOut | None
    topics: list[dict]
    objections: list[ObjectionOut]
    coverage_score: int | None
    coverage: list[CoverageOut]
    compliance_alerts: list[ComplianceOut]
    quality: dict
    recommendations: list[str]
    overall_score: int | None
    next_action: str | None
