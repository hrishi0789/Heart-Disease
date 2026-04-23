from __future__ import annotations

import pytest

from tests.conftest import create_patient_profile, create_patient_user


@pytest.mark.asyncio
async def test_simulation_endpoints(client):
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

    me = await client.get("/api/patients/me", headers={"Authorization": f"Bearer {token}"})
    patient_id = me.json()["data"]["id"]

    scenario = await client.post(
        "/api/simulate/scenario",
        headers={"Authorization": f"Bearer {token}"},
        json={"patient_id": patient_id, "modifications": {"chol": 200, "trestbps": 130}},
    )
    assert scenario.status_code == 200
    assert "risk_delta" in scenario.json()["data"]

    sensitivity = await client.post(
        "/api/simulate/sensitivity",
        headers={"Authorization": f"Bearer {token}"},
        json={"patient_id": patient_id, "feature": "chol", "steps": 10},
    )
    assert sensitivity.status_code == 200

    time_sim = await client.post(
        "/api/simulate/time",
        headers={"Authorization": f"Bearer {token}"},
        json={"patient_id": patient_id, "horizon": 3},
    )
    assert time_sim.status_code == 200
    assert len(time_sim.json()["data"]["predicted_risks"]) == 3
