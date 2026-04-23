import { useMemo, useState } from "react";
import { toast } from "sonner";

import { SensitivityLineChart } from "@/components/charts/SensitivityLineChart";
import { TwinTrajectoryChart } from "@/components/charts/TwinTrajectoryChart";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useMyProfile } from "@/hooks/usePatients";
import { useFeatureBounds, useRunScenario, useSensitivity, useTimeSimulation } from "@/hooks/useSimulation";
import { formatPercent } from "@/lib/utils";

export default function SimulationPage() {
  const profile = useMyProfile();
  const bounds = useFeatureBounds();
  const scenario = useRunScenario();
  const sensitivity = useSensitivity();
  const timeSimulation = useTimeSimulation();

  const [modFeature, setModFeature] = useState("chol");
  const [modValue, setModValue] = useState<number>(200);
  const [sensitivityFeature, setSensitivityFeature] = useState("chol");
  const [horizon, setHorizon] = useState(5);

  const availableFeatures = useMemo(() => Object.keys(bounds.data ?? {}).sort(), [bounds.data]);

  const runScenario = async () => {
    if (!profile.data) return;
    try {
      await scenario.mutateAsync({
        patient_id: profile.data.id,
        modifications: { [modFeature]: modValue },
        explain: true,
      });
      toast.success("Scenario simulation complete");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Simulation failed");
    }
  };

  const runSensitivity = async () => {
    if (!profile.data) return;
    try {
      await sensitivity.mutateAsync({
        patient_id: profile.data.id,
        feature: sensitivityFeature,
        steps: 20,
      });
      toast.success("Sensitivity analysis complete");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Sensitivity analysis failed");
    }
  };

  const runTimeForecast = async () => {
    if (!profile.data) return;
    try {
      await timeSimulation.mutateAsync({
        patient_id: profile.data.id,
        horizon,
      });
      toast.success("Time simulation complete");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Time simulation failed");
    }
  };

  const sensitivityChartData = (sensitivity.data?.values ?? []).map((value, idx) => ({
    value,
    risk: sensitivity.data?.risk_scores[idx] ?? 0,
  }));

  const trajectoryData = (timeSimulation.data?.time_steps ?? []).map((step, idx) => ({
    step,
    risk: timeSimulation.data?.predicted_risks[idx] ?? 0,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Simulation Lab</h1>
        <p className="mt-1 text-sm text-text-muted">Run what-if scenarios, sensitivity sweeps, and time-trajectory forecasts.</p>
      </div>

      <section className="grid gap-4 xl:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>What-if Scenario</CardTitle>
            <CardDescription>Change one variable and quantify risk delta.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-2">
              <Label>Feature</Label>
              <Select value={modFeature} onValueChange={setModFeature}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {availableFeatures.map((feature) => (
                    <SelectItem key={feature} value={feature}>
                      {feature}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Modified Value</Label>
              <Input type="number" value={modValue} onChange={(event) => setModValue(Number(event.target.value))} />
            </div>
            <Button className="w-full" onClick={runScenario} disabled={scenario.isPending || !profile.data}>
              {scenario.isPending ? "Running..." : "Run Scenario"}
            </Button>

            {scenario.data ? (
              <div className="rounded-xl border border-border-subtle bg-bg-elevated p-3 text-sm">
                <p>
                  Base: <strong>{formatPercent(scenario.data.base_risk, 2)}</strong>
                </p>
                <p>
                  Modified: <strong>{formatPercent(scenario.data.modified_risk, 2)}</strong>
                </p>
                <p>
                  Delta: <strong>{scenario.data.risk_delta_pct.toFixed(2)}%</strong>
                </p>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Sensitivity</CardTitle>
            <CardDescription>Scan feature range and find optimal zone.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-2">
              <Label>Feature</Label>
              <Select value={sensitivityFeature} onValueChange={setSensitivityFeature}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {availableFeatures.map((feature) => (
                    <SelectItem key={feature} value={feature}>
                      {feature}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button className="w-full" onClick={runSensitivity} disabled={sensitivity.isPending || !profile.data}>
              {sensitivity.isPending ? "Analyzing..." : "Run Sensitivity"}
            </Button>
            {sensitivity.data ? (
              <div className="text-xs text-text-muted">
                Optimal value: <span className="font-semibold text-text-primary">{sensitivity.data.optimal_value.toFixed(2)}</span>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Time Horizon</CardTitle>
            <CardDescription>Forecast risk evolution through your digital twin.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-2">
              <Label>Horizon (years)</Label>
              <Input type="number" min={1} max={10} value={horizon} onChange={(event) => setHorizon(Number(event.target.value))} />
            </div>
            <Button className="w-full" onClick={runTimeForecast} disabled={timeSimulation.isPending || !profile.data}>
              {timeSimulation.isPending ? "Forecasting..." : "Run Time Simulation"}
            </Button>
            {timeSimulation.data ? <p className="text-xs text-text-muted capitalize">Trend: {timeSimulation.data.trend}</p> : null}
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Sensitivity Curve</CardTitle>
            <CardDescription>Feature value vs. predicted risk</CardDescription>
          </CardHeader>
          <CardContent>
            <SensitivityLineChart data={sensitivityChartData} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Predicted Trajectory</CardTitle>
            <CardDescription>Future risk score over selected horizon</CardDescription>
          </CardHeader>
          <CardContent>
            <TwinTrajectoryChart data={trajectoryData} />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
