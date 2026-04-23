from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.config import get_settings
from app.database import AsyncSessionLocal, Base, engine
from app.models import alert, digital_twin, patient_profile, risk_record, scenario_log, user  # noqa: F401
from app.models.patient_profile import PatientProfile
from app.models.user import User, UserRole
from app.routers import alerts, auth, causal, chat, explanation, fairness, patients, prediction, recommendations, simulation, twin
from app.services.ml_service import load_models
from app.utils.response import error_response
from app.utils.security import get_password_hash

LOGGER = logging.getLogger("cardio_backend")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_default_users() -> None:
    defaults = [
        {
            "email": "patient@demo.com",
            "password": "Patient123!",
            "full_name": "Demo Patient",
            "role": UserRole.patient,
            "profile": {
                "age": 52,
                "sex": 1,
                "cp": 2,
                "trestbps": 138,
                "chol": 228,
                "fbs": 0,
                "restecg": 1,
                "thalach": 151,
                "exang": 0,
                "oldpeak": 1.1,
                "slope": 1,
                "ca": 0,
                "thal": 2,
                "height_cm": 174,
                "weight_kg": 79,
                "bmi": 26.1,
                "smoking": False,
                "alcohol_intake": True,
                "physical_activity": True,
            },
        },
        {
            "email": "doctor@demo.com",
            "password": "Doctor123!",
            "full_name": "Demo Doctor",
            "role": UserRole.doctor,
        },
        {
            "email": "admin@demo.com",
            "password": "Admin123!",
            "full_name": "Demo Admin",
            "role": UserRole.admin,
        },
        {
            "email": "patient@example.com",
            "password": "Password123!",
            "full_name": "Sarah Johnson",
            "role": UserRole.patient,
            "profile": {
                "age": 47,
                "sex": 0,
                "cp": 1,
                "trestbps": 126,
                "chol": 212,
                "fbs": 0,
                "restecg": 0,
                "thalach": 162,
                "exang": 0,
                "oldpeak": 0.7,
                "slope": 2,
                "ca": 0,
                "thal": 1,
                "height_cm": 165,
                "weight_kg": 67,
                "bmi": 24.6,
                "smoking": False,
                "alcohol_intake": False,
                "physical_activity": True,
            },
        },
        {
            "email": "michael.chen@example.com",
            "password": "HeartCare2026!",
            "full_name": "Michael Chen",
            "role": UserRole.patient,
            "profile": {
                "age": 59,
                "sex": 1,
                "cp": 3,
                "trestbps": 148,
                "chol": 261,
                "fbs": 1,
                "restecg": 1,
                "thalach": 134,
                "exang": 1,
                "oldpeak": 2.2,
                "slope": 1,
                "ca": 2,
                "thal": 3,
                "height_cm": 171,
                "weight_kg": 86,
                "bmi": 29.4,
                "smoking": True,
                "alcohol_intake": True,
                "physical_activity": False,
            },
        },
        {
            "email": "priya.patel@example.com",
            "password": "CardioLife2026!",
            "full_name": "Priya Patel",
            "role": UserRole.patient,
            "profile": {
                "age": 63,
                "sex": 0,
                "cp": 2,
                "trestbps": 154,
                "chol": 244,
                "fbs": 1,
                "restecg": 2,
                "thalach": 128,
                "exang": 1,
                "oldpeak": 1.9,
                "slope": 0,
                "ca": 1,
                "thal": 2,
                "height_cm": 158,
                "weight_kg": 72,
                "bmi": 28.8,
                "smoking": False,
                "alcohol_intake": False,
                "physical_activity": False,
            },
        },
        {
            "email": "doctor@example.com",
            "password": "Password123!",
            "full_name": "Dr. Emily Carter",
            "role": UserRole.doctor,
        },
        {
            "email": "cardiology.lead@example.com",
            "password": "LeadCardio2026!",
            "full_name": "Dr. David Morgan",
            "role": UserRole.doctor,
        },
    ]

    async with AsyncSessionLocal() as db:
        for row in defaults:
            existing_user = (await db.execute(select(User).where(User.email == row["email"]))).scalar_one_or_none()
            if existing_user is None:
                existing_user = User(
                    email=row["email"],
                    hashed_password=get_password_hash(row["password"]),
                    full_name=row["full_name"],
                    role=row["role"],
                    is_active=True,
                )
                db.add(existing_user)
                await db.flush()

            profile_payload = row.get("profile")
            if profile_payload and existing_user.role == UserRole.patient:
                existing_profile = (
                    await db.execute(select(PatientProfile).where(PatientProfile.user_id == existing_user.id))
                ).scalar_one_or_none()
                if existing_profile is None:
                    db.add(PatientProfile(user_id=existing_user.id, **profile_payload))
        await db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    LOGGER.info("Starting backend in %s mode", settings.ENVIRONMENT)
    await init_db()
    await seed_default_users()
    load_models()
    LOGGER.info("Startup completed")
    yield
    LOGGER.info("Shutdown completed")


app = FastAPI(
    title="CardioRisk API",
    description="Backend layer for heart disease prediction, explainability, simulation, digital twin, and recommendations.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    started = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        took_ms = (time.perf_counter() - started) * 1000
        LOGGER.info("%s %s completed in %.2f ms", request.method, request.url.path, took_ms)
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response("HTTP_ERROR", str(exc.detail)),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    LOGGER.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response("INTERNAL_SERVER_ERROR", "Unexpected server error"),
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "cardiorisk-backend"}


app.include_router(auth.router, prefix="/api")
app.include_router(patients.router, prefix="/api")
app.include_router(prediction.router, prefix="/api")
app.include_router(explanation.router, prefix="/api")
app.include_router(simulation.router, prefix="/api")
app.include_router(twin.router, prefix="/api")
app.include_router(recommendations.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(causal.router, prefix="/api")
app.include_router(fairness.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
