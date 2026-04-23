import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface CounterfactualPoint {
  name: string;
  value: number;
}

export function CounterfactualBarChart({ data }: { data: CounterfactualPoint[] }) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="name" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <YAxis tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <Tooltip
            formatter={(value: number) => value.toFixed(4)}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
          <Bar dataKey="value" fill="var(--accent-rose)" radius={[8, 8, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
