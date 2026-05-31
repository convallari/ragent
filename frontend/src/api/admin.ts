import { apiFetch } from "./base";
import type { PromptTemplate } from "../types";

export async function listPrompts(): Promise<PromptTemplate[]> {
  const response = await apiFetch("/api/v1/admin/prompts");
  if (!response.ok) throw new Error(`Failed to load prompts: ${response.status}`);
  const payload = await response.json();
  return payload.items || [];
}

export async function savePrompt(template: PromptTemplate): Promise<void> {
  const response = await apiFetch("/api/v1/admin/prompts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(template)
  });
  if (!response.ok) throw new Error(`Failed to save prompt: ${response.status}`);
}

export async function reindexReports(): Promise<{ task_id: string }> {
  const response = await apiFetch("/api/v1/admin/reindex", { method: "POST" });
  if (!response.ok) throw new Error(`Failed to queue reindex: ${response.status}`);
  return response.json();
}

export async function getTaskStatus(taskId: string): Promise<any> {
  const response = await apiFetch(`/api/v1/admin/tasks/${taskId}`);
  if (!response.ok) throw new Error(`Failed to fetch task: ${response.status}`);
  return response.json();
}
