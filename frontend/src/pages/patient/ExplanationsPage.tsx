import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";

import { explanationApi } from "@/api/explanation.api";
import { FeatureImportanceChart } from "@/components/charts/FeatureImportanceChart";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useMyHistory, useMyProfile } from "@/hooks/usePatients";

export default function ExplanationsPage() {
  const profile = useMyProfile();
  const history = useMyHistory(1, 25);
  const globalQuery = useQuery({ queryKey: ["explain", "global"], queryFn: explanationApi.global });

  const [recordId, setRecordId] = useState<string>("");

  const shapMutation = useMutation({
    mutationFn: explanationApi.shap,
    onError: (error) => toast.error(error instanceof Error ? error.message : "Could not load SHAP explanation"),
  });

  const limeMutation = useMutation({
    mutationFn: explanationApi.lime,
    onError: (error) => toast.error(error instanceof Error ? error.message : "Could not load LIME explanation"),
  });

  const records = history.data?.items ?? [];
  const selectedRecord = useMemo(() => records.find((item) => item.id === recordId), [recordId, records]);

  const runExplain = async () => {
    if (!profile.data || !recordId) return;
    await Promise.all([
      shapMutation.mutateAsync({ patient_id: profile.data.id, record_id: recordId }),
      limeMutation.mutateAsync({ patient_id: profile.data.id, record_id: recordId }),
    ]);
    toast.success("Explanations generated");
  };

  const shapChart = Object.entries(shapMutation.data?.shap_values ?? {}).map(([feature, shap]) => ({ feature, shap }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Explainability Center</h1>
        <p className="mt-1 text-sm text-text-muted">Interrogate your predictions with SHAP and LIME perspectives.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Record Selection</CardTitle>
          <CardDescription>Choose a prediction record to inspect local explanations.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-[1fr,auto] sm:items-end">
          <div className="space-y-2">
            <Select value={recordId} onValueChange={setRecordId}>
              <SelectTrigger>
                <SelectValue placeholder="Select prediction record" />
              </SelectTrigger>
              <SelectContent>
                {records.map((record) => (
                  <SelectItem key={record.id} value={record.id}>
                    {new Date(record.predicted_at).toLocaleString()} | {record.risk_label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <Button onClick={runExplain} disabled={!recordId || !profile.data || shapMutation.isPending || limeMutation.isPending}>
            Generate Explanations
          </Button>
        </CardContent>
      </Card>

      <Tabs defaultValue="shap">
        <TabsList>
          <TabsTrigger value="shap">SHAP</TabsTrigger>
          <TabsTrigger value="lime">LIME</TabsTrigger>
          <TabsTrigger value="global">Global</TabsTrigger>
        </TabsList>

        <TabsContent value="shap">
          <Card>
            <CardHeader>
              <CardTitle>SHAP Attribution</CardTitle>
              <CardDescription>{shapMutation.data?.summary ?? "Feature attributions for selected record"}</CardDescription>
            </CardHeader>
            <CardContent>
              <FeatureImportanceChart data={shapChart} />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="lime">
          <Card>
            <CardHeader>
              <CardTitle>LIME Local Explanation</CardTitle>
              <CardDescription>Surrogate model interpretation around the selected point.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              {(limeMutation.data?.lime_features ?? []).map((item) => (
                <div key={item.feature} className="rounded-lg border border-border-subtle bg-bg-elevated p-3">
                  <p className="font-semibold text-text-primary">{item.feature}</p>
                  <p className="text-text-muted">Weight: {item.weight.toFixed(4)}</p>
                  <p className="text-text-muted">Value: {item.value.toFixed(2)}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="global">
          <Card>
            <CardHeader>
              <CardTitle>Global Importance</CardTitle>
              <CardDescription>Population-level SHAP pattern from model artifacts.</CardDescription>
            </CardHeader>
            <CardContent>
              <FeatureImportanceChart
                data={(globalQuery.data?.global_shap ?? []).map((item) => ({
                  feature: item.feature,
                  shap: item.mean_abs_shap,
                }))}
              />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {selectedRecord ? (
        <Card>
          <CardHeader>
            <CardTitle>Selected Record Snapshot</CardTitle>
          </CardHeader>
          <CardContent>
            <pre className="max-h-72 overflow-auto rounded-lg border border-border-subtle bg-bg-elevated p-3 text-xs">
              {JSON.stringify(selectedRecord.input_snapshot, null, 2)}
            </pre>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
