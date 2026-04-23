import { apiClient, unwrapResponse } from "@/config/api";

export interface FairnessGroupMetric {
  group: string;
  sensitive_feature: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  fpr: number;
  fnr: number;
}

export interface FairnessReport {
  demographic_parity_difference: number;
  equalized_odds_difference: number;
  group_metrics: FairnessGroupMetric[];
  flagged_groups: Array<{ group: string; metric: string; value: number; threshold: number }>;
  last_computed: string;
}

export const fairnessApi = {
  report: () => unwrapResponse<FairnessReport>(apiClient.get("/fairness/report")),
};
