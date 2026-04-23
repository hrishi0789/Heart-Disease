import { apiClient, unwrapResponse } from "@/config/api";
import type { PaginatedResponse } from "@/types/common";

export interface RecommendationItem {
  id: string;
  category: string;
  title: string;
  description: string;
  priority: string;
  estimated_risk_reduction: number;
  source: string;
  similar_patients_improved: number;
}

export interface RecommendationResult {
  recommendations: RecommendationItem[];
  intervention_plan: {
    goal_risk: number;
    confidence: number;
    interventions: Array<{
      action: string;
      expected_impact: number;
    }>;
  };
}

export const recommendationsApi = {
  generate: (patientId: string) => unwrapResponse<RecommendationResult>(apiClient.post("/recommend/", { patient_id: patientId })),
  history: (patientId: string, page = 1, pageSize = 20) =>
    unwrapResponse<PaginatedResponse<RecommendationResult & { generated_at: string; patient_id: string }>>(
      apiClient.get(`/recommend/history/${patientId}`, {
        params: { page, page_size: pageSize },
      })
    ),
};
