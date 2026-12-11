import {
  useCallback,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { brainApiClient } from "@/lib/apiClient";
import type {
  BrainDocument,
  ChatMessage,
  DocumentChunk,
  OpsMetrics,
  SyncStatusData,
  UploadAttemptResult,
  UserAccount,
} from "@/types/brain";
import {
  BrainContext,
  type AuthActionResult,
  type BrainContextValue,
} from "./useBrain";

const EMPTY_OPS: OpsMetrics = {
  hit_at_5_pct: 0,
  citation_accuracy_pct: 0,
  refusals_correct: 0,
  refusals_total: 0,
  p50_latency_sec: 0,
  total_sampled: 0,
  errors_429_count: 0,
  recent_questions: [],
};

function formatTimeNow(): string {
  const now = new Date();
  return `${String(now.getHours()).padStart(2, "0")}:${String(
    now.getMinutes()
  ).padStart(2, "0")}`;
}

export function BrainProvider({ children }: { children: ReactNode }) {
  const [currentUser, setCurrentUser] = useState<UserAccount | null>(null);
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [documents, setDocuments] = useState<BrainDocument[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [opsMetrics, setOpsMetrics] = useState<OpsMetrics>(EMPTY_OPS);
  const [syncStatus, setSyncStatus] = useState<SyncStatusData | null>(null);
  const [uploadHistory, setUploadHistory] = useState<UploadAttemptResult[]>([]);

  const [isAsking, setIsAsking] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncNotice, setSyncNotice] = useState("");

  const refreshWorkspace = useCallback(async () => {
    const [docsRes, opsRes, syncRes] = await Promise.all([
      brainApiClient.documents.list(),
      brainApiClient.ops.metrics(),
      brainApiClient.sync.status(),
    ]);
    setDocuments(docsRes.documents);
    setOpsMetrics(opsRes);
    setSyncStatus(syncRes);
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrateSession() {
      try {
        const user = await brainApiClient.auth.me();
        if (!active) return;
        setCurrentUser(user);
        await refreshWorkspace();
      } catch {
        if (active) {
          setCurrentUser(null);
        }
      } finally {
        if (active) {
          setIsAuthLoading(false);
        }
      }
    }
    void hydrateSession();
    return () => {
      active = false;
    };
  }, [refreshWorkspace]);

  async function signIn(
    email: string,
    password: string
  ): Promise<AuthActionResult> {
    try {
      const res = await brainApiClient.auth.login(email, password);
      setCurrentUser(res.user);
      setMessages([]);
      setUploadHistory([]);
      await refreshWorkspace();
      return { ok: true };
    } catch (err) {
      return {
        ok: false,
        error: err instanceof Error ? err.message : "Sign-in failed.",
      };
    }
  }

  function signInWithGoogle() {
    window.location.href = brainApiClient.auth.googleLoginUrl();
  }

  async function signUp(
    name: string,
    email: string,
    password: string
  ): Promise<AuthActionResult> {
    try {
      const res = await brainApiClient.auth.register(name, email, password);
      setCurrentUser(res.user);
      setMessages([]);
      setUploadHistory([]);
      await refreshWorkspace();
      return { ok: true };
    } catch (err) {
      return {
        ok: false,
        error: err instanceof Error ? err.message : "Registration failed.",
      };
    }
  }

  async function signOut() {
    try {
      await brainApiClient.auth.logout();
    } finally {
      setCurrentUser(null);
      setDocuments([]);
      setMessages([]);
      setOpsMetrics(EMPTY_OPS);
      setSyncStatus(null);
      setUploadHistory([]);
    }
  }

  async function askQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || isAsking) return;

    const userMsg: ChatMessage = {
      id: `msg-u-${Date.now()}`,
      role: "user",
      content: trimmed,
      createdAt: formatTimeNow(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsAsking(true);

    try {
      const res = await brainApiClient.ask(trimmed, 5);
      const assistantMsg: ChatMessage = {
        id: res.trace_id,
        role: "assistant",
        status: res.status,
        content: res.answer,
        createdAt: formatTimeNow(),
        citations: res.citations,
        retrievalMeta: res.retrieval_meta,
      };
      setMessages((prev) => [...prev, assistantMsg]);

      const freshOps = await brainApiClient.ops.metrics();
      setOpsMetrics(freshOps);
    } catch (err) {
      const errMsg: ChatMessage = {
        id: `msg-err-${Date.now()}`,
        role: "assistant",
        status: "refusal",
        content:
          err instanceof Error
            ? `Unable to answer right now: ${err.message}`
            : "Unable to answer right now.",
        createdAt: formatTimeNow(),
        citations: [],
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setIsAsking(false);
    }
  }

  async function uploadFiles(fileList: FileList | File[]) {
    const files = Array.from(fileList);
    if (files.length === 0 || isUploading) return;

    setIsUploading(true);
    try {
      const res = await brainApiClient.documents.upload(files);
      const mapped: UploadAttemptResult[] = res.results.map((item, idx) => ({
        id: `up-${Date.now()}-${idx}`,
        fileName: item.filename,
        outcome: item.status,
        chunkCount: item.chunk_count,
        checksum: item.document?.checksum,
        message:
          item.status === "indexed"
            ? `Extracted & indexed ${item.chunk_count} page-aware chunks.`
            : item.status === "duplicate_skipped"
              ? "Matching SHA-256 checksum already indexed. Skipped duplicate."
              : item.error ?? "Upload failed.",
      }));

      setUploadHistory((prev) => [...mapped, ...prev].slice(0, 20));
      await refreshWorkspace();
    } catch (err) {
      const fallback: UploadAttemptResult = {
        id: `up-err-${Date.now()}`,
        fileName: files.map((f) => f.name).join(", "),
        outcome: "error",
        chunkCount: 0,
        message: err instanceof Error ? err.message : "Upload failed.",
      };
      setUploadHistory((prev) => [fallback, ...prev].slice(0, 20));
    } finally {
      setIsUploading(false);
    }
  }

  async function syncSource(source: "fixture" | "drive") {
    if (isSyncing) return;
    setIsSyncing(true);
    setSyncNotice("");

    try {
      const res = await brainApiClient.sync.run(source);
      await refreshWorkspace();
      setSyncNotice(
        res.examined_files === 0
          ? "Up to date (0 changed)"
          : `Synced ${res.indexed_count} new, ${res.duplicate_count} skipped`
      );
      setTimeout(() => setSyncNotice(""), 3500);
    } catch (err) {
      setSyncNotice(err instanceof Error ? err.message : "Sync failed");
      setTimeout(() => setSyncNotice(""), 4000);
    } finally {
      setIsSyncing(false);
    }
  }

  async function fetchDocumentChunks(docId: string): Promise<DocumentChunk[]> {
    return brainApiClient.documents.chunks(docId);
  }

  function clearUploadHistory() {
    setUploadHistory([]);
  }

  const value: BrainContextValue = {
    currentUser,
    isAuthLoading,
    isAuthenticated: currentUser !== null,
    documents,
    messages,
    opsMetrics,
    syncStatus,
    uploadHistory,
    isAsking,
    isUploading,
    isSyncing,
    syncNotice,
    signIn,
    signInWithGoogle,
    signUp,
    signOut,
    askQuestion,
    uploadFiles,
    syncSource,
    fetchDocumentChunks,
    refreshWorkspace,
    clearUploadHistory,
  };

  return (
    <BrainContext.Provider value={value}>{children}</BrainContext.Provider>
  );
}
