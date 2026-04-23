import { useMutation, useQuery } from "@tanstack/react-query";

import { predictionApi } from "@/api/prediction.api";
import { queryKeys } from "@/hooks/queryKeys";
import type { PatientFeatures } from "@/types/patient";

export function usePredictRisk() {
  return useMutation({
    mutationFn: (payload: PatientFeatures) => predictionApi.predictRisk(payload),
  });
}

export function useBatchPredict() {
  return useMutation({
    mutationFn: (items: PatientFeatures[]) => predictionApi.batchPredict(items),
  });
}

export function usePredictionHistory(patientId: string, page = 1, pageSize = 20, enabled = true) {
  return useQuery({
    queryKey: queryKeys.predictionHistory(patientId, page, pageSize),
    queryFn: () => predictionApi.historyByPatient(patientId, page, pageSize),
    enabled: enabled && !!patientId,
  });
}
