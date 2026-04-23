import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface SensitivityPoint {
  value: number;
  risk: number;
}

export function SensitivityLineChart({ data }: { data: SensitivityPoint[] }) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}>
          <defs>
            <linearGradient id="sensitivityGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--accent-secondary)" stopOpacity={0.8} />
              <stop offset="95%" stopColor="var(--accent-secondary)" stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="value" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <YAxis domain={[0, 1]} tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
          <Tooltip
            formatter={(val: number) => `${(val * 100).toFixed(2)}%`}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
          <Area type="monotone" dataKey="risk" stroke="var(--accent-secondary)" fillOpacity={1} fill="url(#sensitivityGradient)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
