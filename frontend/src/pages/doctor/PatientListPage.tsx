import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { ROUTES } from "@/config/routes";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useDoctorCreatePatient, useDoctorUploadPatientJson, usePatientList } from "@/hooks/usePatients";
import type { PatientProfile } from "@/types/patient";

type ProfilePayload = Omit<PatientProfile, "id" | "user_id" | "created_at" | "updated_at">;

const defaultProfilePayload = {
  age: 40,
  sex: 0,
  cp: 0,
  trestbps: 112,
  chol: 176,
  fbs: 0,
  restecg: 0,
  thalach: 171,
  exang: 0,
  oldpeak: 0.4,
  slope: 2,
  ca: 0,
  thal: 2,
  height_cm: 166,
  weight_kg: 61,
  bmi: 22.1,
  smoking: false,
  alcohol_intake: false,
  physical_activity: true,
};

const defaultOnboardingPayload = {
  user: {
    email: "new.patient@example.com",
    full_name: "New Patient",
    password: "TempPass123!",
  },
  profile: defaultProfilePayload,
};

export default function PatientListPage() {
  const [search, setSearch] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [profileJson, setProfileJson] = useState(JSON.stringify(defaultProfilePayload, null, 2));
  const [onboardingJson, setOnboardingJson] = useState(JSON.stringify(defaultOnboardingPayload, null, 2));

  const navigate = useNavigate();
  const patients = usePatientList(1, 200);
  const createPatient = useDoctorCreatePatient();
  const uploadPatientJson = useDoctorUploadPatientJson();

  const filtered = useMemo(() => {
    const query = search.toLowerCase().trim();
    if (!query) return patients.data?.items ?? [];
    return (patients.data?.items ?? []).filter((item) =>
      [item.id, String(item.age), String(item.chol), String(item.trestbps)].some((value) =>
        value.toLowerCase().includes(query)
      )
    );
  }, [patients.data?.items, search]);

  const readFileAsText = (file: File) =>
    new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result ?? ""));
      reader.onerror = () => reject(reader.error ?? new Error("Failed to read file"));
      reader.readAsText(file);
    });

  const handleCreatePatient = async () => {
    try {
      const profile = JSON.parse(profileJson) as ProfilePayload;
      const result = await createPatient.mutateAsync({
        email,
        full_name: fullName,
        password: password.trim() ? password : undefined,
        profile,
      });

      const tempPassword = result.temporary_password;
      toast.success(
        tempPassword
          ? `Patient created. Temporary password: ${tempPassword}`
          : "Patient account created"
      );

      setEmail("");
      setFullName("");
      setPassword("");
      setProfileJson(JSON.stringify(defaultProfilePayload, null, 2));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to create patient");
    }
  };

  const handleCreateFromOnboardingJson = async () => {
    try {
      const payload = JSON.parse(onboardingJson) as Record<string, unknown>;
      const result = await uploadPatientJson.mutateAsync({ payload });
      const tempPassword = result.temporary_password;
      toast.success(
        tempPassword
          ? `Patient created from JSON. Temporary password: ${tempPassword}`
          : "Patient created from JSON"
      );
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to upload JSON payload");
    }
  };

  const handleProfileFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await readFileAsText(file);
      JSON.parse(text);
      setProfileJson(text);
      toast.success("Profile JSON loaded");
    } catch {
      toast.error("Invalid JSON file");
    }
  };

  const handleOnboardingFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await readFileAsText(file);
      JSON.parse(text);
      setOnboardingJson(text);
      toast.success("Onboarding JSON loaded");
    } catch {
      toast.error("Invalid JSON file");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Patient Directory</h1>
        <p className="mt-1 text-sm text-text-muted">Browse patient profiles and drill into detailed clinical timelines.</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Add Patient Manually</CardTitle>
            <CardDescription>Create patient account and set profile fields directly.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Input value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Patient email" />
            <Input value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="Patient full name" />
            <Input
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Password (optional, auto-generated if empty)"
              type="password"
            />
            <Textarea
              className="min-h-[220px] font-mono text-xs"
              value={profileJson}
              onChange={(event) => setProfileJson(event.target.value)}
              placeholder="Patient profile JSON"
            />
            <Input type="file" accept="application/json" onChange={handleProfileFileUpload} />
            <Button
              onClick={handleCreatePatient}
              disabled={createPatient.isPending || !email.trim() || !fullName.trim()}
            >
              {createPatient.isPending ? "Creating..." : "Create Patient"}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Upload Full Onboarding JSON</CardTitle>
            <CardDescription>Supports user/profile JSON in one payload.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Textarea
              className="min-h-[220px] font-mono text-xs"
              value={onboardingJson}
              onChange={(event) => setOnboardingJson(event.target.value)}
              placeholder='{"user": {...}, "profile": {...}}'
            />
            <Input type="file" accept="application/json" onChange={handleOnboardingFileUpload} />
            <Button onClick={handleCreateFromOnboardingJson} disabled={uploadPatientJson.isPending}>
              {uploadPatientJson.isPending ? "Uploading..." : "Create From JSON"}
            </Button>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Patient Registry</CardTitle>
          <CardDescription>Total records: {patients.data?.total ?? 0}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by patient ID, age, cholesterol, BP..." />

          <div className="fancy-scrollbar overflow-x-auto">
            <table className="w-full min-w-[760px] text-sm">
              <thead>
                <tr className="border-b border-border-subtle text-left text-text-muted">
                  <th className="px-3 py-2">Patient ID</th>
                  <th className="px-3 py-2">Age</th>
                  <th className="px-3 py-2">Chol</th>
                  <th className="px-3 py-2">BP</th>
                  <th className="px-3 py-2">BMI</th>
                  <th className="px-3 py-2">Flags</th>
                  <th className="px-3 py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((patient) => {
                  const highRisk = patient.chol > 240 || patient.trestbps > 140 || (patient.bmi ?? 0) > 30;
                  return (
                    <tr key={patient.id} className="border-b border-border-subtle/60">
                      <td className="px-3 py-2 font-mono text-xs text-text-secondary">{patient.id}</td>
                      <td className="px-3 py-2">{patient.age}</td>
                      <td className="px-3 py-2">{patient.chol}</td>
                      <td className="px-3 py-2">{patient.trestbps}</td>
                      <td className="px-3 py-2">{patient.bmi?.toFixed(1) ?? "-"}</td>
                      <td className="px-3 py-2">
                        <Badge variant={highRisk ? "danger" : "success"}>{highRisk ? "Review" : "Stable"}</Badge>
                      </td>
                      <td className="px-3 py-2">
                        <Button
                          size="sm"
                          onClick={() => navigate(ROUTES.doctor.patientDetail.replace(":patientId", patient.id))}
                        >
                          Open
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
