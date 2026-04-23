import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

interface SeverityPoint {
  name: string;
  value: number;
}

const COLORS = ["var(--accent-success)", "var(--accent-warning)", "var(--accent-danger)"];

export function AlertSeverityPieChart({ data }: { data: SeverityPoint[] }) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={95} innerRadius={55} paddingAngle={3}>
            {data.map((entry, index) => (
              <Cell key={entry.name} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "var(--bg-elevated)",
            }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
