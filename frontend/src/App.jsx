import { useEffect, useState } from "react";

import { fetchHealth } from "./api/client";
import ChatPanel from "./components/ChatPanel";
import Header from "./components/Header";
import UploadPanel from "./components/UploadPanel";
import { useDarkMode } from "./hooks/useDarkMode";

export default function App() {
  const [isDark, setIsDark] = useDarkMode();
  const [documentInfo, setDocumentInfo] = useState(null);
  const [geminiConfigured, setGeminiConfigured] = useState(null);
  const [backendUnreachable, setBackendUnreachable] = useState(false);

  useEffect(() => {
    fetchHealth()
      .then((data) => setGeminiConfigured(data.gemini_configured))
      .catch(() => setBackendUnreachable(true));
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <Header isDark={isDark} onToggleDark={setIsDark} geminiConfigured={geminiConfigured} />

      {backendUnreachable && (
        <div className="bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-400 text-sm text-center py-2 px-4">
          Could not connect to the backend API. Make sure the server is running and
          <code className="mx-1 px-1.5 py-0.5 rounded bg-red-100 dark:bg-red-900/40">VITE_API_URL</code>
          is set correctly.
        </div>
      )}

      <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 grid grid-cols-1 lg:grid-cols-[340px_1fr] gap-6">
        <aside className="bg-white dark:bg-gray-900 rounded-2xl border border-gray-100 dark:border-gray-800 p-5 h-fit lg:sticky lg:top-20">
          <UploadPanel onUploadSuccess={setDocumentInfo} documentInfo={documentInfo} />
        </aside>

        <section className="bg-white dark:bg-gray-900 rounded-2xl border border-gray-100 dark:border-gray-800 flex flex-col h-[75vh] lg:h-[calc(100vh-140px)]">
          <ChatPanel documentReady={!!documentInfo} />
        </section>
      </main>

      <footer className="text-center text-xs text-gray-400 dark:text-gray-600 py-4">
        Document AI Assistant — RAG powered by Gemini 2.5 Flash
      </footer>
    </div>
  );
}
