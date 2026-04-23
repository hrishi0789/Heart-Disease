from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.database import Base, engine
from app.main import app


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def create_patient_user(client: AsyncClient) -> tuple[str, str]:
    email = f"patient_{uuid4().hex[:10]}@test.com"
    password = "Patient123!"

    r = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Test Patient",
            "role": "patient",
        },
    )
    assert r.status_code == 200

    login = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    return token, email


async def create_patient_profile(client: AsyncClient, token: str) -> dict:
    payload = {
        "age": 54,
        "sex": 1,
        "cp": 2,
        "trestbps": 145,
        "chol": 246,
        "fbs": 1,
        "restecg": 1,
        "thalach": 150,
        "exang": 0,
        "oldpeak": 1.2,
        "slope": 1,
        "ca": 1,
        "thal": 2,
        "height_cm": 172,
        "weight_kg": 80,
        "bmi": 27,
        "smoking": True,
        "alcohol_intake": False,
        "physical_activity": True,
    }
    r = await client.post(
        "/api/patients/me",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert r.status_code == 200
    return r.json()["data"]
