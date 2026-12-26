import shutil
from fastapi import APIRouter
from app.config import settings
from app.db.mongodb import get_database

router = APIRouter()


@router.get("/health")
async def health_check():
    db_status = "disconnected"
    db = get_database()
    if db is not None:
        try:
            await db.command("ping")
            db_status = "connected"
        except Exception:
            db_status = "error"

    ocr_available = shutil.which("tesseract") is not None

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "service": "HealthMitra API",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
        "ai_provider": "groq" if bool(settings.GROQ_API_KEY) else "deterministic_fallback",
        "ai_configured": bool(settings.GROQ_API_KEY),
        "ocr_available": ocr_available,
        "supported_languages": ["en", "hi", "gu", "ta", "mr"],
    }
