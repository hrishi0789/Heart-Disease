import { MonitorCog, MoonStar, Sun } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useTheme } from "@/hooks/useTheme";

const modes = [
  { value: "light", icon: Sun, label: "Light" },
  { value: "dark", icon: MoonStar, label: "Dark" },
  { value: "system", icon: MonitorCog, label: "System" },
] as const;

export function ThemeToggle() {
  const { mode, setMode } = useTheme();

  return (
    <div className="inline-flex rounded-xl border border-border-subtle bg-bg-card p-1">
      {modes.map(({ value, icon: Icon, label }) => (
        <Button
          key={value}
          size="sm"
          variant={mode === value ? "default" : "ghost"}
          className="h-8 px-2"
          onClick={() => setMode(value)}
          aria-label={`Set ${label} mode`}
        >
          <Icon className="h-4 w-4" />
        </Button>
      ))}
    </div>
  );
}
