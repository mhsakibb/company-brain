import { useRef, useState, type ChangeEvent, type DragEvent } from "react";

import {
  AlertCircle,
  CheckCircle2,
  CopyCheck,
  FileUp,
  Loader2,
} from "lucide-react";
import { Link } from "react-router";

import PageHeader from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { useBrain } from "@/context/useBrain";
import type { UploadAttemptResult } from "@/lib/uploadPipeline";
import { cn } from "@/lib/utils";

const ACCEPTED_TYPES =
  ".pdf,.docx,.pptx,.xlsx,.csv,.txt,.md,.html,.png,.jpg,.jpeg,.webp";

export default function UploadPage() {
  const { uploadFiles, uploadHistory, isUploading, clearUploadHistory } =
    useBrain();

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  function handleOpenFilePicker() {
    fileInputRef.current?.click();
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    if (!event.target.files?.length) return;
    await uploadFiles(event.target.files);
    event.target.value = "";
  }

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
  }

  async function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
    if (!event.dataTransfer.files?.length) return;
    await uploadFiles(event.dataTransfer.files);
  }

  return (
    <div>
      <PageHeader
        title="Upload a document"
        description="Same pipeline as Drive: extract, chunk, deduplicate, index."
      />

      {/* Main upload card matching demo layout */}
      <section className="rounded-xl border border-slate-200/90 bg-white p-4 shadow-2xs sm:p-6">
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={cn(
            "rounded-xl border-2 border-dashed px-4 py-12 text-center transition-colors sm:px-8 sm:py-14",
            isDragging
              ? "border-[#164470] bg-[#edf3f9]/60"
              : "border-slate-300 bg-slate-50/40"
          )}
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept={ACCEPTED_TYPES}
            onChange={handleFileChange}
            className="hidden"
          />

          <h2 className="text-[15px] font-semibold text-slate-900">
            Upload a document
          </h2>

          <p className="mx-auto mt-1.5 max-w-lg text-[13px] leading-relaxed text-slate-500">
            PDF, DOCX, PPTX, XLSX, CSV, or an image. Docling extracts the text,
            tables, and page data.
          </p>

          <Button
            type="button"
            disabled={isUploading}
            onClick={handleOpenFilePicker}
            className="mt-5 h-10 rounded-lg bg-[#164470] px-5 text-sm font-medium text-white hover:bg-[#12385d]"
          >
            {isUploading ? (
              <>
                <Loader2 size={15} className="mr-1.5 animate-spin" />
                Processing...
              </>
            ) : (
              "Choose files"
            )}
          </Button>
        </div>

        <p className="mt-4 text-xs text-slate-500">
          Uploads go through the same checksum test as Drive files. A file that
          is already indexed does not make a duplicate.
        </p>
      </section>

      {/* Live ingestion & deduplication feedback */}
      {uploadHistory.length > 0 && (
        <section className="mt-5 overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-2xs">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3.5 sm:px-5">
            <div className="flex items-center gap-2">
              <FileUp size={15} className="text-[#164470]" />
              <h3 className="text-[13px] font-semibold text-slate-800">
                Recent ingestion activity
              </h3>
            </div>

            <div className="flex items-center gap-3 text-xs">
              <Link
                to="/app/documents"
                className="font-medium text-[#164470] hover:underline"
              >
                View in Documents
              </Link>
              <Link
                to="/app/ask"
                className="font-medium text-[#164470] hover:underline"
              >
                Ask a question
              </Link>
              <button
                type="button"
                onClick={clearUploadHistory}
                className="text-slate-400 transition hover:text-slate-600"
              >
                Clear
              </button>
            </div>
          </div>

          <ul className="divide-y divide-slate-100">
            {uploadHistory.map((item) => (
              <UploadActivityRow key={item.id} item={item} />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function UploadActivityRow({ item }: { item: UploadAttemptResult }) {
  const badge = getOutcomeBadge(item.outcome);

  return (
    <li className="flex flex-col gap-2 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate text-[13px] font-medium text-slate-800">
            {item.fileName}
          </span>
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
            {item.typeLabel} · {item.sizeLabel}
          </span>
        </div>

        <p className="mt-1 text-xs text-slate-500">{item.message}</p>

        {item.checksum !== "—" && (
          <p className="mt-0.5 font-mono text-[11px] text-slate-400">
            checksum: {item.checksum.slice(0, 12)}...
          </p>
        )}
      </div>

      <span
        className={cn(
          "inline-flex w-fit shrink-0 items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium",
          badge.classes
        )}
      >
        {badge.icon}
        {badge.label}
      </span>
    </li>
  );
}

function getOutcomeBadge(outcome: UploadAttemptResult["outcome"]) {
  switch (outcome) {
    case "processing":
      return {
        label: "Processing",
        classes: "bg-slate-100 text-slate-700",
        icon: <Loader2 size={12} className="animate-spin" />,
      };
    case "indexed":
      return {
        label: "Indexed",
        classes: "bg-emerald-50 text-emerald-700",
        icon: <CheckCircle2 size={12} />,
      };
    case "duplicate":
      return {
        label: "Duplicate skipped",
        classes: "bg-amber-50 text-amber-800",
        icon: <CopyCheck size={12} />,
      };
    case "unsupported":
      return {
        label: "Unsupported",
        classes: "bg-rose-50 text-rose-700",
        icon: <AlertCircle size={12} />,
      };
  }
}
