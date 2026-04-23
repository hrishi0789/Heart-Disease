from __future__ import annotations

from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_auth_register_login_refresh_me(client):
    email = f"auth_{uuid4().hex[:8]}@test.com"
    password = "AuthPass123!"

    register = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Auth User",
            "role": "patient",
        },
    )
    assert register.status_code == 200
    assert register.json()["success"] is True

    login = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    tokens = login.json()["data"]
    assert "access_token" in tokens and "refresh_token" in tokens

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["data"]["email"] == email

    refresh = await client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh.status_code == 200
    assert "access_token" in refresh.json()["data"]
