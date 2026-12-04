export type DocumentSource = "drive" | "upload" | "fixture";

export type DocumentStatus = "ready" | "processing";

export interface DocumentPageContent {
  page: number;
  heading: string;
  body: string;
  highlightText?: string;
}

export interface BrainDocument {
  id: string;
  sourceId: string;
  driveFileId: string | null;
  revision: string;
  title: string;
  path: string;
  typeLabel: string;
  mime: string;
  pages: number;
  ownerId: string;
  ownerName: string;
  acl: string[];
  source: DocumentSource;
  updatedAt: string;
  status: DocumentStatus;
  checksum: string;
  pageContents: DocumentPageContent[];
}

export interface Citation {
  id: string;
  index: number;
  docId: string;
  docTitle: string;
  page: number;
  snippet: string;
  highlightText: string;
  fullPageText: string;
  pageHeading: string;
  source: DocumentSource;
  totalPages: number;
  ownerName: string;
}

export interface RetrievalMeta {
  retrieval: string;
  fusion: string;
  rerank: string;
  chunksUsed: string;
  permission: string;
  latencySec: number;
  tokens: number;
  sourcesUsed: DocumentSource[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  status?: "grounded" | "refusal" | "no_access";
  citations?: Citation[];
  retrievalMeta?: RetrievalMeta;
}

export interface OperationLogEntry {
  id: string;
  time: string;
  question: string;
  topDocument: string;
  citationsCount: number;
  latencySec: number;
  tokens: number;
  hitAt5: boolean;
  citationAccurate: boolean;
  refusalCorrect: boolean;
}

export interface UserAccount {
  id: string;
  name: string;
  email: string;
  password: string;
  initials: string;
  roleLabel: string;
}
