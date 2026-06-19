"""MongoDB access layer (PyMongo, synchronous).

Kept sync so the same accessor works in FastAPI request handlers and in Celery
workers without async/sync friction. Documents use string UUID `_id`s.

Collections:
  users               — accounts + role
  calls               — one doc per call; embeds transcript + analysis subdocs
  audit_logs          — append-only event stream
  analytics_snapshots — materialized rollups (optional)
"""
from __future__ import annotations

from functools import lru_cache

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database

from app.core.config import settings


@lru_cache
def get_client() -> MongoClient:
    # Dev fallback: in-memory Mongo (no server needed) when MONGODB_URI=mongomock
    if settings.MONGODB_URI.startswith("mongomock"):
        import mongomock
        return mongomock.MongoClient()
    return MongoClient(settings.MONGODB_URI, uuidRepresentation="standard")


def get_database() -> Database:
    return get_client()[settings.MONGODB_DB]


# Convenience accessors
def users() -> Collection:
    return get_database()["users"]


def calls() -> Collection:
    return get_database()["calls"]


def audit_logs() -> Collection:
    return get_database()["audit_logs"]


def analytics_snapshots() -> Collection:
    return get_database()["analytics_snapshots"]


def ensure_indexes() -> None:
    users().create_index([("email", ASCENDING)], unique=True)
    calls().create_index([("uploader_id", ASCENDING)])
    calls().create_index([("processing_status", ASCENDING)])
    calls().create_index([("created_at", DESCENDING)])
    audit_logs().create_index([("call_id", ASCENDING)])
    audit_logs().create_index([("actor_id", ASCENDING)])


# FastAPI dependency
def get_db() -> Database:
    return get_database()
