from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_patient
from app.models.user import User
from app.schemas.simulation import ScenarioRequest, SensitivityRequest, TimeSimulationRequest
from app.services.simulation_service import get_feature_bounds, run_scenario, sensitivity_analysis
from app.services.twin_service import simulate_future
from app.utils.response import success_response

router = APIRouter(prefix="/simulate", tags=["simulation"])


@router.post("/scenario")
async def scenario(
    payload: ScenarioRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    run, log = await run_scenario(db, payload.patient_id, payload.modifications)
    data = {
        "base_risk": run.base_risk,
        "modified_risk": run.modified_risk,
        "risk_delta": run.risk_delta,
        "risk_delta_pct": run.risk_delta_pct,
        "shap_delta": run.shap_delta,
        "interpretation": run.interpretation,
        "scenario_id": log.id,
    }
    return success_response(data)


@router.post("/sensitivity")
async def sensitivity(
    payload: SensitivityRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    return success_response(await sensitivity_analysis(db, payload.patient_id, payload.feature, payload.steps))


@router.post("/time")
async def time_simulation(
    payload: TimeSimulationRequest,
    _: User = Depends(get_current_patient),
    db: AsyncSession = Depends(get_db),
):
    data = await simulate_future(db, payload.patient_id, payload.horizon)
    return success_response(data)


@router.get("/feature_bounds")
async def feature_bounds(_: User = Depends(get_current_patient)):
    return success_response(get_feature_bounds())
