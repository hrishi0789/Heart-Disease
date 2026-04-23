import { apiClient, fetchCurrentUser, unwrapResponse } from "@/config/api";
import type { LoginPayload, RefreshPayload, RegisterPayload, TokenBundle, User } from "@/types/auth";

export const authApi = {
  register: (payload: RegisterPayload) => unwrapResponse<User>(apiClient.post("/auth/register", payload)),
  login: (payload: LoginPayload) => unwrapResponse<TokenBundle>(apiClient.post("/auth/login", payload)),
  refresh: (payload: RefreshPayload) =>
    unwrapResponse<{ access_token: string; token_type: string }>(apiClient.post("/auth/refresh", payload)),
  logout: (payload: RefreshPayload) => unwrapResponse<void>(apiClient.post("/auth/logout", payload)),
  me: fetchCurrentUser,
};
