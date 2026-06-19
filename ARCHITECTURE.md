# AI Voice Call Analysis Utility — Architecture

Analyzes Medical Representative (MR) → Doctor tele-calling recordings and produces
validation scores, compliance checks, coaching, and executive reports.

---

## 1. High-Level Architecture

```
                        ┌─────────────────────────────────────────────┐
                        │                Frontend (Next.js)            │
                        │  Upload • Dashboard • Reports • Leaderboard   │
                        └───────────────────────┬─────────────────────┘
                                                 │ HTTPS / JWT
                                                 ▼
                        ┌─────────────────────────────────────────────┐
                        │              API Gateway (FastAPI)           │
                        │  Auth/RBAC • Upload • Calls • Analytics      │
                        └───────┬───────────────────────────┬─────────┘
                                │                            │
                  enqueue job   │                            │ read/write
                                ▼                            ▼
                        ┌───────────────┐            ┌──────────────────┐
                        │  Redis (queue)│            │  MongoDB         │
                        └───────┬───────┘            │  (metadata,      │
                                │                    │   results, audit)│
                                ▼                    └──────────────────┘
                        ┌───────────────────────────────────────────────┐
                        │            Celery Workers (pipeline)           │
                        │  1. Validate audio                             │
                        │  2. Transcribe + diarize  ── ElevenLabs Scribe │
                        │  3. AI analysis layer     ── Groq (LLM)        │
                        │  4. Scoring engine (rules + LLM)               │
                        │  5. Persist results + audit                    │
                        └───────────────┬───────────────────────────────┘
                                        │
                                        ▼
                        ┌───────────────────────────────────────────────┐
                        │  Object Storage (S3 / MinIO) — raw audio        │
                        └───────────────────────────────────────────────┘
```

### Processing workflow (per call)
1. **Upload** → file validated (type, size, duration, corruption) → stored in object storage → `Call` row created with `status=UPLOADED`.
2. **Analyze** trigger (auto on upload or `POST /calls/{id}/analyze`) → Celery job enqueued → `status=PROCESSING`.
3. **Transcription** (ElevenLabs Scribe: STT + word-level diarization + timestamps). Word items are grouped into utterances and embedded as the call's `transcript` subdocument.
4. **Speaker role mapping** — heuristic + LLM to label Speaker A/B as MR / Doctor.
5. **LLM analysis layer** runs the analyzers (validation, summary, topics, sentiment, objections, coverage, compliance, quality, coaching) over the labeled transcript.
6. **Scoring engine** combines rule signals + LLM signals → section scores → overall score → final status + confidence.
7. Persist all results, write `AuditLog`, set `status=COMPLETED` (or `FAILED` with error).

---

## 2. AI Stack — recommendation & tradeoffs

| Layer | Choice | Why | Tradeoff |
|---|---|---|---|
| STT + Diarization | **ElevenLabs Scribe** (`scribe_v1`, `diarize=true`, word timestamps) | High-accuracy transcription with word-level speaker ids + timestamps in one call; no GPU ops. | Per-minute cost; no domain "medical" model (general model handles medical terms well in practice). |
| (alt) STT | Deepgram `nova-2-medical` / AssemblyAI | Medical vocabulary / built-in sentiment+topics. | Cost; vendor lock-in. |
| (alt) STT | faster-whisper + pyannote.audio | No per-minute cost, full data control. | GPU infra + ops. |
| Role labeling | Heuristic (who introduces self/company first) + optional LLM confirmation | Cheap, robust. | Fallback needed on heavy overlap. |
| Analysis | **Groq** (`llama-3.3-70b-versatile`, JSON mode) | Very low latency + cost; OpenAI-compatible; JSON mode returns schema-shaped output. | No strict server-side schema enforcement → we embed the schema in the prompt and validate keys client-side; swap `LLM_MODEL` for a larger model if quality needs it. |
| Vector DB (optional) | MongoDB Atlas Vector Search / Qdrant | Semantic search over historical calls; RAG for product reference docs to ground compliance checks. | Extra infra; only needed at scale. |
| Scoring | Deterministic rule engine + LLM rubric | Auditable, reproducible scores; LLM fills qualitative gaps. | Rules need domain tuning. |

**Recommended default:** ElevenLabs Scribe (STT+diarize) → Groq (analysis, JSON mode, schema validated) → deterministic scoring engine. MongoDB Atlas Vector Search can be added in Phase 4 for historical semantic analytics + reference-doc grounding.

---

## 3. Data Model (MongoDB collections)

Document model — analysis is embedded in the call (1:1, always read together):

```
users               { _id, email, full_name, hashed_password, role, manager_id, is_active }
calls               { _id, uploader_id→users, filename, storage_key (S3), mime_type,
                       size_bytes, duration_seconds, doctor_name,
                       processing_status, call_status, confidence, overall_score, error,
                       transcript: { language, full_text, provider,
                                     speakers:[{label, role, role_confidence}],
                                     segments:[{start_seconds, end_seconds, speaker_role, text}] },
                       analysis:   { executive_summary, status_reason, next_action,
                                     validation{}, quality{}, coverage_score, topics[],
                                     sentiment{}, objections[], compliance_alerts[],
                                     coverage[], recommendations[], raw{} } }
audit_logs          { _id, actor_id→users, call_id→calls, action, detail, ip, created_at }
analytics_snapshots { _id, user_id→users, period, metrics }   (materialized rollups)
```

Indexes: `users.email` (unique), `calls.uploader_id`, `calls.processing_status`,
`calls.created_at`, `audit_logs.call_id`, `audit_logs.actor_id`.
String UUIDs are used as `_id`. See `backend/app/models/documents.py` for the shapes
and `backend/app/db/mongo.py` for the accessor + index setup.

> Why embed instead of separate collections? Objections, compliance alerts, coverage,
> recommendations, sentiment and the transcript are all 1:1/1:few with a call and are
> always fetched as a unit for the report — embedding makes the report a single
> document read and keeps writes atomic. Analytics use aggregation pipelines with
> `$unwind` over the embedded arrays.

---

## 4. RBAC

| Role | Capabilities |
|---|---|
| `ADMIN` | Everything; manage users; view all calls; audit logs. |
| `MANAGER` | View team calls, analytics, leaderboard; cannot delete users. |
| `MR` | Upload own calls; view own results & recommendations only. |
| `COMPLIANCE` | Read-only across all calls; focus on compliance alerts; export. |

Enforced via JWT scopes + dependency `require_roles(...)` on each route. Object-level checks ensure an MR only reads their own calls.

---

## 5. Final output contract

```jsonc
{
  "call_status": "VALID | PARTIALLY_VALID | INVALID",
  "confidence": 92,
  "executive_summary": "…(<=150 words)…",
  "doctor_sentiment": { "label": "POSITIVE", "score": 78, "reasoning": "…" },
  "topics": [ { "name": "Product X", "type": "PRODUCT", "relevance": 0.91 } ],
  "objections": [ { "category": "PRICING", "severity": "MEDIUM",
                    "quote": "…", "timestamp": "03:12", "handling": "…" } ],
  "coverage_score": 74,
  "coverage": [ { "section": "Clinical Evidence", "covered": false, "score": 20 } ],
  "compliance_alerts": [ { "severity": "HIGH", "type": "OFF_LABEL",
                           "quote": "…", "explanation": "…" } ],
  "quality": { "communication": 80, "product_knowledge": 70, "engagement": 65,
               "objection_handling": 60, "closing": 75 },
  "recommendations": [ "Use more clinical evidence when…", "…" ],
  "overall_score": 76,
  "next_action": "Send clinical literature; schedule follow-up in 2 weeks."
}
```

---

## 6. Development phases

- **Phase 0 — Foundation:** repo, docker-compose (MongoDB/Redis), config, auth/RBAC, Mongo collections + indexes.
- **Phase 1 — Ingestion:** upload + validation + S3 storage; `Call` lifecycle; basic dashboard list.
- **Phase 2 — Transcription:** ElevenLabs Scribe integration, diarization, role mapping, transcript viewer.
- **Phase 3 — Analysis & scoring:** LLM analyzers + rule engine → validation, summary, sentiment, topics, objections, coverage, compliance, quality, coaching, final status. Full report API + dashboard cards.
- **Phase 4 — Analytics & history:** rollups, leaderboard, trends, MongoDB Atlas Vector Search, exports (PDF).
- **Phase 5 — Hardening:** audit completeness, rate limits, retries/idempotency, observability, load test, security review.

See `README.md` for run instructions and `backend/app/` for the implementation.
