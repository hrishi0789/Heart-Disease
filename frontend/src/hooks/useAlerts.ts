import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { alertsApi } from "@/api/alerts.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useMyAlerts(enabled = true) {
  return useQuery({
    queryKey: queryKeys.alerts,
    queryFn: alertsApi.myAlerts,
    enabled,
  });
}

export function useMyActiveAlerts(enabled = true) {
  return useQuery({
    queryKey: queryKeys.activeAlerts,
    queryFn: alertsApi.myActiveAlerts,
    enabled,
  });
}

export function useAcknowledgeAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: alertsApi.acknowledge,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.alerts });
      queryClient.invalidateQueries({ queryKey: queryKeys.activeAlerts });
    },
  });
}

export function useDoctorPatientAlerts(patientId: string, enabled = true) {
  return useQuery({
    queryKey: ["doctor", "patient-alerts", patientId],
    queryFn: () => alertsApi.patientAlerts(patientId),
    enabled: enabled && !!patientId,
  });
}

export function useManualAlertCheck() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: alertsApi.manualCheck,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.alerts });
      queryClient.invalidateQueries({ queryKey: queryKeys.activeAlerts });
    },
  });
}
