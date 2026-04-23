import { apiClient, unwrapResponse } from "@/config/api";

export interface ShapExplanation {
  shap_values: Record<string, number>;
  expected_value: number;
  force_plot_data: {
    base: number;
    contributions: Record<string, number>;
  };
  waterfall_data: {
    top_features: Array<{ feature: string; value: number; shap_value: number; direction: string }>;
  };
  summary: string;
}

export interface LimeExplanation {
  lime_features: Array<{ feature: string; weight: number; value: number }>;
  intercept: number;
  prediction_local: number;
}

export interface GlobalExplanation {
  global_shap: Array<{ feature: string; mean_abs_shap: number; rank: number }>;
  feature_descriptions: Record<string, string>;
}

export const explanationApi = {
  shap: (payload: { patient_id: string; record_id: string }) =>
    unwrapResponse<ShapExplanation>(apiClient.post("/explain/shap", payload)),
  lime: (payload: { patient_id: string; record_id: string }) =>
    unwrapResponse<LimeExplanation>(apiClient.post("/explain/lime", payload)),
  global: () => unwrapResponse<GlobalExplanation>(apiClient.get("/explain/global")),
};
