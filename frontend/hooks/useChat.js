"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { chatService } from "@/services/chatService";

export function useChat() {
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [error, setError] = useState(null);

  const abortControllerRef = useRef(null);

  // Load conversations list
  const loadConversations = useCallback(async (search = "") => {
    try {
      const data = await chatService.getConversations(search);
      setConversations(data);
    } catch (err) {
      console.warn("Could not load conversations:", err);
    }
  }, []);

  useEffect(() => {
    loadConversations(searchQuery);
  }, [loadConversations, searchQuery]);

  // Load messages for selected conversation
  const selectConversation = useCallback(async (id) => {
    if (!id) {
      setCurrentConversationId(null);
      setMessages([]);
      return;
    }

    setIsLoadingHistory(true);
    setCurrentConversationId(id);
    setError(null);
    try {
      const details = await chatService.getConversation(id);
      setMessages(details.messages || []);
    } catch (err) {
      console.error("Failed to load conversation details:", err);
      setError("Failed to load messages");
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  // Start a new chat
  const createNewChat = useCallback(() => {
    setCurrentConversationId(null);
    setMessages([]);
    setStreamingContent("");
    setIsStreaming(false);
    setError(null);
  }, []);

  // Send message with SSE streaming
  const sendMessage = useCallback(
    async (text, quickIntent = null) => {
      if ((!text || !text.trim()) && !quickIntent) return;

      const userText = text ? text.trim() : `Intent: ${quickIntent}`;
      const tempUserMsgId = `temp-user-${Date.now()}`;
      const optimisticUserMsg = {
        id: tempUserMsgId,
        role: "user",
        content: userText,
        created_at: new Date().toISOString()
      };

      setMessages((prev) => [...prev, optimisticUserMsg]);
      setIsStreaming(true);
      setStreamingContent("");
      setError(null);

      try {
        let activeConvId = currentConversationId;

        await chatService.streamChatMessage({
          message: userText,
          conversationId: activeConvId,
          quickIntent: quickIntent,
          onMeta: (meta) => {
            if (meta.conversation_id && !activeConvId) {
              activeConvId = meta.conversation_id;
              setCurrentConversationId(meta.conversation_id);
              loadConversations();
            }
          },
          onToken: (token, fullText) => {
            setStreamingContent(fullText);
          },
          onDone: (fullText) => {
            setIsStreaming(false);
            setStreamingContent("");
            const assistantMsg = {
              id: `msg-asst-${Date.now()}`,
              role: "assistant",
              content: fullText,
              created_at: new Date().toISOString(),
              feedback: null
            };
            setMessages((prev) => [...prev, assistantMsg]);
            loadConversations();
          },
          onError: (err) => {
            setIsStreaming(false);
            setStreamingContent("");
            setError(err.message || "Failed to generate response");
          }
        });
      } catch (err) {
        setIsStreaming(false);
        setStreamingContent("");
        setError(err.message || "Something went wrong. Please try again.");
      }
    },
    [currentConversationId, loadConversations]
  );

  // Regenerate last response
  const regenerateLastResponse = useCallback(() => {
    if (messages.length === 0 || isStreaming) return;
    // Find last user message
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === "user") {
        const lastUserText = messages[i].content;
        // Remove trailing assistant message if present
        setMessages((prev) => prev.slice(0, i + 1));
        sendMessage(lastUserText);
        break;
      }
    }
  }, [messages, isStreaming, sendMessage]);

  // Rename conversation
  const renameConv = async (id, newTitle) => {
    try {
      await chatService.updateConversation(id, { title: newTitle });
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title: newTitle } : c))
      );
    } catch (err) {
      console.error("Failed to rename conversation:", err);
    }
  };

  // Toggle pin
  const togglePinConv = async (id, currentPinned) => {
    try {
      await chatService.updateConversation(id, { is_pinned: !currentPinned });
      loadConversations();
    } catch (err) {
      console.error("Failed to pin conversation:", err);
    }
  };

  // Delete conversation
  const deleteConv = async (id) => {
    try {
      await chatService.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (currentConversationId === id) {
        createNewChat();
      }
    } catch (err) {
      console.error("Failed to delete conversation:", err);
    }
  };

  // Submit feedback (like/dislike)
  const submitFeedback = async (messageId, rating) => {
    try {
      await chatService.submitFeedback(messageId, rating);
      setMessages((prev) =>
        prev.map((m) => (m.id === messageId ? { ...m, feedback: rating } : m))
      );
    } catch (err) {
      console.error("Failed to submit feedback:", err);
    }
  };

  return {
    conversations,
    currentConversationId,
    messages,
    isStreaming,
    streamingContent,
    isLoadingHistory,
    searchQuery,
    error,
    setSearchQuery,
    selectConversation,
    createNewChat,
    sendMessage,
    regenerateLastResponse,
    renameConv,
    togglePinConv,
    deleteConv,
    submitFeedback,
    loadConversations
  };
}
