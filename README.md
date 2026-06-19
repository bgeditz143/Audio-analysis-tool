# AI Voice Call Analysis Utility

Analyzes Medical Representative (MR) → Doctor tele-calling recordings and produces
validation scores, an executive summary, sentiment, topics, objections, compliance
alerts, a coverage scorecard, coaching recommendations, an overall score, and a
suggested next action.

> **Architecture, DB schema, API contracts, AI-stack tradeoffs, RBAC, and the phased
> plan are in [ARCHITECTURE.md](ARCHITECTURE.md).**

## Stack
- **Backend:** FastAPI + PyMongo (sync), Celery + Redis queue
- **Storage:** MongoDB (metadata/results/audit, analysis embedded in the call doc) + AWS S3 (raw audio)
- **AI:** ElevenLabs Scribe (`scribe_v1`, STT + diarization) → Groq (`llama-3.3-70b-versatile`,
  JSON-mode analysis, schema-validated) → deterministic scoring engine
- **Frontend:** Next.js (App Router) + Tailwind + SWR

## Layout
```
backend/
  app/
    core/            config, security (JWT + RBAC)
    db/mongo.py      PyMongo client, collection accessors, index setup
    models/          enums + Mongo document factories (users, calls, audit, …)
    schemas/         Pydantic request/response models (final report contract)
    services/        storage (S3), audio_validation, transcription (ElevenLabs)
      analysis/      prompts, llm (Groq), scoring engine
    workers/         celery_app + analyze_call pipeline task
    api/v1/          auth, calls, analytics routers
  scripts/seed.py    create indexes + seed users
  tests/             scoring-engine unit tests
frontend/
  app/               dashboard (upload + list) and /calls/[id] report view
  lib/api.ts         typed API client
docker-compose.yml   mongo, redis, api, worker, frontend (audio → AWS S3)
```

## Run (Docker)
```bash
cp .env.example .env      # fill ELEVENLABS_API_KEY, GROQ_API_KEY, AWS_* + S3_BUCKET
docker compose up --build
```
- API → http://localhost:8000 (docs at `/docs`)
- Frontend → http://localhost:3000
- MongoDB → mongodb://localhost:27017

Seed users + indexes (dev):
```bash
docker compose exec api python -m scripts.seed
# admin@brenin.co / admin123    mr@brenin.co / mr123
```

> **AWS S3:** create the bucket named in `S3_BUCKET` (or let `ensure_bucket()` create it
> if your IAM user has `s3:CreateBucket`). The IAM user needs `s3:PutObject`/`s3:GetObject`
> on that bucket. Audio is stored server-side-encrypted (AES256).

## Run backend locally
```bash
cd backend
pip install -e .
python -m scripts.seed                                            # indexes + seed users
uvicorn app.main:app --reload
celery -A app.workers.celery_app.celery worker --loglevel=info    # separate shell
pytest                                                             # scoring tests
```

## Core REST API (`/api/v1`)
| Method | Path | Notes |
|---|---|---|
| POST | `/auth/login` | OAuth2 password form → JWT |
| POST | `/calls/upload` | multipart audio; validates type/size/duration/corruption |
| POST | `/calls/{id}/analyze` | enqueue pipeline (auto-triggered on upload too) |
| GET | `/calls` | list (MRs see only their own — object-level RBAC) |
| GET | `/calls/{id}` | call status/overview |
| GET | `/calls/{id}/report` | full structured report (see contract below) |
| GET | `/analytics` | trends: avg score, status mix, top objections/products |
| GET | `/leaderboard` | MR ranking by average score |
| GET | `/recommendations` | aggregated coaching focus areas for current MR |

### Upload — request/response
```
POST /api/v1/calls/upload   (multipart: file=<audio>, doctor_name=optional)
201 → { "id": "…", "filename": "call.mp3", "duration_seconds": 312.4,
        "processing_status": "UPLOADED", "call_status": null, ... }
```

### Report response (final output contract)
```jsonc
{
  "call_status": "VALID", "confidence": 92, "overall_score": 76,
  "executive_summary": "…(<=150 words)…",
  "doctor_sentiment": { "label": "POSITIVE", "score": 78, "reasoning": "…" },
  "topics": [ { "name": "Product X", "type": "PRODUCT", "relevance": 0.91 } ],
  "objections": [ { "category": "PRICING", "severity": "MEDIUM", "quote": "…",
                    "timestamp": "03:12", "handling": "…" } ],
  "coverage_score": 74,
  "coverage": [ { "section": "Clinical Evidence", "covered": false, "score": 20, "evidence": "…" } ],
  "compliance_alerts": [ { "type": "OFF_LABEL", "severity": "HIGH", "quote": "…", "explanation": "…" } ],
  "quality": { "communication": 80, "product_knowledge": 70, "engagement": 65,
               "objection_handling": 60, "closing": 75 },
  "recommendations": [ "Use more clinical evidence when…", "…" ],
  "next_action": "Send clinical literature; schedule follow-up in 2 weeks."
}
```

## What's implemented vs. stubbed
**Implemented end-to-end:** upload + audio validation, AWS S3 storage, MongoDB collections +
indexes, JWT auth + role/object-level RBAC, ElevenLabs Scribe transcription + diarization +
role mapping, Groq JSON-mode analysis (schema embedded + validated), **deterministic scoring
engine (unit-tested)**, full pipeline task, report/analytics/leaderboard APIs (Mongo aggregation),
audit logging, dashboard + report UI.

**Needs your keys / next steps:** set `ELEVENLABS_API_KEY`, `GROQ_API_KEY`, and AWS credentials +
bucket; MongoDB Atlas Vector Search + PDF export + retries/idempotency hardening are Phase 4–5
(see ARCHITECTURE.md).
