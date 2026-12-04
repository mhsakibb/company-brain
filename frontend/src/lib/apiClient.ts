import type { BrainDocument, Citation } from "@/types/brain";

/**
 * Typed FastAPI client contract matching AI_DEVELOPER_ASSESSMENT.pdf endpoints:
 * /ask, /search, /documents, /upload, /health.
 * Set VITE_API_BASE_URL in frontend/.env when connecting the Python backend.
 */
const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(
    /\/$/,
    ""
  ) ?? "";

export interface ApiAskResponse {
  answer: string;
  citations: Array<
    Pick<Citation, "docId" | "docTitle" | "page" | "snippet">
  >;
  latency_ms?: number;
  tokens?: number;
}

export interface ApiSearchResult {
  doc: string;
  page: number;
  snippet: string;
  score: number;
}

export function hasBackendConfigured(): boolean {
  return Boolean(API_BASE_URL);
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  if (!API_BASE_URL) {
    throw new Error("VITE_API_BASE_URL is not configured.");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: "include",
    ...init,
  });

  if (!response.ok) {
    throw new Error(`API error (${response.status}): ${response.statusText}`);
  }

  return (await response.json()) as T;
}

export const brainApiClient = {
  health: () => requestJson<{ status: string }>("/health"),

  listDocuments: () => requestJson<BrainDocument[]>("/documents"),

  search: (query: string) =>
    requestJson<ApiSearchResult[]>(
      `/search?q=${encodeURIComponent(query)}`
    ),

  ask: (question: string) =>
    requestJson<ApiAskResponse>("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }),

  upload: (files: File[]) => {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    return requestJson<{ uploaded: number }>("/upload", {
      method: "POST",
      body: formData,
    });
  },
};
