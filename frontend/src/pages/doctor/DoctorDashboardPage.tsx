import { Users, Bell, Scale, TrendingUp } from "lucide-react";

import { RiskTrendChart } from "@/components/charts/RiskTrendChart";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useFairnessReport } from "@/hooks/useAnalytics";
import { usePatientList } from "@/hooks/usePatients";

export default function DoctorDashboardPage() {
  const patients = usePatientList(1, 100);
  const fairness = useFairnessReport();

  const highRiskCount = (patients.data?.items ?? []).filter((item) => item.oldpeak > 2 || item.chol > 240).length;

  const trendData = [
    { time: "W1", risk: 0.52 },
    { time: "W2", risk: 0.49 },
    { time: "W3", risk: 0.55 },
    { time: "W4", risk: 0.51 },
    { time: "W5", risk: 0.47 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Doctor Command Center</h1>
        <p className="mt-1 text-sm text-text-muted">Population surveillance, fairness monitoring, and proactive triage.</p>
      </div>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Total Patients</CardDescription>
            <CardTitle className="flex items-center gap-2 text-2xl">
              <Users className="h-5 w-5 text-accent-primary" />
              {patients.data?.total ?? 0}
            </CardTitle>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>High-Risk Profile Flags</CardDescription>
            <CardTitle className="flex items-center gap-2 text-2xl">
              <Bell className="h-5 w-5 text-accent-danger" />
              {highRiskCount}
            </CardTitle>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Demographic Parity Delta</CardDescription>
            <CardTitle className="flex items-center gap-2 text-2xl">
              <Scale className="h-5 w-5 text-accent-warning" />
              {(fairness.data?.demographic_parity_difference ?? 0).toFixed(3)}
            </CardTitle>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Equalized Odds Delta</CardDescription>
            <CardTitle className="flex items-center gap-2 text-2xl">
              <TrendingUp className="h-5 w-5 text-accent-teal" />
              {(fairness.data?.equalized_odds_difference ?? 0).toFixed(3)}
            </CardTitle>
          </CardHeader>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Population Risk Trend</CardTitle>
          <CardDescription>Rolling cohort trend for monitoring model behavior.</CardDescription>
        </CardHeader>
        <CardContent>
          <RiskTrendChart data={trendData} />
        </CardContent>
      </Card>
    </div>
  );
}
