import { useMutation, useQuery } from "@tanstack/react-query";

import { simulationApi } from "@/api/simulation.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useFeatureBounds() {
  return useQuery({
    queryKey: queryKeys.featureBounds,
    queryFn: simulationApi.featureBounds,
  });
}

export function useRunScenario() {
  return useMutation({
    mutationFn: simulationApi.runScenario,
  });
}

export function useSensitivity() {
  return useMutation({
    mutationFn: simulationApi.sensitivity,
  });
}

export function useTimeSimulation() {
  return useMutation({
    mutationFn: simulationApi.simulateTime,
  });
}
