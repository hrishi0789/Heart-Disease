import { useEffect, useState, type ChangeEvent } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";

import { RiskTrendChart } from "@/components/charts/RiskTrendChart";
import { TwinTrajectoryChart } from "@/components/charts/TwinTrajectoryChart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useDoctorPatientAlerts, useManualAlertCheck } from "@/hooks/useAlerts";
import { useDoctorUpsertPatientProfile, usePatientById } from "@/hooks/usePatients";
import { usePredictionHistory } from "@/hooks/usePrediction";
import { useTwinByPatient } from "@/hooks/useDigitalTwin";
import type { PatientProfile } from "@/types/patient";

type ProfilePayload = Omit<PatientProfile, "id" | "user_id" | "created_at" | "updated_at">;

function severityVariant(severity: string): "success" | "warning" | "danger" {
  const value = severity.toLowerCase();
  if (value.includes("high") || value.includes("urgent")) return "danger";
  if (value.includes("medium") || value.includes("moderate")) return "warning";
  return "success";
}

export default function PatientDetailPage() {
  const params = useParams<{ patientId: string }>();
  const patientId = params.patientId ?? "";

  const patient = usePatientById(patientId, Boolean(patientId));
  const upsertPatient = useDoctorUpsertPatientProfile(patientId);
  const history = usePredictionHistory(patientId, 1, 20, Boolean(patientId));
  const alerts = useDoctorPatientAlerts(patientId, Boolean(patientId));
  const twin = useTwinByPatient(patientId, Boolean(patientId));
  const manualCheck = useManualAlertCheck();
  const [profileEditor, setProfileEditor] = useState("");

  useEffect(() => {
    if (!patient.data) return;
    const {
      id,
      user_id,
      created_at,
      updated_at,
      ...profile
    } = patient.data;
    setProfileEditor(JSON.stringify(profile, null, 2));
  }, [patient.data]);

  const chartData = (history.data?.items ?? []).slice().reverse().map((item) => ({
    time: new Date(item.predicted_at).toLocaleDateString(),
    risk: item.risk_score_calibrated,
  }));

  const onManualCheck = async () => {
    try {
      await manualCheck.mutateAsync(patientId);
      toast.success("Alert check triggered");
      alerts.refetch();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to run alert check");
    }
  };

  const onSaveProfile = async () => {
    try {
      const payload = JSON.parse(profileEditor) as ProfilePayload;
      await upsertPatient.mutateAsync(payload);
      toast.success("Patient profile updated");
      patient.refetch();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to update patient profile");
    }
  };

  const onUploadJson = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = () => {
      try {
        const value = String(reader.result ?? "");
        JSON.parse(value);
        setProfileEditor(value);
        toast.success("Profile JSON loaded");
      } catch {
        toast.error("Invalid JSON file");
      }
    };
    reader.onerror = () => {
      toast.error("Failed to read JSON file");
    };
    reader.readAsText(file);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Patient Detail</h1>
        <p className="mt-1 text-sm text-text-muted font-mono">{patientId}</p>
      </div>

      <section className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Clinical Snapshot</CardTitle>
            <CardDescription>Latest profile fields with doctor edit controls</CardDescription>
          </CardHeader>
          <CardContent className="space-y-1 text-sm text-text-secondary">
            <p>Age: {patient.data?.age ?? "-"}</p>
            <p>Cholesterol: {patient.data?.chol ?? "-"}</p>
            <p>BP: {patient.data?.trestbps ?? "-"}</p>
            <p>BMI: {patient.data?.bmi ?? "-"}</p>
            <p>Smoker: {String(patient.data?.smoking ?? false)}</p>
            <Textarea
              className="mt-3 min-h-[220px] font-mono text-xs"
              value={profileEditor}
              onChange={(event) => setProfileEditor(event.target.value)}
              placeholder="Edit patient profile JSON"
            />
            <Input type="file" accept="application/json" onChange={onUploadJson} />
            <Button onClick={onSaveProfile} disabled={upsertPatient.isPending || !profileEditor.trim()}>
              {upsertPatient.isPending ? "Saving..." : "Save Profile"}
            </Button>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Risk Timeline</CardTitle>
            <CardDescription>Prediction history for this patient</CardDescription>
          </CardHeader>
          <CardContent>
            <RiskTrendChart data={chartData} />
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Alerts</CardTitle>
            <CardDescription>Current patient alert stream</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button onClick={onManualCheck} disabled={manualCheck.isPending}>
              Trigger Manual Alert Check
            </Button>
            {(alerts.data ?? []).map((alert) => (
              <div key={alert.id} className="rounded-lg border border-border-subtle bg-bg-elevated p-3">
                <div className="mb-1 flex items-center justify-between">
                  <p className="font-semibold text-text-primary">{alert.feature}</p>
                  <Badge variant={severityVariant(alert.severity)}>{alert.severity}</Badge>
                </div>
                <p className="text-sm text-text-secondary">{alert.suggestion}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Digital Twin Proxy</CardTitle>
            <CardDescription>Current signed-in doctor's twin view placeholder</CardDescription>
          </CardHeader>
          <CardContent>
            <TwinTrajectoryChart
              data={(twin.data?.risk_history ?? []).map((point, idx) => ({
                step: idx + 1,
                risk: point.risk_score,
              }))}
            />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
