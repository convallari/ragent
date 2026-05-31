import { apiFetch } from "./base";
import type { ReportItem } from "../types";

export async function searchReports(params: { query?: string; industry?: string; company?: string }): Promise<ReportItem[]> {
  const query = new URLSearchParams();
  if (params.query) query.set("query", params.query);
  if (params.industry) query.set("industry", params.industry);
  if (params.company) query.set("company", params.company);
  const response = await apiFetch(`/api/v1/reports?${query.toString()}`);
  if (!response.ok) throw new Error(`Failed to load reports: ${response.status}`);
  const payload = await response.json();
  return payload.items || [];
}
