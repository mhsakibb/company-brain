import { useMemo, useState } from "react";

import { Search } from "lucide-react";

import DocumentDetailModal from "@/components/documents/DocumentDetailModal";
import PageHeader from "@/components/layout/PageHeader";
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

export default function DocumentsPage() {
  const { visibleDocuments } = useBrain();

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<DocumentStatus | "all">(
    "all"
  );
  const [selectedDoc, setSelectedDoc] = useState<BrainDocument | null>(null);

  const readyCount = useMemo(
    () => visibleDocuments.filter((doc) => doc.status === "ready").length,
    [visibleDocuments]
  );

  const processingCount = useMemo(
    () => visibleDocuments.filter((doc) => doc.status === "processing").length,
    [visibleDocuments]
  );

  const filteredDocuments = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return visibleDocuments.filter((doc) => {
      if (statusFilter !== "all" && doc.status !== statusFilter) {
        return false;
      }

      if (!query) return true;

      return (
        doc.title.toLowerCase().includes(query) ||
        doc.ownerName.toLowerCase().includes(query) ||
        doc.typeLabel.toLowerCase().includes(query) ||
        doc.source.toLowerCase().includes(query)
      );
    });
  }, [visibleDocuments, searchQuery, statusFilter]);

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
        {/* Top toolbar */}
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
              {filteredDocuments.map((doc) => (
                <tr
                  key={doc.id}
                  onClick={() => setSelectedDoc(doc)}
                  className="cursor-pointer transition-colors hover:bg-slate-50/80"
                >
                  <td className="px-5 py-3.5 font-medium text-slate-800">
                    {doc.title}
                  </td>
                  <td className="px-4 py-3.5 text-slate-600">
                    {doc.typeLabel}
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-slate-600">
                    {doc.pages}
                  </td>
                  <td className="px-4 py-3.5 text-slate-600">
                    {doc.ownerName}
                  </td>
                  <td className="px-4 py-3.5">
                    <span
                      className={cn(
                        "inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-medium",
                        SOURCE_PILL_STYLES[doc.source]
                      )}
                    >
                      {doc.source}
                    </span>
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-slate-500">
                    {doc.updatedAt}
                  </td>
                  <td className="px-5 py-3.5">
                    <span
                      className={cn(
                        "inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-medium",
                        STATUS_PILL_STYLES[doc.status]
                      )}
                    >
                      {doc.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Mobile stacked list (375px - 639px) */}
        <div className="divide-y divide-slate-100 sm:hidden">
          {filteredDocuments.map((doc) => (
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
                    STATUS_PILL_STYLES[doc.status]
                  )}
                >
                  {doc.status}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                <span>{doc.typeLabel}</span>
                <span>·</span>
                <span>{doc.pages} pages</span>
                <span>·</span>
                <span>{doc.ownerName}</span>
              </div>

              <div className="flex items-center justify-between text-xs">
                <span
                  className={cn(
                    "inline-flex rounded-full px-2 py-0.5 text-[11px] font-medium",
                    SOURCE_PILL_STYLES[doc.source]
                  )}
                >
                  {doc.source}
                </span>
                <span className="tabular-nums text-slate-400">
                  {doc.updatedAt}
                </span>
              </div>
            </button>
          ))}
        </div>

        {/* Empty filter state */}
        {filteredDocuments.length === 0 && (
          <div className="px-6 py-10 text-center">
            <p className="text-sm font-medium text-slate-700">
              No matching documents found
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Try adjusting your search query or status filter.
            </p>
            {(searchQuery || statusFilter !== "all") && (
              <button
                type="button"
                onClick={() => {
                  setSearchQuery("");
                  setStatusFilter("all");
                }}
                className="mt-3 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Clear filters
              </button>
            )}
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
