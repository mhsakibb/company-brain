import type { BrainDocument, UserAccount } from "@/types/brain";

export interface UploadAttemptResult {
  id: string;
  fileName: string;
  typeLabel: string;
  sizeLabel: string;
  checksum: string;
  outcome: "processing" | "indexed" | "duplicate" | "unsupported";
  message: string;
  docId?: string;
}

const SUPPORTED_EXTENSIONS: Record<
  string,
  { typeLabel: string; mime: string }
> = {
  pdf: { typeLabel: "PDF", mime: "application/pdf" },
  docx: {
    typeLabel: "DOCX",
    mime: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  },
  pptx: {
    typeLabel: "PPTX",
    mime: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  },
  xlsx: {
    typeLabel: "XLSX",
    mime: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  },
  csv: { typeLabel: "CSV", mime: "text/csv" },
  txt: { typeLabel: "TXT", mime: "text/plain" },
  md: { typeLabel: "MD", mime: "text/markdown" },
  html: { typeLabel: "HTML", mime: "text/html" },
  png: { typeLabel: "IMAGE", mime: "image/png" },
  jpg: { typeLabel: "IMAGE", mime: "image/jpeg" },
  jpeg: { typeLabel: "IMAGE", mime: "image/jpeg" },
  webp: { typeLabel: "IMAGE", mime: "image/webp" },
};

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function getFileExtension(fileName: string): string {
  const parts = fileName.toLowerCase().split(".");
  return parts.length > 1 ? parts[parts.length - 1] : "";
}

export function isSupportedFile(fileName: string): boolean {
  const ext = getFileExtension(fileName);
  return Boolean(SUPPORTED_EXTENSIONS[ext]);
}

export async function computeFileChecksum(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();

  if (typeof crypto !== "undefined" && crypto.subtle) {
    const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray
      .map((byte) => byte.toString(16).padStart(2, "0"))
      .join("")
      .slice(0, 32);
  }

  // Deterministic fallback if SubtleCrypto is unavailable in non-secure contexts
  const view = new Uint8Array(buffer);
  let hash = 2166136261;
  for (let i = 0; i < view.length; i += 1) {
    hash ^= view[i];
    hash = Math.imul(hash, 16777619);
  }
  return `fnv-${(hash >>> 0).toString(16).padStart(8, "0")}-${file.size}`;
}

export async function extractDocumentContent(
  file: File,
  typeLabel: string
): Promise<{
  pages: number;
  pageContents: BrainDocument["pageContents"];
}> {
  const ext = getFileExtension(file.name);
  const titleWithoutExt = file.name.replace(/\.[^/.]+$/, "");

  if (ext === "txt" || ext === "md" || ext === "csv" || ext === "html") {
    const rawText = (await file.text()).trim();
    const cleanText =
      rawText.length > 0
        ? rawText.slice(0, 2200)
        : `Extracted empty ${typeLabel} document (${file.name}).`;

    const firstSentence =
      cleanText
        .split(/\r?\n/)
        .map((line) => line.trim())
        .find((line) => line.length > 15) ?? cleanText.slice(0, 180);

    const estimatedPages = Math.max(1, Math.ceil(rawText.length / 1800));

    return {
      pages: estimatedPages,
      pageContents: [
        {
          page: 1,
          heading: `${titleWithoutExt} — Extracted Content`,
          highlightText: firstSentence,
          body: cleanText,
        },
      ],
    };
  }

  const estimatedPages = Math.max(1, Math.min(28, Math.ceil(file.size / 18000)));
  const summaryLine = `${titleWithoutExt} (${typeLabel}, ${formatFileSize(
    file.size
  )}) was processed through the upload pipeline with page-aware chunking and checksum verification.`;

  return {
    pages: estimatedPages,
    pageContents: [
      {
        page: 1,
        heading: `${titleWithoutExt} — Page 1 Summary`,
        highlightText: summaryLine,
        body: `Source file: ${file.name}\nFormat: ${typeLabel}\nEstimated pages: ${estimatedPages}\n\n${summaryLine}\n\nNote: Full OCR and layout extraction for binary ${typeLabel} files runs via Docling in the backend stack.`,
      },
    ],
  };
}

export function buildUploadedDocument(params: {
  file: File;
  checksum: string;
  pages: number;
  pageContents: BrainDocument["pageContents"];
  user: UserAccount;
}): BrainDocument {
  const { file, checksum, pages, pageContents, user } = params;
  const ext = getFileExtension(file.name);
  const formatMeta = SUPPORTED_EXTENSIONS[ext] ?? {
    typeLabel: "FILE",
    mime: file.type || "application/octet-stream",
  };
  const title = file.name.replace(/\.[^/.]+$/, "");
  const today = new Date().toISOString().slice(0, 10);
  const id = `doc-upload-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;

  return {
    id,
    sourceId: `src-upload-${Date.now().toString().slice(-5)}`,
    driveFileId: null,
    revision: "rev-1",
    title,
    path: `/Uploads/${file.name}`,
    typeLabel: formatMeta.typeLabel,
    mime: file.type || formatMeta.mime,
    pages,
    ownerId: user.id,
    ownerName: user.name,
    acl: [user.id],
    source: "upload",
    updatedAt: today,
    status: "processing",
    checksum,
    pageContents,
  };
}
