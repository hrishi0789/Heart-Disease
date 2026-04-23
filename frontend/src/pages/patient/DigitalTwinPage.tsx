import { useState } from "react";
import { toast } from "sonner";

import { RiskTrendChart } from "@/components/charts/RiskTrendChart";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useClearTwinHistory, useMyTwin, useMyTwinHistory, useMyTwinTrend, useUpdateTwin } from "@/hooks/useDigitalTwin";

export default function DigitalTwinPage() {
  const twin = useMyTwin();
  const history = useMyTwinHistory();
  const trend = useMyTwinTrend();
  const updateTwin = useUpdateTwin();
  const clearHistory = useClearTwinHistory();

  const [key, setKey] = useState("chol");
  const [value, setValue] = useState<string>("210");

  const trendChartData = (history.data ?? []).map((point) => ({
    time: new Date(point.timestamp).toLocaleDateString(),
    risk: point.risk_score,
  }));

  const onUpdateTwin = async () => {
    const numeric = Number(value);
    const parsedValue = Number.isFinite(numeric) ? numeric : value;
    try {
      await updateTwin.mutateAsync({ [key]: parsedValue });
      toast.success("Twin state updated");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not update twin");
    }
  };

  const onClearHistory = async () => {
    try {
      await clearHistory.mutateAsync();
      toast.success("Twin history cleared");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not clear history");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">Digital Twin</h1>
        <p className="mt-1 text-sm text-text-muted">Inspect and tune your virtual cardiovascular profile.</p>
      </div>

      <section className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Trend</CardTitle>
            <CardDescription>Current twin risk trajectory</CardDescription>
          </CardHeader>
          <CardContent className="space-y-1 text-sm">
            <p>
              Direction: <span className="font-semibold capitalize">{trend.data?.trend_direction ?? "stable"}</span>
            </p>
            <p>
              Slope: <span className="font-semibold">{(trend.data?.slope ?? 0).toFixed(4)}</span>
            </p>
            <p>
              Open alerts: <span className="font-semibold">{trend.data?.alert_count ?? 0}</span>
            </p>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Twin State Update</CardTitle>
            <CardDescription>Push manual updates into your twin state</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-[1fr,1fr,auto,auto] sm:items-end">
            <div className="space-y-1.5">
              <Label>Field</Label>
              <Input value={key} onChange={(event) => setKey(event.target.value)} placeholder="chol" />
            </div>
            <div className="space-y-1.5">
              <Label>Value</Label>
              <Input value={value} onChange={(event) => setValue(event.target.value)} placeholder="210" />
            </div>
            <Button onClick={onUpdateTwin} disabled={updateTwin.isPending}>
              Update
            </Button>
            <Button variant="danger" onClick={onClearHistory} disabled={clearHistory.isPending}>
              Clear History
            </Button>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Twin Risk History</CardTitle>
          <CardDescription>Historical risk snapshots recorded by the twin engine.</CardDescription>
        </CardHeader>
        <CardContent>
          <RiskTrendChart data={trendChartData} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Raw Twin State</CardTitle>
          <CardDescription>Current internal state used for simulation</CardDescription>
        </CardHeader>
        <CardContent>
          <pre className="fancy-scrollbar max-h-80 overflow-auto rounded-xl border border-border-subtle bg-bg-elevated p-3 text-xs">
            {JSON.stringify(twin.data?.twin_state ?? {}, null, 2)}
          </pre>
        </CardContent>
      </Card>
    </div>
  );
}
