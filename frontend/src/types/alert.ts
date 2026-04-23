export interface Alert {
  id: string;
  patient_id: string;
  triggered_at: string;
  feature: string;
  current_value: number;
  z_score: number;
  severity: "low" | "medium" | "high" | string;
  suggestion: string;
  is_acknowledged: boolean;
}
