import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ThemeMode = "light" | "dark" | "system";

interface ThemeState {
  mode: ThemeMode;
  resolvedMode: "light" | "dark";
  setMode: (mode: ThemeMode) => void;
  syncThemeWithSystem: () => void;
}

const mediaQuery = typeof window !== "undefined"
  ? window.matchMedia("(prefers-color-scheme: dark)")
  : null;

function getResolved(mode: ThemeMode): "light" | "dark" {
  if (mode === "system") {
    return mediaQuery?.matches ? "dark" : "light";
  }
  return mode;
}

function applyTheme(mode: "light" | "dark") {
  const root = document.documentElement;
  root.setAttribute("data-theme", mode);
}

export const useThemeStore = create<ThemeState>()(
  persist(
    (set, get) => ({
      mode: "system",
      resolvedMode: "light",
      setMode: (mode) => {
        const resolved = getResolved(mode);
        applyTheme(resolved);
        set({ mode, resolvedMode: resolved });
      },
      syncThemeWithSystem: () => {
        const mode = get().mode;
        const resolved = getResolved(mode);
        applyTheme(resolved);
        set({ resolvedMode: resolved });
      },
    }),
    {
      name: "cardiosense-theme",
      onRehydrateStorage: () => (state) => {
        if (!state) return;
        const resolved = getResolved(state.mode);
        applyTheme(resolved);
        state.resolvedMode = resolved;
      },
    }
  )
);

if (mediaQuery) {
  mediaQuery.addEventListener("change", () => {
    const state = useThemeStore.getState();
    if (state.mode === "system") {
      state.syncThemeWithSystem();
    }
  });
}
