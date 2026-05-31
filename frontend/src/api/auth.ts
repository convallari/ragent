import { useAuthStore } from "../stores/authStore";

export async function login(username: string, password: string): Promise<void> {
  const response = await fetch("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ username, password })
  });
  if (!response.ok) {
    throw new Error(`Login failed: ${response.status}`);
  }
  const payload = await response.json();
  useAuthStore.getState().setAccessToken(payload.access_token);
}

export async function refreshAccessToken(): Promise<boolean> {
  const response = await fetch("/api/v1/auth/refresh", {
    method: "POST",
    credentials: "include"
  });
  if (!response.ok) {
    useAuthStore.getState().clear();
    return false;
  }
  const payload = await response.json();
  useAuthStore.getState().setAccessToken(payload.access_token);
  return true;
}

export async function logout(): Promise<void> {
  await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" });
  useAuthStore.getState().clear();
}
