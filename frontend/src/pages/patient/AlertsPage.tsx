import { toast } from "sonner";

import { AlertSeverityPieChart } from "@/components/charts/AlertSeverityPieChart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAcknowledgeAlert, useMyAlerts, useMyActiveAlerts } from "@/hooks/useAlerts";

function normalizeSeverity(raw: string) {
  const value = raw.toLowerCase();
  if (value.includes("high") || value.includes("urgent")) return "high";
  if (value.includes("medium") || value.includes("moderate")) return "medium";
  return "low";
}

export default function AlertsPage() {
  const alerts = useMyAlerts();
  const active = useMyActiveAlerts();
  const acknowledge = useAcknowledgeAlert();

  const severityCounts = (alerts.data ?? []).reduce(
    (acc, alert) => {
      const key = normalizeSeverity(alert.severity);
      acc[key] += 1;
      return acc;
    },
    { low: 0, medium: 0, high: 0 }
  );

  const chartData = [
    { name: "Low", value: severityCounts.low },
    { name: "Medium", value: severityCounts.medium },
    { name: "High", value: severityCounts.high },
  ];

  const onAcknowledge = async (alertId: string) => {
    try {
      await acknowledge.mutateAsync(alertId);
      toast.success("Alert acknowledged");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to acknowledge alert");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Risk Alerts</h1>
        <p className="mt-1 text-sm text-text-muted">Monitor and acknowledge triggers from your risk monitoring pipeline.</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-[360px,1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Severity Distribution</CardTitle>
            <CardDescription>All alerts by severity</CardDescription>
          </CardHeader>
          <CardContent>
            <AlertSeverityPieChart data={chartData} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Active Alerts</CardTitle>
            <CardDescription>{active.data?.length ?? 0} unacknowledged alerts</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {(active.data ?? []).map((alert) => (
              <div key={alert.id} className="rounded-xl border border-border-subtle bg-bg-elevated p-4">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-text-primary">{alert.feature}</p>
                    <p className="text-xs text-text-muted">{new Date(alert.triggered_at).toLocaleString()}</p>
                  </div>
                  <Badge
                    variant={
                      normalizeSeverity(alert.severity) === "high"
                        ? "danger"
                        : normalizeSeverity(alert.severity) === "medium"
                          ? "warning"
                          : "success"
                    }
                  >
                    {alert.severity}
                  </Badge>
                </div>
                <p className="text-sm text-text-secondary">{alert.suggestion}</p>
                <div className="mt-3 flex items-center justify-between text-xs text-text-muted">
                  <span>Current: {alert.current_value.toFixed(2)} | z-score: {alert.z_score.toFixed(2)}</span>
                  <Button size="sm" variant="secondary" onClick={() => onAcknowledge(alert.id)}>
                    Acknowledge
                  </Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
