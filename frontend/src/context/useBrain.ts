import { createContext, useContext } from "react";

import type {
  BrainDocument,
  ChatMessage,
  DocumentChunk,
  OpsMetrics,
  SyncStatusData,
  UploadAttemptResult,
  UserAccount,
} from "@/types/brain";

export interface AuthActionResult {
  ok: boolean;
  error?: string;
}

export interface BrainContextValue {
  currentUser: UserAccount | null;
  isAuthLoading: boolean;
  isAuthenticated: boolean;
  documents: BrainDocument[];
  messages: ChatMessage[];
  opsMetrics: OpsMetrics;
  syncStatus: SyncStatusData | null;
  uploadHistory: UploadAttemptResult[];
  isAsking: boolean;
  isUploading: boolean;
  isSyncing: boolean;
  syncNotice: string;
  signIn: (email: string, password: string) => Promise<AuthActionResult>;
  signInWithGoogle: () => void;
  signUp: (
    name: string,
    email: string,
    password: string
  ) => Promise<AuthActionResult>;
  signOut: () => Promise<void>;
  askQuestion: (question: string) => Promise<void>;
  uploadFiles: (files: FileList | File[]) => Promise<void>;
  syncSource: (source: "fixture" | "drive") => Promise<void>;
  fetchDocumentChunks: (docId: string) => Promise<DocumentChunk[]>;
  refreshWorkspace: () => Promise<void>;
  clearUploadHistory: () => void;
}

export const BrainContext = createContext<BrainContextValue | null>(null);

export function useBrain(): BrainContextValue {
  const ctx = useContext(BrainContext);
  if (!ctx) {
    throw new Error("useBrain must be used inside a BrainProvider");
  }
  return ctx;
}
