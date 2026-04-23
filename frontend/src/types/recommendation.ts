export interface Recommendation {
  recommendations: Array<{
    title: string;
    description: string;
    priority: "low" | "medium" | "high";
    category: string;
  }>;
  generated_at?: string;
  confidence?: number;
  rationale?: string;
}

export interface RecommendationHistoryItem {
  generated_at: string;
  patient_id: string;
  recommendations: Recommendation["recommendations"];
}
