import { useNavigate } from "react-router";

import PageHeader from "@/components/layout/PageHeader";
import { useBrain } from "@/context/useBrain";
import { cn } from "@/lib/utils";

export default function OperationsPage() {
  const navigate = useNavigate();
  const { opsMetrics } = useBrain();

  return (
    <div>
      <PageHeader
        title="Operations"
        description="Retrieval quality, latency, and provider health."
      />

      {/* 4 KPI cards */}
      <section
        aria-label="Key operations metrics"
        className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        <KpiCard
          label="HIT@5"
          value={`${opsMetrics.hit_at_5_pct}%`}
          subtitle="target 70%"
          tone={opsMetrics.hit_at_5_pct >= 70 ? "good" : "warn"}
        />
        <KpiCard
          label="CITATION ACCURACY"
          value={`${opsMetrics.citation_accuracy_pct}%`}
          subtitle="target 80%"
          tone={opsMetrics.citation_accuracy_pct >= 80 ? "good" : "warn"}
        />
        <KpiCard
          label="REFUSALS CORRECT"
          value={`${opsMetrics.refusals_correct}/${opsMetrics.refusals_total}`}
          subtitle={
            opsMetrics.refusals_correct === opsMetrics.refusals_total
              ? "no false refusals"
              : "review refusal cases"
          }
          tone={
            opsMetrics.refusals_correct === opsMetrics.refusals_total
              ? "good"
              : "warn"
          }
        />
        <KpiCard
          label="P50 LATENCY"
          value={`${opsMetrics.p50_latency_sec.toFixed(1)} s`}
          subtitle={`${opsMetrics.total_sampled} questions sampled`}
          tone="neutral"
        />
      </section>

      {/* Recent questions table */}
      <section className="mt-5 overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3.5 sm:px-5">
          <h2 className="text-[13.5px] font-semibold text-slate-900">
            Recent questions
          </h2>

          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
            429 errors: {opsMetrics.errors_429_count}
          </span>
        </div>

        {/* Desktop & Tablet Table */}
        <div className="hidden overflow-x-auto sm:block">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-slate-100 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                <th className="px-5 py-3">TIME</th>
                <th className="px-4 py-3">QUESTION</th>
                <th className="px-4 py-3">TOP DOCUMENT</th>
                <th className="px-4 py-3">CITATIONS</th>
                <th className="px-4 py-3">LATENCY</th>
                <th className="px-5 py-3">TOKENS</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100 text-[13px]">
              {opsMetrics.recent_questions.map((entry) => (
                <tr
                  key={entry.id}
                  onClick={() => navigate("/app/ask")}
                  className="cursor-pointer transition-colors hover:bg-slate-50/80"
                >
                  <td className="px-5 py-3.5 tabular-nums text-slate-500">
                    {entry.time}
                  </td>
                  <td className="px-4 py-3.5 font-medium text-slate-800">
                    {entry.question}
                  </td>
                  <td className="px-4 py-3.5 text-slate-600">
                    {entry.top_document}
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-slate-600">
                    {entry.citations_count}
                  </td>
                  <td className="px-4 py-3.5 tabular-nums text-slate-600">
                    {entry.latency_sec.toFixed(2)} s
                  </td>
                  <td className="px-5 py-3.5 tabular-nums text-slate-600">
                    {entry.tokens.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Mobile stacked list (375px - 639px) */}
        <div className="divide-y divide-slate-100 sm:hidden">
          {opsMetrics.recent_questions.map((entry) => (
            <button
              key={entry.id}
              type="button"
              onClick={() => navigate("/app/ask")}
              className="flex w-full flex-col gap-1.5 px-4 py-3.5 text-left transition hover:bg-slate-50"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="text-[13px] font-medium text-slate-900">
                  {entry.question}
                </span>
                <span className="shrink-0 tabular-nums text-xs text-slate-400">
                  {entry.time}
                </span>
              </div>

              <p className="text-xs text-slate-600">
                Top doc: {entry.top_document}
              </p>

              <div className="flex flex-wrap items-center gap-3 text-[11px] tabular-nums text-slate-500">
                <span>{entry.citations_count} citations</span>
                <span>·</span>
                <span>{entry.latency_sec.toFixed(2)} s</span>
                <span>·</span>
                <span>{entry.tokens.toLocaleString()} tokens</span>
              </div>
            </button>
          ))}
        </div>

        {opsMetrics.recent_questions.length === 0 && (
          <div className="px-6 py-10 text-center text-xs text-slate-500">
            No questions recorded yet. Ask a question in the Ask tab to populate
            operations metrics.
          </div>
        )}
      </section>
    </div>
  );
}

function KpiCard({
  label,
  value,
  subtitle,
  tone,
}: {
  label: string;
  value: string;
  subtitle: string;
  tone: "good" | "warn" | "neutral";
}) {
  return (
    <div className="rounded-xl border border-slate-200/90 bg-white p-4 shadow-2xs sm:p-5">
      <p className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
        {label}
      </p>
      <p
        className={cn(
          "mt-2 text-[26px] leading-none font-bold tracking-tight tabular-nums",
          tone === "good"
            ? "text-[#15803d]"
            : tone === "warn"
              ? "text-amber-600"
              : "text-slate-900"
        )}
      >
        {value}
      </p>
      <p className="mt-2 text-xs text-slate-400">{subtitle}</p>
    </div>
  );
}
