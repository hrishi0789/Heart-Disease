export interface FairnessMetric {
  metric: string;
  value: number;
  threshold: number;
  status: "pass" | "warn" | "fail";
}

export interface FairnessReport {
  generated_at: string;
  summary: string;
  metrics: FairnessMetric[];
  by_group: Record<string, Record<string, number>>;
}

export interface CausalDagNode {
  id: string;
  label: string;
  group?: string;
}

export interface CausalDagEdge {
  source: string;
  target: string;
  weight?: number;
}

export interface CausalDagPayload {
  nodes: CausalDagNode[];
  edges: CausalDagEdge[];
}

export interface CounterfactualResult {
  intervention: string;
  treatment_value: number;
  baseline_risk: number;
  counterfactual_risk: number;
  effect_size: number;
  interpretation: string;
}
