import { apiClient, unwrapResponse } from "@/config/api";
import type { DigitalTwin, TwinTrend } from "@/types/twin";

export const twinApi = {
  myTwin: () => unwrapResponse<DigitalTwin>(apiClient.get("/twin/me")),
  updateMyTwin: (updates: Record<string, unknown>) =>
    unwrapResponse<{ id: string; twin_state: Record<string, unknown> }>(apiClient.post("/twin/me/update", { updates })),
  myHistory: () => unwrapResponse<Array<{ timestamp: string; risk_score: number; risk_label: string; top_shap_features: string[] }>>(apiClient.get("/twin/me/history")),
  myTrend: () => unwrapResponse<TwinTrend>(apiClient.get("/twin/me/trend")),
  clearHistory: () => unwrapResponse<void>(apiClient.delete("/twin/me/history")),
  byPatient: (patientId: string) => unwrapResponse<DigitalTwin>(apiClient.get(`/twin/${patientId}`)),
};
