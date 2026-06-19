"""Verify the analysis chain WITHOUT STT: feed a canned transcript through the
real Groq LLM analyzer + scoring engine, persist into MongoDB Atlas, print result.

This exercises everything except ElevenLabs transcription (key currently invalid).
"""
from app.db import mongo
from app.models import new_call, utcnow, ProcessingStatus
from app.services.analysis.llm import analyze_transcript, format_transcript_for_llm
from app.services.analysis import scoring

DIALOGUE = [
    ("MR", "Good morning Doctor, I am Rahul from ABC Pharma. Thank you for your time today."),
    ("DOCTOR", "Good morning Rahul. Yes, please go ahead."),
    ("MR", "Today I would like to discuss our product Gluconorm for type two diabetes "
           "management. It has shown strong efficacy in lowering HbA1c with a favorable safety profile."),
    ("DOCTOR", "That sounds interesting, but the product seems quite expensive compared to "
               "what I currently prescribe."),
    ("MR", "I understand the cost concern. Considering improved patient outcomes and reduced "
           "complications, the cost benefit ratio is favorable. I can share the clinical study data."),
    ("DOCTOR", "Alright, please send me the clinical literature and I will review it."),
    ("MR", "Absolutely Doctor. I will email the studies today and follow up next week. Thank you."),
]


def main():
    segments = []
    t = 0.0
    for role, text in DIALOGUE:
        segments.append({"start_seconds": t, "end_seconds": t + 8, "speaker_role": role, "text": text})
        t += 9

    print("Calling Groq analyzer...")
    result = analyze_transcript(format_transcript_for_llm(segments))
    score = scoring.compute(
        validation=result["validation"], quality=result["quality"],
        coverage=result["coverage"], compliance_alerts=result["compliance_alerts"],
        duration_seconds=t,
    )

    mr = mongo.users().find_one({"email": "mr@brenin.co"})
    call = new_call(uploader_id=mr["_id"], filename="demo_sample_call.mp3",
                    storage_key="demo/none", mime_type="audio/mpeg",
                    size_bytes=0, duration_seconds=t, doctor_name="Dr. Demo")
    coverage_score = round(sum(c["score"] for c in result["coverage"]) / len(result["coverage"]))
    call.update({
        "processing_status": ProcessingStatus.COMPLETED.value,
        "call_status": score.call_status, "confidence": score.confidence,
        "overall_score": score.overall_score, "updated_at": utcnow(),
        "transcript": {"language": "en", "full_text": " ".join(s["text"] for s in segments),
                       "provider": "canned", "speakers": [], "segments": segments},
        "analysis": {
            "executive_summary": result["executive_summary"], "status_reason": score.reason,
            "next_action": result["next_action"], "validation": result["validation"],
            "quality": result["quality"], "coverage_score": coverage_score,
            "topics": result["topics"], "sentiment": result["doctor_sentiment"],
            "objections": result["objections"], "compliance_alerts": result["compliance_alerts"],
            "coverage": result["coverage"],
            "recommendations": sorted(result["recommendations"], key=lambda r: r["priority"]),
            "raw": result,
        },
    })
    mongo.calls().insert_one(call)

    print("\n==== STORED CALL", call["_id"], "====")
    print("Status:", score.call_status, "| Confidence:", score.confidence, "| Overall:", score.overall_score)
    print("Reason:", score.reason)
    print("\nExecutive summary:\n", result["executive_summary"])
    print("\nSentiment:", result["doctor_sentiment"])
    print("\nObjections:", [(o["category"], o["severity"]) for o in result["objections"]])
    print("Topics:", [(t["name"], t["type"]) for t in result["topics"]])
    print("Coverage score:", coverage_score)
    print("Compliance alerts:", len(result["compliance_alerts"]))
    print("\nCALL_ID =", call["_id"])


if __name__ == "__main__":
    main()
