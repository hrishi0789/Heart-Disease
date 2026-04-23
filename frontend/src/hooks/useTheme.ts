import { useThemeStore } from "@/store/themeStore";

export function useTheme() {
  const mode = useThemeStore((s) => s.mode);
  const resolvedMode = useThemeStore((s) => s.resolvedMode);
  const setMode = useThemeStore((s) => s.setMode);

  return {
    mode,
    resolvedMode,
    setMode,
  };
}
