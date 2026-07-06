/**
 * Centralized API client.
 *
 * Every network call the app makes goes through this file, so the base URL,
 * error handling, and streaming logic only need to be maintained in one
 * place. Components never call `fetch`/`axios` directly.
 */

import axios from "axios";

// In production, set VITE_API_URL (e.g. in Vercel env vars) to the Render
// backend URL. In dev, Vite's proxy forwards /api to localhost:8000.
const API_BASE_URL = import.meta.env.VITE_API_URL || "/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60_000,
});

/**
 * Extract a human-readable error message from any axios/network error.
 */
export function getErrorMessage(error) {
  if (error.response?.data?.error) return error.response.data.error;
  if (error.response?.data?.detail) return error.response.data.detail;
  if (error.code === "ECONNABORTED") return "The request timed out. Please try again.";
  if (error.message === "Network Error") {
    return "Could not reach the server. Check your connection or try again shortly.";
  }
  return error.message || "Something went wrong.";
}

/**
 * GET /health
 */
export async function fetchHealth() {
  const { data } = await api.get("/health");
  return data;
}

/**
 * POST /upload — multipart file upload with progress tracking.
 *
 * @param {File} file
 * @param {(percent: number) => void} onProgress
 */
export async function uploadDocument(file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);

  const { data } = await api.post("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded * 100) / event.total));
      }
    },
  });
  return data;
}

/**
 * POST /chat — streams the response using Server-Sent Events framing
 * over a plain fetch() call (axios does not support streaming response
 * bodies in the browser the way fetch does).
 *
 * @param {string} question
 * @param {object} handlers - { onSources, onToken, onDone, onError }
 * @param {AbortSignal} [signal]
 */
export async function streamChat(question, handlers, signal) {
  const { onSources, onToken, onDone, onError } = handlers;
  const url = `${API_BASE_URL.replace(/\/$/, "")}/chat`;

  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal,
    });
  } catch (err) {
    onError?.("Could not reach the server. Check your connection.");
    return;
  }

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      message = body.error || body.detail || message;
    } catch {
      /* response body wasn't JSON; keep default message */
    }
    onError?.(message);
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // SSE frames are separated by a blank line ("\n\n").
      const frames = buffer.split("\n\n");
      buffer = frames.pop(); // last, possibly incomplete frame stays in buffer

      for (const frame of frames) {
        const line = frame.trim();
        if (!line.startsWith("data:")) continue;

        const jsonStr = line.slice(5).trim();
        if (!jsonStr) continue;

        let event;
        try {
          event = JSON.parse(jsonStr);
        } catch {
          continue;
        }

        switch (event.type) {
          case "sources":
            onSources?.(event.sources || []);
            break;
          case "token":
            onToken?.(event.content || "");
            break;
          case "error":
            onError?.(event.message || "An error occurred while generating the answer.");
            break;
          case "done":
            onDone?.();
            break;
          default:
            break;
        }
      }
    }
  } catch (err) {
    if (err.name !== "AbortError") {
      onError?.("Connection to the server was interrupted.");
    }
  }
}
