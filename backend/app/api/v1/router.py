from fastapi import APIRouter

from app.api.v1 import auth, calls, analytics

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(calls.router)
api_router.include_router(analytics.router)
