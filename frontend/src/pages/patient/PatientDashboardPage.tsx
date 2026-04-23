import { motion } from "framer-motion";
import { Bell, HeartPulse, Sparkles, TrendingUp } from "lucide-react";

import { RiskTrendChart } from "@/components/charts/RiskTrendChart";
import { AnimatedNumber } from "@/components/ui/AnimatedNumber";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { RiskGauge } from "@/components/ui/RiskGauge";
import { SkeletonCard } from "@/components/ui/SkeletonCard";
import { useMyActiveAlerts } from "@/hooks/useAlerts";
import { useMyHistory, useMyProfile } from "@/hooks/usePatients";
import { useMyTwinTrend } from "@/hooks/useDigitalTwin";
import { formatDate, formatPercent } from "@/lib/utils";

export default function PatientDashboardPage() {
  const profile = useMyProfile();
  const history = useMyHistory(1, 10);
  const alerts = useMyActiveAlerts();
  const trend = useMyTwinTrend();

  if (profile.isLoading || history.isLoading || alerts.isLoading) {
    return (
      <div className="grid gap-4 lg:grid-cols-2">
        <SkeletonCard />
        <SkeletonCard />
      </div>
    );
  }

  const latest = history.data?.items?.[0];
  const chartData =
    history.data?.items
      ?.slice()
      .reverse()
      .map((entry) => ({
        time: new Date(entry.predicted_at).toLocaleDateString(),
        risk: entry.risk_score_calibrated,
      })) ?? [];

  const risk = latest?.risk_score_calibrated ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold">Patient Overview</h1>
          <p className="text-sm text-text-muted">Track your cardiovascular risk trajectory and guidance.</p>
        </div>
        <Badge variant="info" className="px-3 py-1 text-xs">
          <Sparkles className="mr-1 h-3.5 w-3.5" />
          AI-powered insights
        </Badge>
      </div>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <Card>
            <CardHeader className="pb-3">
              <CardDescription>Current Risk</CardDescription>
              <CardTitle className="text-2xl">
                <AnimatedNumber value={risk * 100} decimals={1} suffix="%" />
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-text-muted">Updated {latest ? formatDate(latest.predicted_at) : "Not available"}</CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }}>
          <Card>
            <CardHeader className="pb-3">
              <CardDescription>Unacknowledged Alerts</CardDescription>
              <CardTitle className="flex items-center gap-2 text-2xl">
                <Bell className="h-5 w-5 text-accent-warning" />
                {alerts.data?.length ?? 0}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-text-muted">Monitor your active risk triggers.</CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <Card>
            <CardHeader className="pb-3">
              <CardDescription>Trend Direction</CardDescription>
              <CardTitle className="flex items-center gap-2 text-2xl capitalize">
                <TrendingUp className="h-5 w-5 text-accent-primary" />
                {trend.data?.trend_direction ?? "stable"}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-text-muted">Slope: {(trend.data?.slope ?? 0).toFixed(4)}</CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
          <Card>
            <CardHeader className="pb-3">
              <CardDescription>Latest Label</CardDescription>
              <CardTitle className="flex items-center gap-2 text-2xl capitalize">
                <HeartPulse className="h-5 w-5 text-accent-rose" />
                {latest?.risk_label ?? "N/A"}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-text-muted">Profile completeness boosts model confidence.</CardContent>
          </Card>
        </motion.div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[360px,1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Risk Gauge</CardTitle>
            <CardDescription>Calibrated probability of cardiovascular risk</CardDescription>
          </CardHeader>
          <CardContent>
            <RiskGauge value={risk} label={latest ? `Latest: ${formatPercent(risk, 1)}` : "No prediction yet"} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Risk Trend</CardTitle>
            <CardDescription>Recent prediction history (last 10 records)</CardDescription>
          </CardHeader>
          <CardContent>
            <RiskTrendChart data={chartData} />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
