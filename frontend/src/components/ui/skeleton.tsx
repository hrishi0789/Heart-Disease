import { cn } from "@/lib/utils";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "rounded-xl bg-[linear-gradient(110deg,var(--bg-secondary)_8%,var(--bg-elevated)_18%,var(--bg-secondary)_33%)] bg-[length:200%_100%] animate-shimmer",
        className
      )}
    />
  );
}
