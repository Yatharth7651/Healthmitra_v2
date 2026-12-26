import asyncio
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
import uvicorn

from app.api.health import router as health_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chatbot import router as chatbot_router
from app.api.v1.hospitals import router as hospital_router
from app.api.v1.medicines import router as medicines_router
from app.api.v1.patients import router as patient_router
from app.api.v1.reports import router as report_router
from app.api.v1.schemes import router as schemes_router
from app.api.v1.triage import router as triage_router
from app.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection, get_database
from app.services.audit_service import log_access

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_docs_url = "/docs" if settings.show_docs else None
_redoc_url = "/redoc" if settings.show_docs else None
_openapi_url = "/openapi.json" if settings.show_docs else None

app = FastAPI(
    title="HealthMitra API",
    description="Consolidated AI-Powered Multilingual Healthcare Platform for India",
    version=settings.APP_VERSION,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
)

# Safe CORS configuration (never combine '*' with credentials=True)
safe_origins = [o for o in settings.CORS_ORIGINS if o != "*"]
allow_creds = len(safe_origins) > 0 and "*" not in settings.CORS_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=safe_origins if safe_origins else ["http://localhost:3000"],
    allow_credentials=allow_creds,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    response = await call_next(request)
    if "/api/health" not in request.url.path:
        user_id = None
        authorization = request.headers.get("Authorization", "")
        if authorization.lower().startswith("bearer "):
            try:
                payload = jwt.decode(
                    authorization[7:],
                    settings.SECRET_KEY,
                    algorithms=[settings.ALGORITHM],
                )
                email = payload.get("sub")
                db = get_database()
                if email and db is not None:
                    user = await db["users"].find_one({"email": email}, {"_id": 1})
                    if user:
                        user_id = str(user["_id"])
            except (JWTError, ValueError, TypeError):
                user_id = None

        try:
            await asyncio.wait_for(
                log_access(
                    action=request.method,
                    resource_type=request.url.path,
                    user_id=user_id,
                    ip_address=request.client.host if request.client else None,
                ),
                timeout=1.0,
            )
        except asyncio.TimeoutError:
            logger.warning("Audit logging timed out")
        except Exception:
            logger.warning("Audit logging unavailable")
    return response


@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()
    from app.services.hospital_service import hospital_service
    try:
        count = await hospital_service.seed_from_csv()
        logger.info(f"Healthcare facilities ready: {count} records")
    except Exception as exc:
        logger.warning(f"Hospital seed skipped: {exc}")


@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()


# Mount unified API routers
app.include_router(health_router, prefix="/api", tags=["Health Check"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(audit_router, prefix="/api/v1/admin", tags=["Audit"])
app.include_router(chatbot_router, prefix="/api/v1/chatbot", tags=["Chatbot"])
app.include_router(hospital_router, prefix="/api/v1", tags=["Hospitals"])
app.include_router(patient_router, prefix="/api/v1", tags=["Patients & ASHA"])
app.include_router(triage_router, prefix="/api/v1/triage", tags=["Symptom Triage"])
app.include_router(report_router, prefix="/api/v1/reports", tags=["Medical Reports"])
app.include_router(medicines_router, prefix="/api/v1/medicines", tags=["Medicine Reference"])
app.include_router(schemes_router, prefix="/api/v1/schemes", tags=["Health Schemes"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to HealthMitra API",
        "version": settings.APP_VERSION,
        "docs": "/docs" if settings.show_docs else None,
    }


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
