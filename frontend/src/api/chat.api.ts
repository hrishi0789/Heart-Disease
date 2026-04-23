import { apiClient, unwrapResponse } from "@/config/api";

export interface ChatHistoryItem {
  role: "user" | "assistant";
  message: string;
  timestamp: string;
}

export interface ChatMessageResponse {
  reply: string;
  sources: string[];
  suggested_actions: string[];
}

export const chatApi = {
  message: (payload: { patient_id: string; message: string; context?: string }) =>
    unwrapResponse<ChatMessageResponse>(apiClient.post("/chat/message", payload)),
  history: (patientId: string) => unwrapResponse<ChatHistoryItem[]>(apiClient.get(`/chat/history/${patientId}`)),
};
