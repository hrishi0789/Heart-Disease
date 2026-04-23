import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useMyProfile } from "@/hooks/usePatients";
import { useGenerateRecommendations, useRecommendationHistory } from "@/hooks/useRecommendations";
import { formatPercent } from "@/lib/utils";

export default function RecommendationsPage() {
  const profile = useMyProfile();
  const generate = useGenerateRecommendations();
  const history = useRecommendationHistory(profile.data?.id ?? "", 1, 10, Boolean(profile.data?.id));

  const onGenerate = async () => {
    if (!profile.data) return;
    try {
      await generate.mutateAsync(profile.data.id);
      toast.success("Recommendations generated");
      history.refetch();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to generate recommendations");
    }
  };

  const latest = generate.data ?? history.data?.items?.[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Personalized Recommendations</h1>
        <p className="mt-1 text-sm text-text-muted">Actionable interventions generated from your latest risk context.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Generate Plan</CardTitle>
          <CardDescription>Create a prioritized intervention stack from your profile and risk.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={onGenerate} disabled={!profile.data || generate.isPending}>
            {generate.isPending ? "Generating..." : "Generate Recommendations"}
          </Button>
        </CardContent>
      </Card>

      {latest ? (
        <Card>
          <CardHeader>
            <CardTitle>Latest Recommendations</CardTitle>
            <CardDescription>
              Goal risk: {formatPercent(latest.intervention_plan.goal_risk, 1)} | confidence: {formatPercent(latest.intervention_plan.confidence, 1)}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {latest.recommendations.map((item) => (
              <div key={item.id ?? item.title} className="rounded-xl border border-border-subtle bg-bg-elevated p-4">
                <div className="mb-1 flex items-center justify-between gap-2">
                  <h3 className="font-semibold text-text-primary">{item.title}</h3>
                  <Badge
                    variant={item.priority === "urgent" || item.priority === "high" ? "danger" : item.priority === "medium" ? "warning" : "success"}
                  >
                    {item.priority}
                  </Badge>
                </div>
                <p className="text-sm text-text-secondary">{item.description}</p>
                <p className="mt-2 text-xs text-text-muted">
                  Category: {item.category} | Estimated reduction: {formatPercent(item.estimated_risk_reduction ?? 0, 1)}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Recent Recommendation History</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {(history.data?.items ?? []).map((entry) => (
            <div key={entry.generated_at} className="rounded-lg border border-border-subtle bg-bg-elevated p-3 text-sm">
              <p className="font-medium text-text-primary">{new Date(entry.generated_at).toLocaleString()}</p>
              <p className="text-xs text-text-muted">{entry.recommendations.length} recommendations</p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
