export type Role = "user" | "assistant";

export interface Citation {
  doc_id: string;
  report_id: string;
  title: string;
  company?: string;
  industry?: string;
  page?: number;
  snippet: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: Role;
  content: string;
  citations: Citation[];
}

export interface ChatRequest {
  session_id?: string;
  question: string;
  preferences: Record<string, unknown>;
}

export type ReportItem = Citation;

export interface FeedbackItem {
  session_id: string;
  rating: "useful" | "not_useful";
  message_id?: string;
  comment?: string;
}

export interface PromptTemplate {
  name: string;
  version: string;
  system: string;
  user: string;
  few_shot_examples: any[];
}
