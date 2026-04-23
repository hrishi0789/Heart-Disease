export interface TopFeature {
  feature: string;
  value: number;
  shap_value: number;
  direction: string;
}

export interface RiskPrediction {
  risk_score_raw: number;
  risk_score_calibrated: number;
  risk_label: string;
  model_scores: Record<string, number>;
  top_features: TopFeature[];
  record_id: string;
}

export interface RiskRecord {
  id: string;
  patient_id: string;
  predicted_at: string;
  risk_score_raw: number;
  risk_score_calibrated: number;
  risk_label: string;
  model_used: string;
  shap_values: Record<string, number>;
  top_features: TopFeature[];
  input_snapshot: Record<string, number | string | boolean | null>;
}
