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
  "What is the reimbursement limit for international travel?",
  "Who approved the Q3 vendor budget?",
  "Show the security incident steps for lost laptops",
  "What is our parental leave policy in Japan?",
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
  const { messages, documents, isAsking, askQuestion, syncSource, isSyncing } =
    useBrain();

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
    chunks_used: "0 of 0",
    permission: "owner only",
    latency_ms: 0,
    tokens: 0,
    model: "—",
    provider: "—",
    sources_used: [],
    mcp_calls: [],
  };

  const docsInAnswerCount = useMemo(() => {
    if (!latestAssistantMessage?.citations?.length) return 0;
    return new Set(latestAssistantMessage.citations.map((c) => c.doc_id)).size;
  }, [latestAssistantMessage]);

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

            <div className="max-h-[540px] space-y-5 overflow-y-auto p-4 sm:p-5">
              {messages.length === 0 && !isAsking && (
                <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/50 p-6 text-center">
                  <p className="text-sm font-medium text-slate-700">
                    Ask a question across your indexed documents
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {documents.length === 0
                      ? "No documents indexed yet. Sync the corpus or upload a file first."
                      : `${documents.length} documents are ready in your workspace index.`}
                  </p>
                  {documents.length === 0 && (
                    <Button
                      type="button"
                      disabled={isSyncing}
                      onClick={() => void syncSource("fixture")}
                      className="mt-3 h-8 rounded-lg bg-[#164470] px-3 text-xs text-white hover:bg-[#12385d]"
                    >
                      {isSyncing ? "Syncing corpus..." : "Sync corpus now"}
                    </Button>
                  )}
                </div>
              )}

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
                              key={`${citation.chunk_id}-${citation.index}`}
                              type="button"
                              onClick={() => setSelectedCitation(citation)}
                              className="inline-flex max-w-full items-center gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-left text-xs transition hover:border-[#164470]/45 hover:bg-[#edf3f9]/70"
                            >
                              <span className="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded bg-slate-200/80 text-[10px] font-semibold text-slate-700">
                                {citation.index}
                              </span>
                              <span className="truncate font-medium text-slate-700">
                                {citation.doc_title}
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
                    Running hybrid Qdrant + PostgreSQL FTS retrieval and verifying
                    citations...
                  </div>
                </div>
              )}

              <div ref={threadEndRef} />
            </div>
          </section>

          <p className="mt-2.5 text-xs text-slate-400">
            Press{" "}
            <kbd className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[11px] font-medium text-slate-600 shadow-2xs">
              Enter
            </kbd>{" "}
            to send. Citations open the source page with a highlighted box.
          </p>

          <form
            onSubmit={(e) => void handleSubmit(e)}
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

          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] text-slate-400">Try asking:</span>
            {SAMPLE_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void handleQuickPrompt(prompt)}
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
            Live LangGraph + RRF retrieval trace.
          </p>

          <dl className="mt-4 divide-y divide-slate-100 text-[12.5px]">
            <MetaRow label="Retrieval" value={activeMeta.retrieval} />
            <MetaRow label="Fusion" value={activeMeta.fusion} />
            <MetaRow label="Provider" value={activeMeta.provider} />
            <MetaRow label="Chunks used" value={activeMeta.chunks_used} />
            <MetaRow label="Permission" value={activeMeta.permission} />
            <MetaRow
              label="Latency"
              value={`${(activeMeta.latency_ms / 1000).toFixed(2)} s`}
            />
            <MetaRow
              label="Tokens"
              value={activeMeta.tokens.toLocaleString()}
            />
          </dl>

          <div className="mt-4 flex flex-wrap gap-1.5">
            {SOURCE_PILLS.map((pill) => {
              const isUsed = activeMeta.sources_used.includes(pill.key);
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
