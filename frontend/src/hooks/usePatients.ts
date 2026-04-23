import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  patientsApi,
  type DoctorCreatePatientPayload,
  type DoctorUploadPatientJsonPayload,
} from "@/api/patients.api";
import { queryKeys } from "@/hooks/queryKeys";
import type { PatientProfile } from "@/types/patient";

type ProfilePayload = Omit<PatientProfile, "id" | "user_id" | "created_at" | "updated_at">;

export function useMyProfile(enabled = true) {
  return useQuery({
    queryKey: queryKeys.myProfile,
    queryFn: patientsApi.getMyProfile,
    enabled,
  });
}

export function useUpsertMyProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ProfilePayload) => patientsApi.upsertMyProfile(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.myProfile });
    },
  });
}

export function useMyHistory(page = 1, pageSize = 20, enabled = true) {
  return useQuery({
    queryKey: queryKeys.myHistory(page, pageSize),
    queryFn: () => patientsApi.myHistory(page, pageSize),
    enabled,
  });
}

export function usePatientList(page = 1, pageSize = 20, enabled = true) {
  return useQuery({
    queryKey: queryKeys.patients(page, pageSize),
    queryFn: () => patientsApi.list(page, pageSize),
    enabled,
  });
}

export function usePatientById(patientId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.patientById(patientId),
    queryFn: () => patientsApi.getById(patientId),
    enabled: enabled && !!patientId,
  });
}

export function useDoctorCreatePatient() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: DoctorCreatePatientPayload) => patientsApi.createByDoctor(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "patients"] });
    },
  });
}

export function useDoctorUploadPatientJson() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: DoctorUploadPatientJsonPayload) => patientsApi.uploadByDoctorJson(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["doctor", "patients"] });
    },
  });
}

export function useDoctorUpsertPatientProfile(patientId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ProfilePayload) => patientsApi.upsertByDoctor(patientId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.patientById(patientId) });
      queryClient.invalidateQueries({ queryKey: ["doctor", "patients"] });
    },
  });
}
