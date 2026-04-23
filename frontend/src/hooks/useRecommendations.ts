import { useMutation, useQuery } from "@tanstack/react-query";

import { recommendationsApi } from "@/api/recommendations.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useGenerateRecommendations() {
  return useMutation({
    mutationFn: recommendationsApi.generate,
  });
}

export function useRecommendationHistory(patientId: string, page = 1, pageSize = 20, enabled = true) {
  return useQuery({
    queryKey: queryKeys.recommendationHistory(patientId, page, pageSize),
    queryFn: () => recommendationsApi.history(patientId, page, pageSize),
    enabled: enabled && !!patientId,
  });
}
