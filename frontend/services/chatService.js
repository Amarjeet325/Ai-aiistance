import api from "@/services/api";
import { API_BASE_URL } from "@/utils/constants";

export const chatService = {
  async getConversations(search = "") {
    const params = search ? { search } : {};
    const res = await api.get("/chat/history", { params });
    return res.data;
  },

  async getConversation(id) {
    const res = await api.get(`/chat/${id}`);
    return res.data;
  },

  async updateConversation(id, updateData) {
    const res = await api.patch(`/chat/${id}`, updateData);
    return res.data;
  },

  async deleteConversation(id) {
    const res = await api.delete(`/chat/${id}`);
    return res.data;
  },

  async submitFeedback(messageId, feedback) {
    const res = await api.post(`/chat/messages/${messageId}/feedback`, { feedback });
    return res.data;
  },

  async exportConversation(id, format = "markdown") {
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
    const response = await fetch(`${API_BASE_URL}/chat/${id}/export?export_format=${format}`, {
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {})
      }
    });
    if (format === "json") {
      return await response.json();
    }
    return await response.text();
  },

  /**
   * Real-time Token-by-Token SSE Stream
   * Calls onToken(token), onMeta(data), onDone(fullText), onError(err)
   */
  async streamChatMessage({ message, conversationId, quickIntent, onToken, onMeta, onDone, onError }) {
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {})
        },
        body: JSON.stringify({
          message,
          conversation_id: conversationId || null,
          stream: true,
          quick_intent: quickIntent || null
        })
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || `Request failed with status ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      let fullText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;

            try {
              const data = JSON.parse(jsonStr);
              if (data.type === "meta" && onMeta) {
                onMeta(data);
              } else if (data.token !== undefined) {
                fullText += data.token;
                if (onToken) onToken(data.token, fullText);
              }
              if (data.done && onDone) {
                onDone(fullText);
              }
            } catch (err) {
              console.warn("Error parsing SSE data chunk:", err);
            }
          }
        }
      }

      if (onDone) onDone(fullText);
      return fullText;
    } catch (error) {
      console.error("SSE stream error:", error);
      if (onError) onError(error);
      throw error;
    }
  }
};
