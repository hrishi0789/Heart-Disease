import { FairnessRadarChart } from "@/components/charts/FairnessRadarChart";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useFairnessReport } from "@/hooks/useAnalytics";

export default function FairnessPage() {
  const fairness = useFairnessReport();

  const radarData = [
    { metric: "Demographic Parity", value: 1 - Math.min(1, fairness.data?.demographic_parity_difference ?? 0) },
    { metric: "Equalized Odds", value: 1 - Math.min(1, fairness.data?.equalized_odds_difference ?? 0) },
    {
      metric: "Recall Stability",
      value:
        (fairness.data?.group_metrics ?? []).length > 0
          ? (fairness.data?.group_metrics ?? []).reduce((acc, row) => acc + row.recall, 0) /
            (fairness.data?.group_metrics ?? []).length
          : 0,
    },
    {
      metric: "Precision Stability",
      value:
        (fairness.data?.group_metrics ?? []).length > 0
          ? (fairness.data?.group_metrics ?? []).reduce((acc, row) => acc + row.precision, 0) /
            (fairness.data?.group_metrics ?? []).length
          : 0,
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Fairness Monitoring</h1>
        <p className="mt-1 text-sm text-text-muted">Audit model equity metrics across sensitive groups.</p>
      </div>

      <section className="grid gap-4 lg:grid-cols-[360px,1fr]">
        <Card>
          <CardHeader>
            <CardTitle>Fairness Radar</CardTitle>
            <CardDescription>Higher values are better.</CardDescription>
          </CardHeader>
          <CardContent>
            <FairnessRadarChart data={radarData} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Group Metrics</CardTitle>
            <CardDescription>{fairness.data?.group_metrics.length ?? 0} group rows loaded</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            {(fairness.data?.group_metrics ?? []).map((row) => {
              const risk = row.recall < 0.7 || row.fpr > 0.35;
              return (
                <div key={`${row.group}-${row.sensitive_feature}`} className="rounded-lg border border-border-subtle bg-bg-elevated p-3 text-sm">
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <p className="font-semibold text-text-primary">{row.group}</p>
                    <Badge variant={risk ? "danger" : "success"}>{risk ? "Needs Review" : "Healthy"}</Badge>
                  </div>
                  <p className="text-text-muted">Feature: {row.sensitive_feature}</p>
                  <p className="text-text-muted">
                    Recall {row.recall.toFixed(2)} | Precision {row.precision.toFixed(2)} | FPR {row.fpr.toFixed(2)}
                  </p>
                </div>
              );
            })}
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Flagged Groups</CardTitle>
          <CardDescription>Threshold violations requiring mitigation action.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          {(fairness.data?.flagged_groups ?? []).map((item) => (
            <div key={`${item.group}-${item.metric}`} className="rounded-lg border border-border-subtle bg-bg-elevated p-3 text-sm">
              <p className="font-medium text-text-primary">{item.group}</p>
              <p className="text-text-muted">
                {item.metric}: {item.value.toFixed(3)} (threshold {item.threshold.toFixed(3)})
              </p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
