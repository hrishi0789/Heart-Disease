import { AlertTriangle, ShieldCheck, Siren } from "lucide-react";

import { cn, clamp, formatPercent } from "@/lib/utils";

interface RiskGaugeProps {
  value: number;
  label?: string;
  className?: string;
}

function polarToCartesian(centerX: number, centerY: number, radius: number, angleInDegrees: number) {
  const angleInRadians = ((angleInDegrees - 90) * Math.PI) / 180;
  return {
    x: centerX + radius * Math.cos(angleInRadians),
    y: centerY + radius * Math.sin(angleInRadians),
  };
}

function describeArc(x: number, y: number, radius: number, startAngle: number, endAngle: number) {
  const start = polarToCartesian(x, y, radius, endAngle);
  const end = polarToCartesian(x, y, radius, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? "0" : "1";
  return ["M", start.x, start.y, "A", radius, radius, 0, largeArcFlag, 0, end.x, end.y].join(" ");
}

export function RiskGauge({ value, label, className }: RiskGaugeProps) {
  const score = clamp(value, 0, 1);
  const angle = score * 180;
  const arc = describeArc(100, 100, 72, 0, angle);

  const status =
    score < 0.35
      ? { text: "Low", icon: ShieldCheck, color: "text-accent-success" }
      : score < 0.7
        ? { text: "Moderate", icon: AlertTriangle, color: "text-accent-warning" }
        : { text: "High", icon: Siren, color: "text-accent-danger" };

  const Icon = status.icon;

  return (
    <div className={cn("flex flex-col items-center justify-center gap-2", className)}>
      <div className="relative h-56 w-56">
        <svg className="h-full w-full" viewBox="0 0 200 120" fill="none">
          <path d={describeArc(100, 100, 72, 0, 180)} stroke="var(--border)" strokeWidth="14" strokeLinecap="round" />
          <path d={arc} stroke="url(#riskGradient)" strokeWidth="14" strokeLinecap="round" />
          <defs>
            <linearGradient id="riskGradient" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="var(--accent-success)" />
              <stop offset="55%" stopColor="var(--accent-warning)" />
              <stop offset="100%" stopColor="var(--accent-danger)" />
            </linearGradient>
          </defs>
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center pt-6">
          <div className="text-4xl font-bold text-text-primary">{formatPercent(score, 1)}</div>
          <div className={cn("mt-1 flex items-center gap-1 text-sm font-semibold", status.color)}>
            <Icon className="h-4 w-4" />
            {status.text} Risk
          </div>
        </div>
      </div>
      {label ? <p className="text-sm text-text-muted">{label}</p> : null}
    </div>
  );
}
