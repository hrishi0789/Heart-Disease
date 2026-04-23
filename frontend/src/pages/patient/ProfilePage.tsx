import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { Controller, useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { categoricalOptions, defaultPatientFeatures } from "@/config/patientFeatures";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { SkeletonCard } from "@/components/ui/SkeletonCard";
import { Switch } from "@/components/ui/switch";
import { useMyProfile, useUpsertMyProfile } from "@/hooks/usePatients";
import type { PatientFeatures } from "@/types/patient";

const profileSchema = z.object({
  age: z.number().min(18).max(120),
  sex: z.number().min(0).max(1),
  cp: z.number().min(0).max(3),
  trestbps: z.number().min(60).max(250),
  chol: z.number().min(80).max(700),
  fbs: z.number().min(0).max(1),
  restecg: z.number().min(0).max(2),
  thalach: z.number().min(50).max(260),
  exang: z.number().min(0).max(1),
  oldpeak: z.number().min(0).max(10),
  slope: z.number().min(0).max(2),
  ca: z.number().min(0).max(4),
  thal: z.number().min(0).max(3),
  height_cm: z.number().nullable().optional(),
  weight_kg: z.number().nullable().optional(),
  bmi: z.number().nullable().optional(),
  smoking: z.boolean().nullable().optional(),
  alcohol_intake: z.boolean().nullable().optional(),
  physical_activity: z.boolean().nullable().optional(),
});

type ProfileSchema = z.infer<typeof profileSchema>;

const numericFields: Array<{ name: keyof PatientFeatures; label: string; step?: string }> = [
  { name: "age", label: "Age" },
  { name: "trestbps", label: "Resting BP (mmHg)" },
  { name: "chol", label: "Cholesterol (mg/dL)" },
  { name: "thalach", label: "Max Heart Rate" },
  { name: "oldpeak", label: "Oldpeak", step: "0.1" },
  { name: "ca", label: "Major Vessels" },
  { name: "height_cm", label: "Height (cm)" },
  { name: "weight_kg", label: "Weight (kg)", step: "0.1" },
  { name: "bmi", label: "BMI", step: "0.1" },
];

export default function ProfilePage() {
  const profileQuery = useMyProfile();
  const upsert = useUpsertMyProfile();

  const {
    register,
    handleSubmit,
    reset,
    control,
    setValue,
    watch,
    formState: { errors },
  } = useForm<ProfileSchema>({
    resolver: zodResolver(profileSchema),
    defaultValues: defaultPatientFeatures,
  });

  useEffect(() => {
    if (profileQuery.data) {
      reset(profileQuery.data);
    }
  }, [profileQuery.data, reset]);

  const onSubmit = async (values: ProfileSchema) => {
    try {
      await upsert.mutateAsync(values);
      toast.success("Profile saved");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save profile");
    }
  };

  if (profileQuery.isLoading) {
    return <SkeletonCard />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Patient Profile</h1>
        <p className="mt-1 text-sm text-text-muted">Maintain your clinical baseline for accurate predictions.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Clinical Inputs</CardTitle>
          <CardDescription>These values are used by prediction and simulation engines.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-2">
                <Label>Sex</Label>
                <Select value={String(watch("sex"))} onValueChange={(value) => setValue("sex", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.sex.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Chest Pain Type</Label>
                <Select value={String(watch("cp"))} onValueChange={(value) => setValue("cp", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.cp.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Fasting Blood Sugar</Label>
                <Select value={String(watch("fbs"))} onValueChange={(value) => setValue("fbs", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.fbs.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Resting ECG</Label>
                <Select value={String(watch("restecg"))} onValueChange={(value) => setValue("restecg", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.restecg.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Exercise Angina</Label>
                <Select value={String(watch("exang"))} onValueChange={(value) => setValue("exang", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.exang.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Slope</Label>
                <Select value={String(watch("slope"))} onValueChange={(value) => setValue("slope", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.slope.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Thalassemia</Label>
                <Select value={String(watch("thal"))} onValueChange={(value) => setValue("thal", Number(value))}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {categoricalOptions.thal.map((opt) => (
                      <SelectItem key={opt.value} value={String(opt.value)}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {numericFields.map((field) => (
                <div key={field.name} className="space-y-2">
                  <Label htmlFor={field.name}>{field.label}</Label>
                  <Input id={field.name} type="number" step={field.step ?? "1"} {...register(field.name as keyof ProfileSchema, { valueAsNumber: true })} />
                  {errors[field.name] ? <p className="text-xs text-accent-danger">{String(errors[field.name]?.message ?? "Invalid value")}</p> : null}
                </div>
              ))}
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <Controller
                name="smoking"
                control={control}
                render={({ field }) => (
                  <div className="flex items-center justify-between rounded-xl border border-border-subtle bg-bg-elevated px-4 py-3">
                    <Label>Smoker</Label>
                    <Switch checked={Boolean(field.value)} onCheckedChange={field.onChange} />
                  </div>
                )}
              />
              <Controller
                name="alcohol_intake"
                control={control}
                render={({ field }) => (
                  <div className="flex items-center justify-between rounded-xl border border-border-subtle bg-bg-elevated px-4 py-3">
                    <Label>Alcohol Intake</Label>
                    <Switch checked={Boolean(field.value)} onCheckedChange={field.onChange} />
                  </div>
                )}
              />
              <Controller
                name="physical_activity"
                control={control}
                render={({ field }) => (
                  <div className="flex items-center justify-between rounded-xl border border-border-subtle bg-bg-elevated px-4 py-3">
                    <Label>Physically Active</Label>
                    <Switch checked={Boolean(field.value)} onCheckedChange={field.onChange} />
                  </div>
                )}
              />
            </div>

            <Button type="submit" disabled={upsert.isPending}>
              {upsert.isPending ? "Saving..." : "Save profile"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
