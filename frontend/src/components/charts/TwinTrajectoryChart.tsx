import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from "recharts";

interface TwinTrajectoryPoint {
  step: number;
  risk: number;
}

export function TwinTrajectoryChart({ data }: { data: TwinTrajectoryPoint[] }) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="step" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <YAxis domain={[0, 1]} tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <Tooltip
            formatter={(value: number) => `${(value * 100).toFixed(2)}%`}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
          <Line type="monotone" dataKey="risk" stroke="var(--accent-teal)" strokeWidth={3} dot={{ r: 3 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
