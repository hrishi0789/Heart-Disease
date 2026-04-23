from __future__ import annotations

import pytest

from tests.conftest import create_patient_profile, create_patient_user


@pytest.mark.asyncio
async def test_prediction_flow(client):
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

    pred = await client.post(
        "/api/predict/risk",
        headers={"Authorization": f"Bearer {token}"},
        json=predict_payload,
    )
    assert pred.status_code == 200
    data = pred.json()["data"]
    assert 0 <= data["risk_score_calibrated"] <= 1
    assert data["risk_label"] in {"low", "moderate", "high"}

    history = await client.get(
        "/api/patients/me/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert history.status_code == 200
    assert history.json()["data"]["total"] >= 1
