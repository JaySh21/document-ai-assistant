import { ChevronDown, FileText } from "lucide-react";
import { useState } from "react";

/**
 * Renders the list of retrieved chunks under an assistant message as
 * expandable citation pills. Clicking a citation reveals the exact chunk
 * text that was used to generate the answer, with the matching page
 * number highlighted.
 */
export default function SourceCitations({ sources }) {
  const [openId, setOpenId] = useState(null);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3 border-t border-gray-100 dark:border-gray-800 pt-2">
      <p className="text-xs font-medium text-gray-400 dark:text-gray-500 mb-1.5 uppercase tracking-wide">
        Sources ({sources.length})
      </p>
      <div className="flex flex-col gap-1.5">
        {sources.map((source, idx) => {
          const isOpen = openId === idx;
          return (
            <div key={idx} className="rounded-lg overflow-hidden border border-gray-200 dark:border-gray-800">
              <button
                onClick={() => setOpenId(isOpen ? null : idx)}
                className="w-full flex items-center justify-between gap-2 px-3 py-2 text-xs bg-gray-50 dark:bg-gray-900 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors text-left"
              >
                <span className="flex items-center gap-1.5 text-gray-600 dark:text-gray-300 font-medium">
                  <FileText size={12} />
                  Page {source.page ?? "?"} · chunk {source.chunk_id}
                  {typeof source.score === "number" && (
                    <span className="text-gray-400 font-normal">
                      · {(source.score * 100).toFixed(0)}% match
                    </span>
                  )}
                </span>
                <ChevronDown
                  size={14}
                  className={`text-gray-400 transition-transform ${isOpen ? "rotate-180" : ""}`}
                />
              </button>
              {isOpen && (
                <div className="px-3 py-2.5 text-xs leading-relaxed bg-brand-50/50 dark:bg-brand-900/10 text-gray-700 dark:text-gray-300 animate-fade-in">
                  <mark className="bg-brand-200/60 dark:bg-brand-700/40 rounded px-0.5">
                    {source.text}
                  </mark>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
