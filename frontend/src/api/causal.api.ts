import { apiClient, unwrapResponse } from "@/config/api";

export interface CausalDagResult {
  nodes: Array<{ id: string; label: string; type: string }>;
  edges: Array<{ source: string; target: string; effect_size: number | null; p_value: number | null }>;
  ate_estimates: Array<{
    treatment: string;
    control: string;
    outcome: string;
    ate: number;
    confidence_interval: [number, number] | null;
    p_value: number | null;
    passes_refutation: boolean;
  }>;
}

export interface CounterfactualResult {
  intervention: string;
  ate: number;
  patient_estimated_effect: number;
  interpretation: string;
}

export const causalApi = {
  dag: () => unwrapResponse<CausalDagResult>(apiClient.get("/causal/dag")),
  counterfactual: (payload: { patient_id: string; intervention: string; treatment_value: number }) =>
    unwrapResponse<CounterfactualResult>(apiClient.post("/causal/counterfactual", payload)),
};
