import { create } from "zustand";

import type { ChatMessage, Citation } from "../types";

interface ChatState {
  sessionId?: string;
  messages: ChatMessage[];
  streaming: boolean;
  setSessionId: (sessionId: string) => void;
  addMessage: (message: ChatMessage) => void;
  updateLastAssistant: (content: string) => void;
  setLastCitations: (citations: Citation[]) => void;
  setStreaming: (streaming: boolean) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  streaming: false,
  setSessionId: (sessionId) => set({ sessionId }),
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  updateLastAssistant: (content) =>
    set((state) => {
      const messages = [...state.messages];
      const index = messages.map((item) => item.role).lastIndexOf("assistant");
      if (index >= 0) {
        messages[index] = { ...messages[index], content };
      }
      return { messages };
    }),
  setLastCitations: (citations) =>
    set((state) => {
      const messages = [...state.messages];
      const index = messages.map((item) => item.role).lastIndexOf("assistant");
      if (index >= 0) {
        messages[index] = { ...messages[index], citations };
      }
      return { messages };
    }),
  setStreaming: (streaming) => set({ streaming })
}));
