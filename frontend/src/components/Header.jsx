import { FileText, Moon, Sun } from "lucide-react";

/**
 * Top navigation bar. Shows the app title/logo, a Gemini-not-configured
 * warning banner when relevant, and the dark mode toggle.
 */
export default function Header({ isDark, onToggleDark, geminiConfigured }) {
  return (
    <header className="sticky top-0 z-20 border-b border-gray-200 dark:border-gray-800 bg-white/80 dark:bg-gray-950/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="bg-brand-600 text-white p-2 rounded-xl">
            <FileText size={20} />
          </div>
          <div>
            <h1 className="font-semibold text-gray-900 dark:text-white text-lg leading-tight">
              Document AI Assistant
            </h1>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Ask questions grounded in your document
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {geminiConfigured === false && (
            <span className="hidden sm:inline-block text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 px-3 py-1.5 rounded-full">
              ⚠ Gemini API key not configured
            </span>
          )}
          <button
            onClick={() => onToggleDark(!isDark)}
            aria-label="Toggle dark mode"
            className="p-2 rounded-lg text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>
      </div>
    </header>
  );
}
