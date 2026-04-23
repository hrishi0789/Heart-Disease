import type { TopFeature } from "@/types/prediction";
import { cn } from "@/lib/utils";

interface ShapBarProps {
  features: TopFeature[];
  className?: string;
}

export function ShapBar({ features, className }: ShapBarProps) {
  const sorted = [...features].sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value)).slice(0, 6);
  const max = Math.max(0.0001, ...sorted.map((item) => Math.abs(item.shap_value)));

  return (
    <div className={cn("space-y-3", className)}>
      {sorted.map((item) => {
        const width = (Math.abs(item.shap_value) / max) * 100;
        const positive = item.shap_value >= 0;
        return (
          <div key={item.feature} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-text-secondary">{item.feature}</span>
              <span className={positive ? "text-accent-danger" : "text-accent-success"}>{item.shap_value.toFixed(3)}</span>
            </div>
            <div className="h-2 rounded-full bg-bg-secondary">
              <div
                className={cn(
                  "h-full rounded-full transition-all",
                  positive ? "bg-gradient-to-r from-accent-warning to-accent-danger" : "bg-gradient-to-r from-accent-teal to-accent-success"
                )}
                style={{ width: `${width}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
