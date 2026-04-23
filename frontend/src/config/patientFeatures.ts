import type { PatientFeatures } from "@/types/patient";

export const defaultPatientFeatures: PatientFeatures = {
  age: 52,
  sex: 1,
  cp: 1,
  trestbps: 130,
  chol: 220,
  fbs: 0,
  restecg: 1,
  thalach: 150,
  exang: 0,
  oldpeak: 1.1,
  slope: 2,
  ca: 0,
  thal: 2,
  height_cm: 170,
  weight_kg: 72,
  bmi: 24.9,
  smoking: false,
  alcohol_intake: false,
  physical_activity: true,
};

export const categoricalOptions = {
  sex: [
    { value: 0, label: "Female" },
    { value: 1, label: "Male" },
  ],
  cp: [
    { value: 0, label: "Typical angina" },
    { value: 1, label: "Atypical angina" },
    { value: 2, label: "Non-anginal pain" },
    { value: 3, label: "Asymptomatic" },
  ],
  fbs: [
    { value: 0, label: "< 120 mg/dl" },
    { value: 1, label: ">= 120 mg/dl" },
  ],
  restecg: [
    { value: 0, label: "Normal" },
    { value: 1, label: "ST-T abnormality" },
    { value: 2, label: "LV hypertrophy" },
  ],
  exang: [
    { value: 0, label: "No" },
    { value: 1, label: "Yes" },
  ],
  slope: [
    { value: 0, label: "Upsloping" },
    { value: 1, label: "Flat" },
    { value: 2, label: "Downsloping" },
  ],
  thal: [
    { value: 0, label: "Unknown" },
    { value: 1, label: "Normal" },
    { value: 2, label: "Fixed defect" },
    { value: 3, label: "Reversible defect" },
  ],
};

export const featureLabels: Record<keyof PatientFeatures, string> = {
  age: "Age",
  sex: "Sex",
  cp: "Chest Pain Type",
  trestbps: "Resting Blood Pressure",
  chol: "Cholesterol",
  fbs: "Fasting Blood Sugar",
  restecg: "Resting ECG",
  thalach: "Max Heart Rate",
  exang: "Exercise Angina",
  oldpeak: "Oldpeak",
  slope: "Slope",
  ca: "Number of Vessels",
  thal: "Thalassemia",
  height_cm: "Height (cm)",
  weight_kg: "Weight (kg)",
  bmi: "BMI",
  smoking: "Smoker",
  alcohol_intake: "Alcohol Intake",
  physical_activity: "Physically Active",
};
