export type DocumentSource = "drive" | "upload" | "fixture";

export type DocumentStatus = "ready" | "processing";

export interface BrainDocument {
  id: string;
  source_id: string;
  drive_file_id: string | null;
  revision: string;
  title: string;
  path: string;
  mime: string;
  source_type: DocumentSource;
  owner_id: string;
  acl: string[];
  pages: number;
  checksum: string;
  status: DocumentStatus;
  updated_at: string;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  page: number;
  heading: string;
  text: string;
  tables_json: Array<Record<string, unknown>>;
}

export interface Citation {
  index: number;
  doc_id: string;
  doc_title: string;
  page: number;
  chunk_id: string;
  snippet: string;
  source_type: DocumentSource;
}

export interface McpCallRecord {
  server_name: string;
  tool_name: string;
  latency_ms: number;
  status: string;
}

export interface RetrievalMeta {
  retrieval: string;
  fusion: string;
  chunks_used: string;
  permission: string;
  latency_ms: number;
  tokens: number;
  model: string;
  provider: string;
  sources_used: string[];
  mcp_calls: McpCallRecord[];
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

export interface OpsQuestionLog {
  id: string;
  time: string;
  question: string;
  top_document: string;
  citations_count: number;
  latency_sec: number;
  tokens: number;
  provider: string;
  error_code: number | null;
}

export interface OpsMetrics {
  hit_at_5_pct: number;
  citation_accuracy_pct: number;
  refusals_correct: number;
  refusals_total: number;
  p50_latency_sec: number;
  total_sampled: number;
  errors_429_count: number;
  recent_questions: OpsQuestionLog[];
}

export interface UserAccount {
  id: string;
  email: string;
  name: string;
  auth_provider: string;
  role: string;
  created_at: string;
}

export interface UploadAttemptResult {
  id: string;
  fileName: string;
  outcome: "indexed" | "duplicate_skipped" | "error";
  chunkCount: number;
  checksum?: string;
  message: string;
}

export interface SyncStatusData {
  drive_connected: boolean;
  default_drive_folder_id: string;
  states: Array<{
    source_type: string;
    folder_id: string;
    page_token: string | null;
    tracked_files: number;
    last_synced_at: string;
  }>;
}
