import type { ChatRequest, Citation } from "../types";
import { apiFetch } from "./base";

type Handlers = {
  onToken: (content: string) => void;
  onCitation: (citation: Citation) => void;
  onDone: (payload: { session_id: string; trace_id: string }) => void;
};

export async function streamChat(request: ChatRequest, handlers: Handlers): Promise<void> {
  const response = await apiFetch("/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request)
  });

  if (!response.ok || !response.body) {
    throw new Error(`Chat request failed: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const rawEvent of events) {
      dispatchEvent(rawEvent, handlers);
    }
  }
}

function dispatchEvent(rawEvent: string, handlers: Handlers): void {
  const eventLine = rawEvent.split("\n").find((line) => line.startsWith("event:"));
  const dataLine = rawEvent.split("\n").find((line) => line.startsWith("data:"));
  if (!eventLine || !dataLine) return;
  const event = eventLine.replace("event:", "").trim();
  const payload = JSON.parse(dataLine.replace("data:", "").trim());
  if (event === "token") handlers.onToken(payload.content);
  if (event === "citation") handlers.onCitation(payload);
  if (event === "done") handlers.onDone(payload);
}

export async function sendFeedback(sessionId: string, rating: "useful" | "not_useful"): Promise<void> {
  await apiFetch("/api/v1/evaluation/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, rating })
  });
}
