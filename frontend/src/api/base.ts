import { useAuthStore } from "../stores/authStore";
import { refreshAccessToken } from "./auth";

export async function apiFetch(input: RequestInfo, init: RequestInit = {}, retry = true): Promise<Response> {
  const token = useAuthStore.getState().accessToken;
  const headers = new Headers(init.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!headers.has("Content-Type") && init.body) headers.set("Content-Type", "application/json");

  const response = await fetch(input, { ...init, headers });
  if (response.status !== 401 || !retry) return response;

  const refreshed = await refreshAccessToken();
  if (!refreshed) return response;

  const newToken = useAuthStore.getState().accessToken;
  const retryHeaders = new Headers(init.headers || {});
  if (newToken) retryHeaders.set("Authorization", `Bearer ${newToken}`);
  if (!retryHeaders.has("Content-Type") && init.body) retryHeaders.set("Content-Type", "application/json");
  return fetch(input, { ...init, headers: retryHeaders });
}
