export interface TwinSnapshot {
  timestamp: string;
  risk_score: number;
  risk_label: string;
  top_shap_features: string[];
}

export interface DigitalTwin {
  id: string;
  patient_id: string;
  twin_state: Record<string, number | string | boolean | null>;
  risk_history: TwinSnapshot[];
  last_updated: string;
  simulation_horizon: number;
}

export interface TwinTrend {
  trend_direction: string;
  slope: number;
  last_5_scores: number[];
  alert_count: number;
}
