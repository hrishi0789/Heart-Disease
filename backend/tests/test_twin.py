from __future__ import annotations

import pytest

from tests.conftest import create_patient_profile, create_patient_user


@pytest.mark.asyncio
async def test_twin_endpoints(client):
    token, _ = await create_patient_user(client)
    profile = await create_patient_profile(client, token)

    predict_payload = {
        "age": profile["age"],
        "sex": profile["sex"],
        "cp": profile["cp"],
        "trestbps": profile["trestbps"],
        "chol": profile["chol"],
        "fbs": profile["fbs"],
        "restecg": profile["restecg"],
        "thalach": profile["thalach"],
        "exang": profile["exang"],
        "oldpeak": profile["oldpeak"],
        "slope": profile["slope"],
        "ca": profile["ca"],
        "thal": profile["thal"],
    }
    await client.post(
        "/api/predict/risk",
        headers={"Authorization": f"Bearer {token}"},
        json=predict_payload,
    )

    twin = await client.get("/api/twin/me", headers={"Authorization": f"Bearer {token}"})
    assert twin.status_code == 200

    trend = await client.get("/api/twin/me/trend", headers={"Authorization": f"Bearer {token}"})
    assert trend.status_code == 200
    assert "trend_direction" in trend.json()["data"]

    update = await client.post(
        "/api/twin/me/update",
        headers={"Authorization": f"Bearer {token}"},
        json={"updates": {"chol": 210}},
    )
    assert update.status_code == 200
