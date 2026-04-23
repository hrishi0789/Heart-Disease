import { apiClient, unwrapResponse } from "@/config/api";
import type { ScenarioResult, SensitivityResult, TimeSimulationResult } from "@/types/simulation";

export const simulationApi = {
  runScenario: (payload: { patient_id: string; modifications: Record<string, number>; explain?: boolean }) =>
    unwrapResponse<ScenarioResult>(apiClient.post("/simulate/scenario", payload)),
  sensitivity: (payload: { patient_id: string; feature: string; steps?: number }) =>
    unwrapResponse<SensitivityResult>(apiClient.post("/simulate/sensitivity", payload)),
  simulateTime: (payload: { patient_id: string; horizon: number }) =>
    unwrapResponse<TimeSimulationResult>(apiClient.post("/simulate/time", payload)),
  featureBounds: () => unwrapResponse<Record<string, { min: number; max: number }>>(apiClient.get("/simulate/feature_bounds")),
};
