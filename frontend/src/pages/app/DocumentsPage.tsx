import { useMemo, useState } from "react";

import { RefreshCw, Search } from "lucide-react";

import DocumentDetailModal from "@/components/documents/DocumentDetailModal";
import PageHeader from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useBrain } from "@/context/useBrain";
import { cn } from "@/lib/utils";
import type {
  BrainDocument,
  DocumentSource,
  DocumentStatus,
} from "@/types/brain";

const SOURCE_PILL_STYLES: Record<DocumentSource, string> = {
  drive: "bg-blue-50 text-blue-700",
  upload: "bg-emerald-50 text-emerald-700",
  fixture: "bg-purple-50 text-purple-700",
};

const STATUS_PILL_STYLES: Record<DocumentStatus, string> = {
  ready: "bg-emerald-50 text-emerald-700",
  processing: "bg-slate-100 text-slate-600",
};

function shortTypeFromMime(mime: string, path: string): string {
  const ext = path.split(".").pop()?.toUpperCase();
  if (ext && ext.length <= 5) return ext;
  if (mime.includes("pdf")) return "PDF";
  if (mime.includes("word")) return "DOCX";
  if (mime.includes("sheet")) return "XLSX";
  if (mime.includes("presentation")) return "PPTX";
  if (mime.includes("csv")) return "CSV";
  return "FILE";
}

export default function DocumentsPage() {
  const { documents, currentUser, syncSource, isSyncing } = useBrain();

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<DocumentStatus | "all">(
    "all"
  );
  const [selectedDoc, setSelectedDoc] = useState<BrainDocument | null>(null);

  const readyCount = useMemo(
    () => documents.filter((doc) => doc.status === "ready").length,
    [documents]
  );

  const processingCount = useMemo(
    () => documents.filter((doc) => doc.status === "processing").length,
    [documents]
  );

  const ownerDisplay = currentUser?.name ?? "Owner";

  const filteredDocuments = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return documents.filter((doc) => {
      if (statusFilter !== "all" && doc.status !== statusFilter) {
        return false;
      }

      if (!query) return true;

      const typeLabel = shortTypeFromMime(doc.mime, doc.path).toLowerCase();
      return (
        doc.title.toLowerCase().includes(query) ||
        ownerDisplay.toLowerCase().includes(query) ||
        typeLabel.includes(query) ||
        doc.source_type.toLowerCase().includes(query)
      );
    });
  }, [documents, searchQuery, statusFilter, ownerDisplay]);

  function toggleStatusFilter(target: DocumentStatus) {
    setStatusFilter((prev) => (prev === target ? "all" : target));
  }

  return (
    <div>
      <PageHeader
        title="Document registry"
        description="Every indexed file, its source, and its status."
      />

      <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-2xs">
        <div className="flex flex-col gap-3 border-b border-slate-100 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-5">
          <div className="relative w-full sm:max-w-[290px]">
            <Search
              size={15}
              className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-slate-400"
            />
            <Input
              type="search"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="Filter by name, owner, or type"
              aria-label="Filter documents"
              className="h-9 rounded-lg border-slate-200 bg-white pl-9 text-xs text-slate-800 placeholder:text-slate-400 sm:text-[13px]"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => toggleStatusFilter("ready")}
              className={cn(
                "rounded-full px-3 py-1 text-xs font-medium transition",
                "bg-emerald-50 text-emerald-700",
                statusFilter === "ready" && "ring-2 ring-emerald-500/40"
              )}
            >
              {readyCount} ready
            </button>

            <button
              type="button"
              onClick={() => toggleStatusFilter("processing")}
              className={cn(
                "rounded-full px-3 py-1 text-xs font-medium transition",
                "bg-slate-100 text-slate-600",
                statusFilter === "processing" && "ring-2 ring-slate-400/50"
              )}
            >
              {processingCount} processing
            </button>

            <Button
              type="button"
              variant="outline"
              disabled={isSyncing}
              onClick={() => void syncSource("fixture")}
              className="h-7 gap-1.5 rounded-full border-slate-200 px-3 text-xs text-slate-700"
            >
              <RefreshCw
                size={12}
                className={isSyncing ? "animate-spin" : ""}
              />
              {isSyncing ? "Syncing..." : "Sync corpus"}
            </Button>
          </div>
        </div>

        {/* Desktop & Tablet Table */}
        <div className="hidden overflow-x-auto sm:block">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-slate-100 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                <th className="px-5 py-3">DOCUMENT</th>
                <th className="px-4 py-3">TYPE</th>
                <th className="px-4 py-3">PAGES</th>
                <th className="px-4 py-3">OWNER</th>
                <th className="px-4 py-3">SOURCE</th>
                <th className="px-4 py-3">UPDATED</th>
                <th className="px-5 py-3">STATUS</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100 text-[13px]">
              {filteredDocuments.map((doc) => {
                const typeLabel = shortTypeFromMime(doc.mime, doc.path);
                return (
                  <tr
                    key={doc.id}
                    onClick={() => setSelectedDoc(doc)}
                    className="cursor-pointer transition-colors hover:bg-slate-50/80"
                  >
                    <td className="px-5 py-3.5 font-medium text-slate-800">
                      {doc.title}
                    </td>
                    <td className="px-4 py-3.5 text-slate-600">{typeLabel}</td>
                    <td className="px-4 py-3.5 tabular-nums text-slate-600">
                      {doc.pages}
                    </td>
                    <td className="px-4 py-3.5 text-slate-600">
                      {ownerDisplay}
                    </td>
                    <td className="px-4 py-3.5">
                      <span
                        className={cn(
                          "inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-medium",
                          SOURCE_PILL_STYLES[doc.source_type] ??
                            SOURCE_PILL_STYLES.upload
                        )}
                      >
                        {doc.source_type}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 tabular-nums text-slate-500">
                      {doc.updated_at.slice(0, 10)}
                    </td>
                    <td className="px-5 py-3.5">
                      <span
                        className={cn(
                          "inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-medium",
                          STATUS_PILL_STYLES[doc.status] ??
                            STATUS_PILL_STYLES.ready
                        )}
                      >
                        {doc.status}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Mobile stacked list (375px - 639px) */}
        <div className="divide-y divide-slate-100 sm:hidden">
          {filteredDocuments.map((doc) => {
            const typeLabel = shortTypeFromMime(doc.mime, doc.path);
            return (
              <button
                key={doc.id}
                type="button"
                onClick={() => setSelectedDoc(doc)}
                className="flex w-full flex-col gap-2 px-4 py-3.5 text-left transition hover:bg-slate-50"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[13.5px] font-medium text-slate-900">
                    {doc.title}
                  </span>
                  <span
                    className={cn(
                      "shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-medium",
                      STATUS_PILL_STYLES[doc.status] ??
                        STATUS_PILL_STYLES.ready
                    )}
                  >
                    {doc.status}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                  <span>{typeLabel}</span>
                  <span>·</span>
                  <span>{doc.pages} pages</span>
                  <span>·</span>
                  <span>{ownerDisplay}</span>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span
                    className={cn(
                      "inline-flex rounded-full px-2 py-0.5 text-[11px] font-medium",
                      SOURCE_PILL_STYLES[doc.source_type] ??
                        SOURCE_PILL_STYLES.upload
                    )}
                  >
                    {doc.source_type}
                  </span>
                  <span className="tabular-nums text-slate-400">
                    {doc.updated_at.slice(0, 10)}
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {filteredDocuments.length === 0 && (
          <div className="px-6 py-10 text-center">
            <p className="text-sm font-medium text-slate-700">
              {documents.length === 0
                ? "No documents indexed for this account yet"
                : "No matching documents found"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {documents.length === 0
                ? "Click Sync corpus above or upload files in the Upload tab."
                : "Try adjusting your search query or status filter."}
            </p>
          </div>
        )}
      </section>

      <DocumentDetailModal
        document={selectedDoc}
        onClose={() => setSelectedDoc(null)}
      />
    </div>
  );
}
