import axios, { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from "axios";

import type { ApiResponse } from "@/types/common";
import type { User } from "@/types/auth";
import { useAuthStore } from "@/store/authStore";

const rawApiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const API_BASE_URL = rawApiBaseUrl.endsWith("/api") ? rawApiBaseUrl : `${rawApiBaseUrl}/api`;

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15_000,
  headers: {
    "Content-Type": "application/json",
  },
});

interface RetriableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

let isRefreshing = false;
let refreshSubscribers: Array<(token: string) => void> = [];

function subscribeTokenRefresh(cb: (token: string) => void) {
  refreshSubscribers.push(cb);
}

function onRefreshed(token: string) {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

async function refreshAccessToken() {
  const { refreshToken, clearAuth, setAccessToken } = useAuthStore.getState();
  if (!refreshToken) {
    clearAuth();
    return null;
  }

  try {
    const response = await axios.post<ApiResponse<{ access_token: string; token_type: string }>>(
      `${API_BASE_URL}/auth/refresh`,
      { refresh_token: refreshToken }
    );

    const token = response.data.data.access_token;
    setAccessToken(token);
    return token;
  } catch {
    clearAuth();
    return null;
  }
}

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;
    if (!original || error.response?.status !== 401 || original._retry) {
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve) => {
        subscribeTokenRefresh((token: string) => {
          original.headers.Authorization = `Bearer ${token}`;
          resolve(apiClient(original));
        });
      });
    }

    original._retry = true;
    isRefreshing = true;

    const token = await refreshAccessToken();
    isRefreshing = false;

    if (!token) {
      return Promise.reject(error);
    }

    onRefreshed(token);
    original.headers.Authorization = `Bearer ${token}`;
    return apiClient(original);
  }
);

export async function unwrapResponse<T>(promise: Promise<AxiosResponse<ApiResponse<T>>>): Promise<T> {
  const response = await promise;
  const payload = response.data;
  if (!payload.success) {
    throw new Error(payload.error ?? payload.detail ?? "API request failed");
  }
  return payload.data;
}

export async function fetchCurrentUser() {
  return unwrapResponse<User>(apiClient.get("/auth/me"));
}
