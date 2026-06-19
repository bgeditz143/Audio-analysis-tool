from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db import mongo


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo.ensure_indexes()
    # Dev convenience: mongomock is in-memory, so seed users on each boot.
    if settings.MONGODB_URI.startswith("mongomock") and not mongo.users().find_one({}):
        from scripts.seed import main as seed_main
        seed_main()
    yield


app = FastAPI(title="AI Voice Call Analysis Utility", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health():
    return {"status": "ok", "env": settings.APP_ENV}
