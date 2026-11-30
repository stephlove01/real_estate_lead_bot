"""
FastAPI application entrypoint for the Real Estate Lead Bot.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth import router as auth_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.follow_ups import router as follow_ups_router
from app.api.v1.health import router as health_router
from app.api.v1.leads import router as leads_router
from app.api.v1.users import router as users_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="API for PrimeHomes Realty lead capture, qualification, and management",
    version="0.1.0",
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(leads_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")
app.include_router(follow_ups_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "Real Estate Lead Bot API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
