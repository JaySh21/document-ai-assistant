import { Check, Copy, RotateCcw, User } from "lucide-react";
import { useState } from "react";
import ReactMarkdown from "react-markdown";

import SourceCitations from "./SourceCitations";

/**
 * Renders one message in the conversation — either the user's question or
 * the assistant's (possibly still-streaming) answer, with citations,
 * a timestamp, and copy/regenerate actions on assistant messages.
 */
export default function ChatMessage({ message, onRegenerate, isLatest }) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard API unavailable — silently ignore */
    }
  };

  return (
    <div className={`flex gap-3 animate-slide-up ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold
          ${isUser
            ? "bg-brand-600 text-white"
            : "bg-gray-200 dark:bg-gray-800 text-gray-600 dark:text-gray-300"
          }`}
      >
        {isUser ? <User size={15} /> : "AI"}
      </div>

      <div className={`flex flex-col max-w-[80%] ${isUser ? "items-end" : "items-start"}`}>
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm leading-relaxed
            ${isUser
              ? "bg-brand-600 text-white rounded-tr-sm"
              : "bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-gray-100 rounded-tl-sm"
            }`}
        >
          {isUser ? (
            <p>{message.content}</p>
          ) : message.content ? (
            <div className="markdown-content">
              <ReactMarkdown>{message.content}</ReactMarkdown>
              {message.isStreaming && (
                <span className="inline-block w-1.5 h-4 bg-brand-500 ml-0.5 animate-blink align-middle" />
              )}
            </div>
          ) : message.isStreaming ? (
            <TypingIndicator />
          ) : null}

          {!isUser && !message.isStreaming && (
            <SourceCitations sources={message.sources} />
          )}
        </div>

        <div className="flex items-center gap-2 mt-1 px-1">
          <span className="text-[11px] text-gray-400">{message.timestamp}</span>
          {!isUser && !message.isStreaming && message.content && (
            <>
              <button
                onClick={handleCopy}
                className="text-gray-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                aria-label="Copy answer"
              >
                {copied ? <Check size={12} /> : <Copy size={12} />}
              </button>
              {isLatest && (
                <button
                  onClick={onRegenerate}
                  className="text-gray-400 hover:text-brand-600 dark:hover:text-brand-400 transition-colors"
                  aria-label="Regenerate response"
                >
                  <RotateCcw size={12} />
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1 py-1">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="w-1.5 h-1.5 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce"
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </div>
  );
}
