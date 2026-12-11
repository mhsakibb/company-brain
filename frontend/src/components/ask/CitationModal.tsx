import { useEffect, useState } from "react";

import { FileText, Loader2, X } from "lucide-react";

import { useBrain } from "@/context/useBrain";
import { cn } from "@/lib/utils";
import type { Citation, DocumentChunk, DocumentSource } from "@/types/brain";

interface CitationModalProps {
  citation: Citation | null;
  onClose: () => void;
}

const SOURCE_BADGE_STYLES: Record<DocumentSource, string> = {
  drive: "bg-blue-50 text-blue-700 border-blue-200/80",
  upload: "bg-emerald-50 text-emerald-700 border-emerald-200/80",
  fixture: "bg-purple-50 text-purple-700 border-purple-200/80",
};

export default function CitationModal({
  citation,
  onClose,
}: CitationModalProps) {
  const { fetchDocumentChunks } = useBrain();
  const [pageChunks, setPageChunks] = useState<DocumentChunk[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!citation) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [citation, onClose]);

  useEffect(() => {
    if (!citation) return;
    let active = true;

    async function loadChunks() {
      if (!citation) return;
      setLoading(true);
      try {
        const allChunks = await fetchDocumentChunks(citation.doc_id);
        if (active) {
          setPageChunks(
            allChunks.filter((chunk) => chunk.page === citation.page)
          );
        }
      } catch {
        if (active) setPageChunks([]);
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadChunks();
    return () => {
      active = false;
    };
  }, [citation, fetchDocumentChunks]);

  if (!citation) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="citation-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6"
    >
      <button
        type="button"
        aria-label="Close source preview"
        onClick={onClose}
        className="absolute inset-0 bg-slate-950/45 backdrop-blur-[1px]"
      />

      <div className="relative z-10 flex max-h-[88vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-4 py-4 sm:px-6">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-[#164470] text-[11px] font-semibold text-white">
                {citation.index}
              </span>
              <h2
                id="citation-modal-title"
                className="truncate text-base font-semibold text-slate-900"
              >
                {citation.doc_title}
              </h2>
              <span
                className={cn(
                  "rounded-full border px-2 py-0.5 text-[11px] font-medium",
                  SOURCE_BADGE_STYLES[citation.source_type] ??
                    SOURCE_BADGE_STYLES.upload
                )}
              >
                {citation.source_type}
              </span>
            </div>

            <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1">
                <FileText size={13} />
                Page {citation.page}
              </span>
              <span className="font-mono text-[11px] text-slate-400">
                chunk: {citation.chunk_id}
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <X size={17} />
          </button>
        </div>

        {/* Source page content */}
        <div className="overflow-y-auto bg-[#f8fafc] p-4 sm:p-6">
          {loading ? (
            <div className="flex items-center justify-center gap-2 py-10 text-xs text-slate-500">
              <Loader2 size={15} className="animate-spin" />
              Loading source page...
            </div>
          ) : (
            <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 shadow-2xs sm:p-5">
              {pageChunks.length > 0 ? (
                pageChunks.map((chunk) => {
                  const isCited = chunk.id === citation.chunk_id;
                  return (
                    <div
                      key={chunk.id}
                      className={cn(
                        "rounded-lg p-3.5 text-[13.5px] leading-6 whitespace-pre-line",
                        isCited
                          ? "border border-amber-300 bg-amber-50/90 text-slate-900"
                          : "border border-slate-100 bg-slate-50/60 text-slate-700"
                      )}
                    >
                      {chunk.heading && (
                        <p className="mb-1 text-[11px] font-semibold tracking-wide text-slate-500 uppercase">
                          {chunk.heading}
                        </p>
                      )}
                      {isCited && (
                        <span className="mb-1.5 inline-block rounded bg-amber-200/70 px-1.5 py-0.5 text-[10px] font-semibold tracking-wider text-amber-900 uppercase">
                          Cited passage
                        </span>
                      )}
                      <p>{chunk.text}</p>
                    </div>
                  );
                })
              ) : (
                <div className="rounded-lg border border-amber-300 bg-amber-50/90 p-3.5 text-[13.5px] leading-6 text-slate-900">
                  <span className="mb-1 block text-[10px] font-semibold tracking-wider text-amber-800 uppercase">
                    Cited passage
                  </span>
                  {citation.snippet}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-slate-100 bg-white px-4 py-3 text-xs text-slate-500 sm:px-6">
          <span>Verified chunk from PostgreSQL + Qdrant ACL index</span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-[#164470] px-3.5 py-1.5 font-medium text-white transition hover:bg-[#12385d]"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
