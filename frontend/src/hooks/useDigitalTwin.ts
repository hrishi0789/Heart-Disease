import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { twinApi } from "@/api/twin.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useMyTwin(enabled = true) {
  return useQuery({
    queryKey: queryKeys.twin,
    queryFn: twinApi.myTwin,
    enabled,
  });
}

export function useTwinByPatient(patientId: string, enabled = true) {
  return useQuery({
    queryKey: ["twin", "patient", patientId],
    queryFn: () => twinApi.byPatient(patientId),
    enabled: enabled && !!patientId,
  });
}

export function useMyTwinHistory(enabled = true) {
  return useQuery({
    queryKey: queryKeys.twinHistory,
    queryFn: twinApi.myHistory,
    enabled,
  });
}

export function useMyTwinTrend(enabled = true) {
  return useQuery({
    queryKey: queryKeys.twinTrend,
    queryFn: twinApi.myTrend,
    enabled,
  });
}

export function useUpdateTwin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (updates: Record<string, unknown>) => twinApi.updateMyTwin(updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.twin });
    },
  });
}

export function useClearTwinHistory() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: twinApi.clearHistory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.twinHistory });
      queryClient.invalidateQueries({ queryKey: queryKeys.twinTrend });
      queryClient.invalidateQueries({ queryKey: queryKeys.twin });
    },
  });
}
