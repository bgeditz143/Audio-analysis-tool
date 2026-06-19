"""Historical analytics, leaderboard, and per-MR recommendation rollups (MongoDB)."""
from collections import Counter

from fastapi import APIRouter, Depends

from app.db import mongo
from app.models import Role, ProcessingStatus
from app.core.security import require_roles, get_current_user

router = APIRouter(tags=["analytics"])


@router.get("/analytics")
def analytics(user: dict = Depends(require_roles(Role.ADMIN, Role.MANAGER, Role.COMPLIANCE))):
    calls = mongo.calls()
    completed_filter = {"processing_status": ProcessingStatus.COMPLETED.value}

    total = calls.count_documents(completed_filter)
    avg_doc = list(calls.aggregate([
        {"$match": completed_filter},
        {"$group": {"_id": None, "avg": {"$avg": "$overall_score"}}},
    ]))
    avg_score = round(avg_doc[0]["avg"], 1) if avg_doc and avg_doc[0].get("avg") is not None else 0.0

    status_dist = {
        d["_id"]: d["count"] for d in calls.aggregate([
            {"$match": {"call_status": {"$ne": None}}},
            {"$group": {"_id": "$call_status", "count": {"$sum": 1}}},
        ])
    }

    top_objections = [
        {"category": d["_id"], "count": d["count"]} for d in calls.aggregate([
            {"$unwind": "$analysis.objections"},
            {"$group": {"_id": "$analysis.objections.category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}, {"$limit": 5},
        ])
    ]
    top_products = [
        {"product": d["_id"], "count": d["count"]} for d in calls.aggregate([
            {"$unwind": "$analysis.topics"},
            {"$match": {"analysis.topics.type": "PRODUCT"}},
            {"$group": {"_id": "$analysis.topics.name", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}, {"$limit": 5},
        ])
    ]
    return {
        "total_calls_analyzed": total,
        "average_overall_score": avg_score,
        "status_distribution": status_dist,
        "top_objections": top_objections,
        "most_discussed_products": top_products,
    }


@router.get("/leaderboard")
def leaderboard(user: dict = Depends(require_roles(Role.ADMIN, Role.MANAGER))):
    rows = list(mongo.calls().aggregate([
        {"$match": {"overall_score": {"$ne": None}}},
        {"$group": {"_id": "$uploader_id", "calls": {"$sum": 1},
                    "avg_score": {"$avg": "$overall_score"}}},
        {"$sort": {"avg_score": -1}}, {"$limit": 50},
    ]))
    users = {u["_id"]: u for u in mongo.users().find(
        {"_id": {"$in": [r["_id"] for r in rows]}}, {"full_name": 1})}
    return [
        {"mr_id": r["_id"], "name": users.get(r["_id"], {}).get("full_name", "Unknown"),
         "calls": r["calls"], "average_score": round(r["avg_score"], 1), "rank": i + 1}
        for i, r in enumerate(rows)
    ]


@router.get("/recommendations")
def my_recommendations(user: dict = Depends(get_current_user)):
    """Aggregated coaching themes for the current MR across their recent calls."""
    recs: list[dict] = []
    cursor = mongo.calls().find(
        {"uploader_id": user["_id"], "analysis.recommendations": {"$exists": True}},
        {"analysis.recommendations": 1},
    )
    for c in cursor:
        recs.extend(c.get("analysis", {}).get("recommendations", []))

    by_category = Counter(r["category"] for r in recs)
    return {
        "top_focus_areas": [{"category": c, "count": n} for c, n in by_category.most_common(5)],
        "recent": sorted(recs, key=lambda x: x["priority"])[:20],
    }
