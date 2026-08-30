# File: backend/main.py
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import database
from backend.api import analytics, dashboard, gateway, policies, reviews
from backend.config import get_settings
from backend.seed_data.demo_interactions import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    try:
        await database.initialize_schema()
        if settings.auto_seed or settings.demo_mode:
            await seed_demo_data()
    except Exception as e:
        import logging
        logging.warning(f"Database unavailable, running without DB: {e}")
    yield
    await database.close_pool()


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(gateway.router)
app.include_router(dashboard.router)
app.include_router(reviews.router)
app.include_router(analytics.router)
app.include_router(policies.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "controlplane-api"}
