import { apiClient, unwrapResponse } from "@/config/api";
import type { PatientFeatures } from "@/types/patient";
import type { PaginatedResponse } from "@/types/common";
import type { RiskPrediction, RiskRecord } from "@/types/prediction";

export const predictionApi = {
  predictRisk: (payload: PatientFeatures) => unwrapResponse<RiskPrediction>(apiClient.post("/predict/risk", payload)),
  batchPredict: (items: PatientFeatures[]) => unwrapResponse<RiskPrediction[]>(apiClient.post("/predict/batch", { items })),
  historyByPatient: (patientId: string, page = 1, pageSize = 20) =>
    unwrapResponse<PaginatedResponse<RiskRecord>>(
      apiClient.get(`/predict/history/${patientId}`, {
        params: { page, page_size: pageSize },
      })
    ),
};
