import { apiClient, unwrapResponse } from "@/config/api";
import type { PaginatedResponse } from "@/types/common";
import type { User } from "@/types/auth";
import type { PatientProfile } from "@/types/patient";
import type { RiskRecord } from "@/types/prediction";

type ProfilePayload = Omit<PatientProfile, "id" | "user_id" | "created_at" | "updated_at">;

export interface DoctorCreatePatientPayload {
  email: string;
  full_name: string;
  password?: string;
  profile?: ProfilePayload;
}

export interface DoctorCreatePatientResponse {
  user: User;
  profile: PatientProfile;
  temporary_password?: string | null;
}

export interface DoctorUploadPatientJsonPayload {
  payload: Record<string, unknown>;
}

export const patientsApi = {
  getMyProfile: () => unwrapResponse<PatientProfile>(apiClient.get("/patients/me")),
  upsertMyProfile: (payload: ProfilePayload) =>
    unwrapResponse<PatientProfile>(apiClient.post("/patients/me", payload)),
  getById: (patientId: string) => unwrapResponse<PatientProfile>(apiClient.get(`/patients/${patientId}`)),
  list: (page = 1, pageSize = 20) =>
    unwrapResponse<PaginatedResponse<PatientProfile>>(
      apiClient.get("/patients", {
        params: { page, page_size: pageSize },
      })
    ),
  myHistory: (page = 1, pageSize = 20) =>
    unwrapResponse<PaginatedResponse<RiskRecord>>(
      apiClient.get("/patients/me/history", {
        params: { page, page_size: pageSize },
      })
    ),
  createByDoctor: (payload: DoctorCreatePatientPayload) =>
    unwrapResponse<DoctorCreatePatientResponse>(apiClient.post("/patients/doctor/create", payload)),
  uploadByDoctorJson: (payload: DoctorUploadPatientJsonPayload) =>
    unwrapResponse<DoctorCreatePatientResponse>(apiClient.post("/patients/doctor/upload-json", payload)),
  upsertByDoctor: (patientId: string, payload: ProfilePayload) =>
    unwrapResponse<PatientProfile>(apiClient.put(`/patients/doctor/${patientId}/profile`, payload)),
  deactivate: () => unwrapResponse<void>(apiClient.delete("/patients/me")),
};
