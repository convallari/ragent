import { apiFetch } from "./base";
import type { FeedbackItem } from "../types";

export async function runOfflineEvaluation(): Promise<{ task_id: string }> {
  const response = await apiFetch("/api/v1/evaluation/offline", { method: "POST" });
  if (!response.ok) throw new Error(`Failed to queue evaluation: ${response.status}`);
  return response.json();
}

export async function listFeedback(limit = 50): Promise<FeedbackItem[]> {
  const response = await apiFetch(`/api/v1/evaluation/feedback?limit=${limit}`);
  if (!response.ok) throw new Error(`Failed to load feedback: ${response.status}`);
  const payload = await response.json();
  return payload.items || [];
}
