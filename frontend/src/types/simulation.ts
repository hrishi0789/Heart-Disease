export interface ScenarioResult {
  base_risk: number;
  modified_risk: number;
  risk_delta: number;
  risk_delta_pct: number;
  shap_delta: Record<string, number>;
  interpretation: string;
  scenario_id: string;
}

export interface SensitivityResult {
  feature: string;
  values: number[];
  risk_scores: number[];
  optimal_value: number;
  current_value: number;
}

export interface TimeSimulationResult {
  time_steps: number[];
  predicted_risks: number[];
  feature_trajectories: Record<string, number[]>;
  trend: string;
}
