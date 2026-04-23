export const queryKeys = {
  me: ["auth", "me"] as const,
  myProfile: ["patient", "my-profile"] as const,
  myHistory: (page: number, pageSize: number) => ["patient", "my-history", page, pageSize] as const,
  patients: (page: number, pageSize: number) => ["doctor", "patients", page, pageSize] as const,
  patientById: (patientId: string) => ["doctor", "patient", patientId] as const,
  predictionHistory: (patientId: string, page: number, pageSize: number) =>
    ["prediction", "history", patientId, page, pageSize] as const,
  twin: ["twin", "me"] as const,
  twinHistory: ["twin", "history"] as const,
  twinTrend: ["twin", "trend"] as const,
  alerts: ["alerts", "me"] as const,
  activeAlerts: ["alerts", "active"] as const,
  recommendations: (patientId: string) => ["recommend", patientId] as const,
  recommendationHistory: (patientId: string, page: number, pageSize: number) =>
    ["recommend", "history", patientId, page, pageSize] as const,
  chatHistory: (patientId: string) => ["chat", "history", patientId] as const,
  fairnessReport: ["fairness", "report"] as const,
  causalDag: ["causal", "dag"] as const,
  featureBounds: ["simulate", "feature-bounds"] as const,
};
