import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { TokenBundle, User } from "@/types/auth";

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  setAuth: (tokens: TokenBundle, user?: User | null) => void;
  setUser: (user: User | null) => void;
  setAccessToken: (token: string | null) => void;
  clearAuth: () => void;
}

const initialState = {
  user: null,
  accessToken: null,
  refreshToken: null,
  isAuthenticated: false,
};

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      ...initialState,
      setAuth: (tokens, user = null) =>
        set(() => ({
          accessToken: tokens.access_token,
          refreshToken: tokens.refresh_token,
          user,
          isAuthenticated: true,
        })),
      setUser: (user) => set(() => ({ user, isAuthenticated: !!user })),
      setAccessToken: (token) => set((state) => ({ accessToken: token, isAuthenticated: !!token || state.isAuthenticated })),
      clearAuth: () => set(() => ({ ...initialState })),
    }),
    {
      name: "cardiosense-auth",
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
