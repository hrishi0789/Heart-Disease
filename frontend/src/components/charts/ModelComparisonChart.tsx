import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface ModelScore {
  model: string;
  score: number;
}

export function ModelComparisonChart({ data }: { data: ModelScore[] }) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="4 4" stroke="var(--border)" />
          <XAxis dataKey="model" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <YAxis domain={[0, 1]} tick={{ fill: "var(--text-muted)", fontSize: 12 }} tickFormatter={(value) => `${Math.round(value * 100)}%`} />
          <Tooltip
            formatter={(value: number) => `${(value * 100).toFixed(2)}%`}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
          <Bar dataKey="score" fill="var(--accent-primary)" radius={[8, 8, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
