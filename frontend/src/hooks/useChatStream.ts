import { message } from "antd";

import { streamChat } from "../api/chat";
import { useChatStore } from "../stores/chatStore";
import type { Citation } from "../types";

export function useChatStream() {
  const { sessionId, addMessage, setLastCitations, setSessionId, setStreaming, updateLastAssistant } = useChatStore();

  async function ask(question: string, preferences: Record<string, unknown>) {
    const userMessage = { id: crypto.randomUUID(), role: "user" as const, content: question, citations: [] };
    const assistantMessage = { id: crypto.randomUUID(), role: "assistant" as const, content: "", citations: [] };
    addMessage(userMessage);
    addMessage(assistantMessage);
    setStreaming(true);
    let answer = "";
    const citations: Citation[] = [];

    try {
      await streamChat(
        { session_id: sessionId, question, preferences },
        {
          onToken: (content) => {
            answer += content;
            updateLastAssistant(answer);
          },
          onCitation: (citation) => {
            citations.push(citation);
            setLastCitations([...citations]);
          },
          onDone: (payload) => setSessionId(payload.session_id)
        }
      );
    } catch (error) {
      message.error(error instanceof Error ? error.message : "请求失败");
      updateLastAssistant("服务暂时不可用，请稍后重试。");
    } finally {
      setStreaming(false);
    }
  }

  return { ask };
}
