import { useEffect } from "react";

import { FileText, ShieldCheck, X } from "lucide-react";

import { cn } from "@/lib/utils";
import type { BrainDocument, DocumentSource } from "@/types/brain";

interface DocumentDetailModalProps {
  document: BrainDocument | null;
  onClose: () => void;
}

const SOURCE_STYLES: Record<DocumentSource, string> = {
  drive: "bg-blue-50 text-blue-700 border-blue-200/80",
  upload: "bg-emerald-50 text-emerald-700 border-emerald-200/80",
  fixture: "bg-purple-50 text-purple-700 border-purple-200/80",
};

export default function DocumentDetailModal({
  document,
  onClose,
}: DocumentDetailModalProps) {
  useEffect(() => {
    if (!document) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [document, onClose]);

  if (!document) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="doc-detail-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6"
    >
      <button
        type="button"
        aria-label="Close document inspector"
        onClick={onClose}
        className="absolute inset-0 bg-slate-950/45 backdrop-blur-[1px]"
      />

      <div className="relative z-10 flex max-h-[88vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-4 py-4 sm:px-6">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <FileText size={17} className="shrink-0 text-[#164470]" />
              <h2
                id="doc-detail-title"
                className="truncate text-base font-semibold text-slate-900"
              >
                {document.title}
              </h2>
              <span
                className={cn(
                  "rounded-full border px-2 py-0.5 text-[11px] font-medium",
                  SOURCE_STYLES[document.source]
                )}
              >
                {document.source}
              </span>
            </div>
            <p className="mt-1 truncate text-xs text-slate-500">
              {document.path}
            </p>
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

        {/* Metadata & extracted preview */}
        <div className="space-y-5 overflow-y-auto bg-[#f8fafc] p-4 sm:p-6">
          <section className="rounded-lg border border-slate-200 bg-white p-4">
            <h3 className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
              Registry Metadata
            </h3>

            <dl className="mt-3 grid grid-cols-1 gap-x-6 gap-y-2.5 text-xs sm:grid-cols-2">
              <MetaField label="Source ID" value={document.sourceId} />
              <MetaField
                label="Drive File ID"
                value={document.driveFileId ?? "—"}
              />
              <MetaField label="Owner" value={document.ownerName} />
              <MetaField label="ACL" value={document.acl.join(", ")} />
              <MetaField label="MIME Type" value={document.mime} />
              <MetaField label="Revision" value={document.revision} />
              <MetaField
                label="Pages / Updated"
                value={`${document.pages} pages · ${document.updatedAt}`}
              />
              <MetaField label="Status" value={document.status} />
            </dl>

            <div className="mt-3 border-t border-slate-100 pt-2.5 text-xs">
              <span className="text-slate-500">Checksum (SHA-256): </span>
              <code className="break-all font-mono text-[11px] text-slate-800">
                {document.checksum}
              </code>
            </div>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
                Indexed Page Preview
              </h3>
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700">
                <ShieldCheck size={13} />
                Owner-scoped ACL
              </span>
            </div>

            <div className="space-y-3">
              {document.pageContents.map((pageItem) => (
                <div
                  key={pageItem.page}
                  className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5"
                >
                  <p className="text-xs font-semibold text-slate-700">
                    Page {pageItem.page} · {pageItem.heading}
                  </p>
                  <p className="mt-1.5 whitespace-pre-line text-xs leading-5 text-slate-600">
                    {pageItem.body}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end border-t border-slate-100 bg-white px-4 py-3 sm:px-6">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-[#164470] px-4 py-1.5 text-xs font-medium text-white transition hover:bg-[#12385d]"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

function MetaField({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0">
      <dt className="text-slate-400">{label}</dt>
      <dd className="truncate font-medium text-slate-800" title={value}>
        {value}
      </dd>
    </div>
  );
}
