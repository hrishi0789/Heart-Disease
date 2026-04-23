import { useMutation, useQuery } from "@tanstack/react-query";

import { causalApi } from "@/api/causal.api";
import { fairnessApi } from "@/api/fairness.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useFairnessReport(enabled = true) {
  return useQuery({
    queryKey: queryKeys.fairnessReport,
    queryFn: fairnessApi.report,
    enabled,
  });
}

export function useCausalDag(enabled = true) {
  return useQuery({
    queryKey: queryKeys.causalDag,
    queryFn: causalApi.dag,
    enabled,
  });
}

export function useCounterfactual() {
  return useMutation({
    mutationFn: causalApi.counterfactual,
  });
}
