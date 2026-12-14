"""Health check endpoints."""

from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "Digital Visibility Analyzer",
        "ai_integration_enabled": settings.has_ai_integration,
    }
