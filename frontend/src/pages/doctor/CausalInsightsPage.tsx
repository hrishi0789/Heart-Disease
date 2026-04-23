import { useState } from "react";
import { toast } from "sonner";

import { CounterfactualBarChart } from "@/components/charts/CounterfactualBarChart";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useCausalDag, useCounterfactual } from "@/hooks/useAnalytics";

export default function CausalInsightsPage() {
  const dag = useCausalDag();
  const counterfactual = useCounterfactual();

  const [patientId, setPatientId] = useState("");
  const [intervention, setIntervention] = useState("smoking");
  const [treatmentValue, setTreatmentValue] = useState(0);

  const onRunCounterfactual = async () => {
    if (!patientId) {
      toast.error("Provide a patient ID");
      return;
    }

    try {
      await counterfactual.mutateAsync({
        patient_id: patientId,
        intervention,
        treatment_value: treatmentValue,
      });
      toast.success("Counterfactual estimate generated");
    } catch (error) {
      toast.error(
        error instanceof Error
          ? `${error.message}. This endpoint may be restricted to patient-role tokens.`
          : "Counterfactual run failed"
      );
    }
  };

  const barData = counterfactual.data
    ? [
        { name: "ATE", value: counterfactual.data.ate },
        { name: "Patient Effect", value: counterfactual.data.patient_estimated_effect },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Causal Insights</h1>
        <p className="mt-1 text-sm text-text-muted">Review DAG structure and run exploratory counterfactuals.</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Causal DAG Summary</CardTitle>
            <CardDescription>Derived from offline causal modeling artifacts.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>Nodes: {dag.data?.nodes.length ?? 0}</p>
            <p>Edges: {dag.data?.edges.length ?? 0}</p>
            {(dag.data?.ate_estimates ?? []).map((item) => (
              <div key={item.treatment} className="rounded-lg border border-border-subtle bg-bg-elevated p-3">
                <p className="font-semibold text-text-primary">{item.treatment}</p>
                <p className="text-text-muted">ATE: {item.ate?.toFixed(4)}</p>
                <p className="text-text-muted">Refutation: {item.passes_refutation ? "passed" : "not passed"}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Counterfactual Runner</CardTitle>
            <CardDescription>Run targeted what-if causal estimation.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1.5">
              <Label>Patient ID</Label>
              <Input value={patientId} onChange={(event) => setPatientId(event.target.value)} placeholder="patient UUID" />
            </div>
            <div className="space-y-1.5">
              <Label>Intervention</Label>
              <Select value={intervention} onValueChange={setIntervention}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="smoking">smoking</SelectItem>
                  <SelectItem value="cholesterol">cholesterol</SelectItem>
                  <SelectItem value="BMI">BMI</SelectItem>
                  <SelectItem value="ap_hi">ap_hi</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Treatment Value</Label>
              <Input type="number" value={treatmentValue} onChange={(event) => setTreatmentValue(Number(event.target.value))} />
            </div>
            <Button onClick={onRunCounterfactual} disabled={counterfactual.isPending}>
              {counterfactual.isPending ? "Running..." : "Run Counterfactual"}
            </Button>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Counterfactual Effect</CardTitle>
          <CardDescription>{counterfactual.data?.interpretation ?? "No run yet"}</CardDescription>
        </CardHeader>
        <CardContent>
          <CounterfactualBarChart data={barData} />
        </CardContent>
      </Card>
    </div>
  );
}
