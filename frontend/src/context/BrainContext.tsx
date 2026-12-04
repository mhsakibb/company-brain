import {
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  DEFAULT_USER_ID,
  DEMO_USERS,
  INITIAL_DOCUMENTS,
  INITIAL_MESSAGES,
  INITIAL_OPERATION_LOGS,
} from "@/data/demoData";
import { runLocalHybridRag } from "@/lib/ragEngine";
import {
  buildUploadedDocument,
  computeFileChecksum,
  extractDocumentContent,
  formatFileSize,
  getFileExtension,
  isSupportedFile,
  type UploadAttemptResult,
} from "@/lib/uploadPipeline";
import type {
  BrainDocument,
  ChatMessage,
  OperationLogEntry,
  UserAccount,
} from "@/types/brain";
import {
  BrainContext,
  type AuthActionResult,
  type BrainContextValue,
} from "./useBrain";

const STORAGE_KEY = "company-brain-v1-state";

interface PersistedState {
  users: UserAccount[];
  activeUserId: string;
  isAuthenticated: boolean;
  documents: BrainDocument[];
  messages: ChatMessage[];
  operationLogs: OperationLogEntry[];
}

function buildInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "CB";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function formatCurrentTime(): string {
  const now = new Date();
  const hours = String(now.getHours()).padStart(2, "0");
  const minutes = String(now.getMinutes()).padStart(2, "0");
  return `${hours}:${minutes}`;
}

function getDefaultState(): PersistedState {
  return {
    users: DEMO_USERS,
    activeUserId: DEFAULT_USER_ID,
    isAuthenticated: false,
    documents: INITIAL_DOCUMENTS,
    messages: INITIAL_MESSAGES,
    operationLogs: INITIAL_OPERATION_LOGS,
  };
}

function loadInitialState(): PersistedState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return getDefaultState();
    const parsed = JSON.parse(raw) as Partial<PersistedState>;

    return {
      users: parsed.users?.length ? parsed.users : DEMO_USERS,
      activeUserId: parsed.activeUserId || DEFAULT_USER_ID,
      isAuthenticated: Boolean(parsed.isAuthenticated),
      documents: parsed.documents?.length ? parsed.documents : INITIAL_DOCUMENTS,
      messages: parsed.messages?.length ? parsed.messages : INITIAL_MESSAGES,
      operationLogs: parsed.operationLogs?.length
        ? parsed.operationLogs
        : INITIAL_OPERATION_LOGS,
    };
  } catch {
    return getDefaultState();
  }
}

export function BrainProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<PersistedState>(loadInitialState);
  const [isAsking, setIsAsking] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadHistory, setUploadHistory] = useState<UploadAttemptResult[]>([]);
  const [resetNotice, setResetNotice] = useState("");

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Ignore storage quota errors in restricted browsing modes
    }
  }, [state]);

  const currentUser = useMemo(() => {
    return (
      state.users.find((user) => user.id === state.activeUserId) ??
      state.users[0] ??
      DEMO_USERS[0]
    );
  }, [state.users, state.activeUserId]);

  const visibleDocuments = useMemo(() => {
    return state.documents.filter(
      (doc) =>
        doc.ownerId === currentUser.id || doc.acl.includes(currentUser.id)
    );
  }, [state.documents, currentUser.id]);

  function signIn(email: string, password: string): AuthActionResult {
    const normalizedEmail = email.trim().toLowerCase();
    const matchedUser = state.users.find(
      (user) => user.email.toLowerCase() === normalizedEmail
    );

    if (!matchedUser) {
      return {
        ok: false,
        error:
          "No account found for this email. Use mhsakib@gmail.com or create a new account.",
      };
    }

    if (matchedUser.password !== password) {
      return {
        ok: false,
        error: "Incorrect password. Please check your credentials and try again.",
      };
    }

    setState((prev) => ({
      ...prev,
      activeUserId: matchedUser.id,
      isAuthenticated: true,
    }));

    return { ok: true };
  }

  function signInWithGoogle() {
    setState((prev) => ({
      ...prev,
      activeUserId: DEFAULT_USER_ID,
      isAuthenticated: true,
    }));
  }

  function signUp(
    name: string,
    email: string,
    password: string
  ): AuthActionResult {
    const normalizedEmail = email.trim().toLowerCase();
    const existing = state.users.find(
      (user) => user.email.toLowerCase() === normalizedEmail
    );

    if (existing) {
      return {
        ok: false,
        error: "An account with this work email already exists. Please sign in.",
      };
    }

    const newUser: UserAccount = {
      id: `user-${Date.now()}`,
      name: name.trim(),
      email: normalizedEmail,
      password,
      initials: buildInitials(name),
      roleLabel: "User · Northwind Labs",
    };

    setState((prev) => ({
      ...prev,
      users: [...prev.users, newUser],
      activeUserId: newUser.id,
      isAuthenticated: true,
    }));

    return { ok: true };
  }

  function signOut() {
    setState((prev) => ({
      ...prev,
      isAuthenticated: false,
    }));
  }

  function switchUser(userId: string) {
    setState((prev) => ({
      ...prev,
      activeUserId: userId,
    }));
  }

  async function askQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || isAsking) return;

    const timestamp = formatCurrentTime();
    const userMessage: ChatMessage = {
      id: `msg-user-${Date.now()}`,
      role: "user",
      content: trimmed,
      createdAt: timestamp,
    };

    setState((prev) => ({
      ...prev,
      messages: [...prev.messages, userMessage],
    }));

    setIsAsking(true);

    // Brief realistic retrieval delay
    await new Promise((resolve) => setTimeout(resolve, 380));

    const result = runLocalHybridRag(
      trimmed,
      state.documents,
      currentUser.id
    );

    const assistantMessage: ChatMessage = {
      id: `msg-assistant-${Date.now()}`,
      role: "assistant",
      status: result.status,
      content: result.answer,
      createdAt: formatCurrentTime(),
      citations: result.citations,
      retrievalMeta: result.retrievalMeta,
    };

    const newOpLog: OperationLogEntry = {
      id: `op-${Date.now()}`,
      time: formatCurrentTime(),
      question: trimmed,
      topDocument: result.topDocument,
      citationsCount: result.citations.length,
      latencySec: result.retrievalMeta.latencySec,
      tokens: result.retrievalMeta.tokens,
      hitAt5: result.status === "grounded",
      citationAccurate: result.status === "grounded",
      refusalCorrect: true,
    };

    setState((prev) => ({
      ...prev,
      messages: [...prev.messages, assistantMessage],
      operationLogs: [newOpLog, ...prev.operationLogs].slice(0, 50),
    }));

    setIsAsking(false);
  }

  async function uploadFiles(fileList: FileList | File[]) {
    const files = Array.from(fileList);
    if (files.length === 0 || isUploading) return;

    setIsUploading(true);

    try {
      const knownChecksums = new Set(
        state.documents
          .filter(
            (doc) =>
              doc.ownerId === currentUser.id || doc.acl.includes(currentUser.id)
          )
          .map((doc) => doc.checksum)
      );

      const batchAttempts: UploadAttemptResult[] = [];
      const newDocs: BrainDocument[] = [];

      for (const file of files) {
        const ext = getFileExtension(file.name);
        const typeLabel = ext ? ext.toUpperCase() : "FILE";
        const sizeLabel = formatFileSize(file.size);

        if (!isSupportedFile(file.name)) {
          batchAttempts.push({
            id: `up-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            fileName: file.name,
            typeLabel,
            sizeLabel,
            checksum: "—",
            outcome: "unsupported",
            message:
              "Unsupported format. Use PDF, DOCX, PPTX, XLSX, CSV, TXT, MD, HTML, or an image.",
          });
          continue;
        }

        const checksum = await computeFileChecksum(file);

        if (knownChecksums.has(checksum)) {
          batchAttempts.push({
            id: `up-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            fileName: file.name,
            typeLabel,
            sizeLabel,
            checksum,
            outcome: "duplicate",
            message:
              "Matching SHA-256 checksum already indexed. Skipped to avoid duplicate rows.",
          });
          continue;
        }

        knownChecksums.add(checksum);
        const extracted = await extractDocumentContent(file, typeLabel);
        const newDoc = buildUploadedDocument({
          file,
          checksum,
          pages: extracted.pages,
          pageContents: extracted.pageContents,
          user: currentUser,
        });

        newDocs.push(newDoc);
        batchAttempts.push({
          id: `up-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          fileName: file.name,
          typeLabel: newDoc.typeLabel,
          sizeLabel,
          checksum,
          outcome: "processing",
          message: `Extracting ${newDoc.pages} ${newDoc.pages === 1 ? "page" : "pages"} & chunking...`,
          docId: newDoc.id,
        });
      }

      if (batchAttempts.length > 0) {
        setUploadHistory((prev) => [...batchAttempts, ...prev].slice(0, 20));
      }

      if (newDocs.length > 0) {
        setState((prev) => ({
          ...prev,
          documents: [...newDocs, ...prev.documents],
        }));

        const newDocIds = new Set(newDocs.map((doc) => doc.id));

        await new Promise((resolve) => setTimeout(resolve, 900));

        setState((prev) => ({
          ...prev,
          documents: prev.documents.map((doc) =>
            newDocIds.has(doc.id) ? { ...doc, status: "ready" } : doc
          ),
        }));

        setUploadHistory((prev) =>
          prev.map((item) =>
            item.docId && newDocIds.has(item.docId)
              ? {
                  ...item,
                  outcome: "indexed",
                  message: "Extracted, chunked, and indexed in your workspace.",
                }
              : item
          )
        );
      }
    } finally {
      setIsUploading(false);
    }
  }

  function clearUploadHistory() {
    setUploadHistory([]);
  }

  function resetDemo() {
    setState((prev) => ({
      ...getDefaultState(),
      isAuthenticated: prev.isAuthenticated,
      activeUserId: prev.activeUserId,
    }));
    setUploadHistory([]);
    setResetNotice("Demo data restored");
    setTimeout(() => {
      setResetNotice("");
    }, 2200);
  }

  const value: BrainContextValue = {
    currentUser,
    users: state.users,
    isAuthenticated: state.isAuthenticated,
    documents: state.documents,
    visibleDocuments,
    messages: state.messages,
    operationLogs: state.operationLogs,
    uploadHistory,
    isAsking,
    isUploading,
    resetNotice,
    signIn,
    signInWithGoogle,
    signUp,
    signOut,
    switchUser,
    askQuestion,
    uploadFiles,
    clearUploadHistory,
    resetDemo,
  };

  return (
    <BrainContext.Provider value={value}>{children}</BrainContext.Provider>
  );
}
