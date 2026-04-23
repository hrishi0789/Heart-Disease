export interface PatientFeatures {
  age: number;
  sex: number;
  cp: number;
  trestbps: number;
  chol: number;
  fbs: number;
  restecg: number;
  thalach: number;
  exang: number;
  oldpeak: number;
  slope: number;
  ca: number;
  thal: number;
  height_cm?: number | null;
  weight_kg?: number | null;
  bmi?: number | null;
  smoking?: boolean | null;
  alcohol_intake?: boolean | null;
  physical_activity?: boolean | null;
}

export interface PatientProfile extends PatientFeatures {
  id: string;
  user_id: string;
  created_at: string;
  updated_at: string;
}
