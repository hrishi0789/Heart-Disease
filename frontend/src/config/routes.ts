export const ROUTES = {
  login: "/login",
  register: "/register",
  patient: {
    dashboard: "/patient/dashboard",
    profile: "/patient/profile",
    prediction: "/patient/prediction",
    simulation: "/patient/simulation",
    twin: "/patient/twin",
    explanations: "/patient/explanations",
    recommendations: "/patient/recommendations",
    alerts: "/patient/alerts",
    chat: "/patient/chat",
  },
  doctor: {
    dashboard: "/doctor/dashboard",
    patients: "/doctor/patients",
    patientDetail: "/doctor/patients/:patientId",
    fairness: "/doctor/fairness",
    causal: "/doctor/causal",
  },
} as const;

export const DEFAULT_HOME_BY_ROLE = {
  patient: ROUTES.patient.dashboard,
  doctor: ROUTES.doctor.dashboard,
} as const;
