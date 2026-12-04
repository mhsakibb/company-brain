import { createContext, useContext } from "react";

import type { UploadAttemptResult } from "@/lib/uploadPipeline";
import type {
  BrainDocument,
  ChatMessage,
  OperationLogEntry,
  UserAccount,
} from "@/types/brain";

export interface AuthActionResult {
  ok: boolean;
  error?: string;
}

export interface BrainContextValue {
  currentUser: UserAccount;
  users: UserAccount[];
  isAuthenticated: boolean;
  documents: BrainDocument[];
  visibleDocuments: BrainDocument[];
  messages: ChatMessage[];
  operationLogs: OperationLogEntry[];
  uploadHistory: UploadAttemptResult[];
  isAsking: boolean;
  isUploading: boolean;
  resetNotice: string;
  signIn: (email: string, password: string) => AuthActionResult;
  signInWithGoogle: () => void;
  signUp: (name: string, email: string, password: string) => AuthActionResult;
  signOut: () => void;
  switchUser: (userId: string) => void;
  askQuestion: (question: string) => Promise<void>;
  uploadFiles: (files: FileList | File[]) => Promise<void>;
  clearUploadHistory: () => void;
  resetDemo: () => void;
}

export const BrainContext = createContext<BrainContextValue | null>(null);

export function useBrain(): BrainContextValue {
  const ctx = useContext(BrainContext);
  if (!ctx) {
    throw new Error("useBrain must be used inside a BrainProvider");
  }
  return ctx;
}
