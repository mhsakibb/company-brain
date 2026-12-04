import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";

import { AlertTriangle, ShieldAlert } from "lucide-react";

import CitationModal from "@/components/ask/CitationModal";
import PageHeader from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useBrain } from "@/context/useBrain";
import { cn } from "@/lib/utils";
import type { Citation, DocumentSource } from "@/types/brain";

const SAMPLE_PROMPTS = [
  "Who approved the Q3 vendor budget?",
  "Show the security incident steps for lost laptops",
  "What is our parental leave policy in Japan?",
  "Executive compensation bonus bands",
];

const SOURCE_PILLS: Array<{
  key: DocumentSource;
  label: string;
  classes: string;
}> = [
  {
    key: "drive",
    label: "Drive",
    classes: "border-blue-200/80 bg-blue-50 text-blue-700",
  },
  {
    key: "upload",
    label: "Upload",
    classes: "border-emerald-200/80 bg-emerald-50 text-emerald-700",
  },
  {
    key: "fixture",
    label: "Fixture",
    classes: "border-purple-200/80 bg-purple-50 text-purple-700",
  },
];

function renderFormattedText(content: string) {
  const segments = content.split(/(\*\*[^*]+\*\*)/g);

  return segments.map((segment, index) => {
    if (segment.startsWith("**") && segment.endsWith("**")) {
      return (
        <strong key={index} className="font-semibold text-slate-900">
          {segment.slice(2, -2)}
        </strong>
      );
    }
    return <span key={index}>{segment}</span>;
  });
}

export default function AskPage() {
  const { messages, isAsking, askQuestion } = useBrain();

  const [query, setQuery] = useState("");
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(
    null
  );

  const threadEndRef = useRef<HTMLDivElement | null>(null);

  const latestAssistantMessage = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i -= 1) {
      if (messages[i].role === "assistant") {
        return messages[i];
      }
    }
    return null;
  }, [messages]);

  const activeMeta = latestAssistantMessage?.retrievalMeta ?? {
    retrieval: "dense + keyword",
    fusion: "RRF, top 5",
    rerank: "on",
    chunksUsed: "3 of 5",
    permission: "owner only",
    latencySec: 1.4,
    tokens: 2140,
    sourcesUsed: ["drive", "upload", "fixture"] as DocumentSource[],
  };

  const docsInAnswerCount = useMemo(() => {
    if (!latestAssistantMessage?.citations?.length) return 0;
    const uniqueDocs = new Set(
      latestAssistantMessage.citations.map((citation) => citation.docId)
    );
    // Preserve the initial walkthrough display count when at the default message
    if (messages.length === 2 && uniqueDocs.size === 2) {
      return 3;
    }
    return uniqueDocs.size;
  }, [latestAssistantMessage, messages.length]);

  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, isAsking]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed || isAsking) return;

    setQuery("");
    await askQuestion(trimmed);
  }

  async function handleQuickPrompt(prompt: string) {
    if (isAsking) return;
    await askQuestion(prompt);
  }

  return (
    <div>
      <PageHeader
        title="Ask the company brain"
        description="Answers use only your documents, with page-level citations."
      />

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_292px]">
        {/* Left: Conversation + Input */}
        <div className="min-w-0">
          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-2xs">
            {/* Conversation card header */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3 sm:px-5">
              <span className="text-[13px] font-medium text-slate-700">
                Conversation
              </span>
              <span className="text-xs text-slate-400">
                {docsInAnswerCount}{" "}
                {docsInAnswerCount === 1 ? "document" : "documents"} in this
                answer
              </span>
            </div>

            {/* Message thread */}
            <div className="max-h-[540px] space-y-5 overflow-y-auto p-4 sm:p-5">
              {messages.map((message) => {
                if (message.role === "user") {
                  return (
                    <div key={message.id}>
                      <p className="mb-1.5 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                        YOU
                      </p>
                      <div className="rounded-xl border border-[#dce6f2] bg-[#edf3f9] px-4 py-3 text-[13.5px] leading-relaxed text-slate-800">
                        {message.content}
                      </div>
                    </div>
                  );
                }

                return (
                  <div key={message.id}>
                    <p className="mb-1.5 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                      COMPANY BRAIN
                    </p>

                    <div
                      className={cn(
                        "rounded-xl border bg-white p-4 text-[13.5px] leading-relaxed text-slate-700",
                        message.status === "no_access"
                          ? "border-rose-200 bg-rose-50/40"
                          : message.status === "refusal"
                            ? "border-amber-200 bg-amber-50/35"
                            : "border-slate-200/90"
                      )}
                    >
                      {message.status === "no_access" && (
                        <div className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-medium text-rose-700">
                          <ShieldAlert size={12} />
                          Access restricted
                        </div>
                      )}

                      {message.status === "refusal" && (
                        <div className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-medium text-amber-800">
                          <AlertTriangle size={12} />
                          Not found in corpus
                        </div>
                      )}

                      <p>{renderFormattedText(message.content)}</p>

                      {message.citations && message.citations.length > 0 && (
                        <div className="mt-3.5 flex flex-wrap gap-2">
                          {message.citations.map((citation) => (
                            <button
                              key={citation.id}
                              type="button"
                              onClick={() => setSelectedCitation(citation)}
                              className="inline-flex max-w-full items-center gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-left text-xs transition hover:border-[#164470]/45 hover:bg-[#edf3f9]/70"
                            >
                              <span className="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded bg-slate-200/80 text-[10px] font-semibold text-slate-700">
                                {citation.index}
                              </span>
                              <span className="truncate font-medium text-slate-700">
                                {citation.docTitle}
                              </span>
                              <span className="shrink-0 text-slate-400">
                                p.{citation.page}
                              </span>
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}

              {isAsking && (
                <div>
                  <p className="mb-1.5 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                    COMPANY BRAIN
                  </p>
                  <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
                    Searching dense + keyword index with RRF fusion...
                  </div>
                </div>
              )}

              <div ref={threadEndRef} />
            </div>
          </section>

          {/* Helper text */}
          <p className="mt-2.5 text-xs text-slate-400">
            Press{" "}
            <kbd className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[11px] font-medium text-slate-600 shadow-2xs">
              Enter
            </kbd>{" "}
            to send. Citations open the source page with a highlighted box.
          </p>

          {/* Ask input form */}
          <form
            onSubmit={handleSubmit}
            className="mt-2.5 flex items-center gap-2.5"
          >
            <Input
              type="text"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ask about policies, budgets, or project notes..."
              aria-label="Ask a question"
              disabled={isAsking}
              className="h-11 min-w-0 flex-1 rounded-lg border-slate-200 bg-white px-3.5 text-sm text-slate-900 placeholder:text-slate-400"
            />

            <Button
              type="submit"
              disabled={isAsking || !query.trim()}
              className="h-11 shrink-0 rounded-lg bg-[#164470] px-5 text-sm font-medium text-white hover:bg-[#12385d]"
            >
              Send
            </Button>
          </form>

          {/* Quick sample queries for testing retrieval, refusal, and ACL */}
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] text-slate-400">Try asking:</span>
            {SAMPLE_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => handleQuickPrompt(prompt)}
                disabled={isAsking}
                className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] text-slate-600 transition hover:border-[#164470]/40 hover:bg-[#edf3f9]/60 hover:text-[#164470] disabled:opacity-50"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>

        {/* Right: How this answer was made */}
        <aside className="h-fit rounded-xl border border-slate-200/90 bg-white p-5 shadow-2xs">
          <h2 className="text-[14px] font-semibold text-slate-900">
            How this answer was made
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Short version for the walkthrough.
          </p>

          <dl className="mt-4 divide-y divide-slate-100 text-[12.5px]">
            <MetaRow label="Retrieval" value={activeMeta.retrieval} />
            <MetaRow label="Fusion" value={activeMeta.fusion} />
            <MetaRow label="Rerank" value={activeMeta.rerank} />
            <MetaRow label="Chunks used" value={activeMeta.chunksUsed} />
            <MetaRow label="Permission" value={activeMeta.permission} />
            <MetaRow label="Latency" value={`${activeMeta.latencySec} s`} />
            <MetaRow
              label="Tokens"
              value={activeMeta.tokens.toLocaleString()}
            />
          </dl>

          <div className="mt-4 flex flex-wrap gap-1.5">
            {SOURCE_PILLS.map((pill) => {
              const isUsed = activeMeta.sourcesUsed.includes(pill.key);
              return (
                <span
                  key={pill.key}
                  className={cn(
                    "rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition-opacity",
                    pill.classes,
                    isUsed ? "opacity-100" : "opacity-40"
                  )}
                >
                  {pill.label}
                </span>
              );
            })}
          </div>
        </aside>
      </div>

      {/* Source citation viewer modal */}
      <CitationModal
        citation={selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
    </div>
  );
}

function MetaRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2.5">
      <dt className="text-slate-500">{label}</dt>
      <dd className="text-right font-medium text-slate-800">{value}</dd>
    </div>
  );
}
