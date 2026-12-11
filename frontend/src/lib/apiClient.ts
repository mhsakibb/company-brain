import type {
  BrainDocument,
  Citation,
  DocumentChunk,
  OpsMetrics,
  RetrievalMeta,
  SyncStatusData,
  UserAccount,
} from "@/types/brain";

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(
    /\/$/,
    ""
  ) ?? "http://localhost:8000";

export interface AuthResponse {
  user: UserAccount;
  access_token: string;
  token_type: string;
}

export interface AskApiResponse {
  trace_id: string;
  answer: string;
  status: "grounded" | "refusal" | "no_access";
  citations: Citation[];
  retrieval_meta: RetrievalMeta;
}

export interface UploadApiResponse {
  results: Array<{
    filename: string;
    status: "indexed" | "duplicate_skipped" | "error";
    chunk_count: number;
    document: BrainDocument | null;
    error: string | null;
  }>;
  indexed_count: number;
  duplicate_count: number;
}

export interface SyncApiResponse {
  source: string;
  folder_id: string;
  incremental: boolean;
  examined_files: number;
  indexed_count: number;
  duplicate_count: number;
  error_count: number;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: "include",
    ...init,
  });

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody?.detail) detail = errBody.detail;
    } catch {
      // Ignore JSON parse failure on non-JSON error responses
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export const brainApiClient = {
  baseUrl: API_BASE_URL,

  auth: {
    me: () => requestJson<UserAccount>("/auth/me"),
    login: (email: string, password: string) =>
      requestJson<AuthResponse>("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      }),
    register: (name: string, email: string, password: string) =>
      requestJson<AuthResponse>("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password }),
      }),
    logout: () =>
      requestJson<{ status: string }>("/auth/logout", { method: "POST" }),
    googleLoginUrl: () => `${API_BASE_URL}/auth/google/login`,
  },

  documents: {
    list: () =>
      requestJson<{ documents: BrainDocument[]; total: number }>("/documents"),
    chunks: (docId: string) =>
      requestJson<DocumentChunk[]>(`/documents/${docId}/chunks`),
    upload: (files: File[]) => {
      const formData = new FormData();
      files.forEach((file) => formData.append("files", file));
      return requestJson<UploadApiResponse>("/upload", {
        method: "POST",
        body: formData,
      });
    },
  },

  sync: {
    run: (source: "fixture" | "drive", folderId?: string) =>
      requestJson<SyncApiResponse>("/sync", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source,
          folder_id: folderId || undefined,
        }),
      }),
    status: () => requestJson<SyncStatusData>("/sync/status"),
  },

  ask: (question: string, k = 5) =>
    requestJson<AskApiResponse>("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, k }),
    }),

  ops: {
    metrics: () => requestJson<OpsMetrics>("/ops/metrics"),
  },
};
