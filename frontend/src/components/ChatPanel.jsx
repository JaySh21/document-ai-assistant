import { Download, Send, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { streamChat } from "../api/client";
import ChatMessage from "./ChatMessage";

function timestamp() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

/**
 * Right-hand panel: the full conversation, the input box, and chat-level
 * actions (clear, download transcript). Owns all message/streaming state.
 */
export default function ChatPanel({ documentReady }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);
  const scrollRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const sendQuestion = async (question) => {
    if (!question.trim() || isStreaming) return;
    if (!documentReady) {
      setError("Please upload a document before asking questions.");
      return;
    }
    setError(null);

    const userMessage = { role: "user", content: question, timestamp: timestamp() };
    const assistantMessage = {
      role: "assistant",
      content: "",
      sources: [],
      isStreaming: true,
      timestamp: timestamp(),
    };
    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setInput("");
    setIsStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    const updateLastAssistant = (patch) => {
      setMessages((prev) => {
        const next = [...prev];
        const lastIdx = next.length - 1;
        next[lastIdx] = { ...next[lastIdx], ...patch };
        return next;
      });
    };

    await streamChat(
      question,
      {
        onSources: (sources) => updateLastAssistant({ sources }),
        onToken: (token) => {
          setMessages((prev) => {
            const next = [...prev];
            const lastIdx = next.length - 1;
            next[lastIdx] = {
              ...next[lastIdx],
              content: next[lastIdx].content + token,
            };
            return next;
          });
        },
        onDone: () => {
          updateLastAssistant({ isStreaming: false });
          setIsStreaming(false);
        },
        onError: (message) => {
          updateLastAssistant({ isStreaming: false, content: "", error: message });
          setError(message);
          setIsStreaming(false);
        },
      },
      controller.signal
    );
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendQuestion(input);
  };

  const handleRegenerate = () => {
    const lastUserMessage = [...messages].reverse().find((m) => m.role === "user");
    if (!lastUserMessage) return;
    // Drop the last assistant message before regenerating a fresh one.
    setMessages((prev) => prev.slice(0, -1));
    sendQuestion(lastUserMessage.content);
  };

  const handleClear = () => {
    abortRef.current?.abort();
    setMessages([]);
    setError(null);
    setIsStreaming(false);
  };

  const handleDownload = () => {
    const transcript = messages
      .map((m) => `[${m.timestamp}] ${m.role === "user" ? "You" : "Assistant"}: ${m.content}`)
      .join("\n\n");
    const blob = new Blob([transcript], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "chat-transcript.txt";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 sm:px-6 py-3 border-b border-gray-100 dark:border-gray-800">
        <h2 className="font-semibold text-gray-900 dark:text-white">Chat</h2>
        <div className="flex items-center gap-1">
          <button
            onClick={handleDownload}
            disabled={messages.length === 0}
            className="p-2 text-gray-400 hover:text-brand-600 disabled:opacity-30 disabled:hover:text-gray-400 transition-colors rounded-lg"
            aria-label="Download chat"
            title="Download chat"
          >
            <Download size={16} />
          </button>
          <button
            onClick={handleClear}
            disabled={messages.length === 0}
            className="p-2 text-gray-400 hover:text-red-500 disabled:opacity-30 disabled:hover:text-gray-400 transition-colors rounded-lg"
            aria-label="Clear chat"
            title="Clear chat"
          >
            <Trash2 size={16} />
          </button>
        </div>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto custom-scrollbar px-4 sm:px-6 py-4 flex flex-col gap-5">
        {messages.length === 0 && (
          <EmptyState documentReady={documentReady} />
        )}
        {messages.map((msg, idx) => (
          <ChatMessage
            key={idx}
            message={msg}
            isLatest={idx === messages.length - 1}
            onRegenerate={handleRegenerate}
          />
        ))}
      </div>

      {error && (
        <div className="px-4 sm:px-6 py-2 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20 border-t border-red-100 dark:border-red-900/30">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="p-4 sm:p-6 border-t border-gray-100 dark:border-gray-800 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={documentReady ? "Ask a question about your document..." : "Upload a document to get started"}
          disabled={!documentReady || isStreaming}
          className="flex-1 rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 px-4 py-2.5 text-sm text-gray-800 dark:text-gray-100 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-brand-500 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={!documentReady || isStreaming || !input.trim()}
          className="bg-brand-600 hover:bg-brand-700 disabled:bg-gray-300 dark:disabled:bg-gray-800 text-white rounded-xl px-4 py-2.5 flex items-center justify-center transition-colors"
          aria-label="Send question"
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}

function EmptyState({ documentReady }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center py-16 text-gray-400 dark:text-gray-600">
      <p className="text-sm">
        {documentReady
          ? "Your document is ready. Ask your first question below!"
          : "Upload a document on the left to start chatting."}
      </p>
    </div>
  );
}
