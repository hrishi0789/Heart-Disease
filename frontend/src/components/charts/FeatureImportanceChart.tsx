import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface FeaturePoint {
  feature: string;
  shap: number;
}

export function FeatureImportanceChart({ data }: { data: FeaturePoint[] }) {
  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 24, right: 16, top: 16, bottom: 8 }}>
          <CartesianGrid strokeDasharray="4 4" stroke="var(--border)" horizontal={false} />
          <XAxis type="number" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <YAxis dataKey="feature" type="category" tick={{ fill: "var(--text-secondary)", fontSize: 12 }} width={80} />
          <Tooltip
            formatter={(value: number) => value.toFixed(4)}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
          <Bar dataKey="shap" fill="var(--accent-secondary)" radius={[0, 8, 8, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
