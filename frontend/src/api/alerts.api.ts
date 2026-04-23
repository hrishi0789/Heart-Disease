import { apiClient, unwrapResponse } from "@/config/api";
import type { Alert } from "@/types/alert";

export const alertsApi = {
  myAlerts: () => unwrapResponse<Alert[]>(apiClient.get("/alerts/me")),
  myActiveAlerts: () => unwrapResponse<Alert[]>(apiClient.get("/alerts/me/active")),
  acknowledge: (alertId: string) => unwrapResponse<void>(apiClient.patch(`/alerts/${alertId}/acknowledge`)),
  patientAlerts: (patientId: string) => unwrapResponse<Alert[]>(apiClient.get(`/alerts/${patientId}`)),
  manualCheck: (patientId: string) =>
    unwrapResponse<{ created_alerts: number }>(apiClient.post("/alerts/check", { patient_id: patientId })),
};
