import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { defaultPatientFeatures } from "@/config/patientFeatures";
import { FeatureImportanceChart } from "@/components/charts/FeatureImportanceChart";
import { ModelComparisonChart } from "@/components/charts/ModelComparisonChart";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RiskGauge } from "@/components/ui/RiskGauge";
import { ShapBar } from "@/components/ui/ShapBar";
import { useMyProfile } from "@/hooks/usePatients";
import { usePredictRisk } from "@/hooks/usePrediction";
import type { PatientFeatures } from "@/types/patient";

const schema = z.object({
  age: z.number(),
  sex: z.number(),
  cp: z.number(),
  trestbps: z.number(),
  chol: z.number(),
  fbs: z.number(),
  restecg: z.number(),
  thalach: z.number(),
  exang: z.number(),
  oldpeak: z.number(),
  slope: z.number(),
  ca: z.number(),
  thal: z.number(),
  height_cm: z.number().optional().nullable(),
  weight_kg: z.number().optional().nullable(),
  bmi: z.number().optional().nullable(),
  smoking: z.boolean().optional().nullable(),
  alcohol_intake: z.boolean().optional().nullable(),
  physical_activity: z.boolean().optional().nullable(),
});

const editableFields: Array<{ key: keyof PatientFeatures; label: string; step?: string }> = [
  { key: "age", label: "Age" },
  { key: "trestbps", label: "Resting BP" },
  { key: "chol", label: "Cholesterol" },
  { key: "thalach", label: "Max Heart Rate" },
  { key: "oldpeak", label: "Oldpeak", step: "0.1" },
  { key: "bmi", label: "BMI", step: "0.1" },
];

export default function RiskPredictionPage() {
  const profile = useMyProfile();
  const predict = usePredictRisk();

  const { register, handleSubmit, reset } = useForm<PatientFeatures>({
    resolver: zodResolver(schema),
    defaultValues: defaultPatientFeatures,
  });

  useEffect(() => {
    if (profile.data) {
      reset(profile.data);
    }
  }, [profile.data, reset]);

  const onSubmit = async (values: PatientFeatures) => {
    try {
      await predict.mutateAsync(values);
      toast.success("Risk prediction complete");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Prediction failed");
    }
  };

  const result = predict.data;
  const modelData = Object.entries(result?.model_scores ?? {}).map(([model, score]) => ({ model, score }));
  const featureData = (result?.top_features ?? []).map((item) => ({ feature: item.feature, shap: item.shap_value }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Risk Prediction</h1>
        <p className="mt-1 text-sm text-text-muted">Run real-time ensemble prediction and inspect model confidence.</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-[380px,1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Prediction Inputs</CardTitle>
            <CardDescription>Edit key fields before running inference.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={handleSubmit(onSubmit)}>
              <div className="grid gap-3 sm:grid-cols-2">
                {editableFields.map((field) => (
                  <div key={field.key} className="space-y-1.5">
                    <Label htmlFor={field.key}>{field.label}</Label>
                    <Input
                      id={field.key}
                      type="number"
                      step={field.step ?? "1"}
                      {...register(field.key, {
                        valueAsNumber: true,
                      })}
                    />
                  </div>
                ))}
              </div>

              <Button type="submit" className="w-full" disabled={predict.isPending}>
                {predict.isPending ? "Predicting..." : "Predict Risk"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Prediction Result</CardTitle>
            <CardDescription>Calibrated output and top contributing features.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 xl:grid-cols-[300px,1fr]">
            <RiskGauge value={result?.risk_score_calibrated ?? 0} label={result?.risk_label ?? "Awaiting prediction"} />
            <div className="space-y-4">
              <div className="rounded-xl border border-border-subtle bg-bg-elevated p-4">
                <p className="text-sm font-semibold text-text-secondary">Top Feature Drivers</p>
                <ShapBar features={result?.top_features ?? []} className="mt-3" />
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <div className="rounded-xl border border-border-subtle bg-bg-elevated p-3">
                  <p className="mb-2 text-sm font-semibold text-text-secondary">Feature Importance</p>
                  <FeatureImportanceChart data={featureData} />
                </div>
                <div className="rounded-xl border border-border-subtle bg-bg-elevated p-3">
                  <p className="mb-2 text-sm font-semibold text-text-secondary">Model Agreement</p>
                  <ModelComparisonChart data={modelData} />
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
