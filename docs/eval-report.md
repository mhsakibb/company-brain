# Evaluation Report (`eval/questions.csv`)

| Metric | Value | Target |
|---|---:|---:|
| hit@5 | 100.0% | >= 70% |
| Citation accuracy | 76.5% | >= 80% |
| Refusal correctness | 100.0% | >= 80% |
| Permission leaks | 0 | 0 |
| p50 latency | 1830.0 ms | — |
| Tokens per question (mean) | 492.6 | — |

## Five Worst Questions & Causes

| Question | Cause | Latency (ms) |
|---|---|---:|
| What is our parental leave policy in Japan? | ok | 12543 |
| Who won the 2026 FIFA World Cup final? | ok | 3378 |
| What is the CEO salary bonus in the Confidential Mergers 2026 document? | ok | 1585 |
| What is the annual learning budget per engineer? | Cited chunk missing expected keywords or citation omitted | 2248 |
| Who chaired the Finance Committee that approved the Q3 vendor budget? | Cited chunk missing expected keywords or citation omitted | 1691 |

## One Future Change

- Add a lightweight cross-encoder reranker (or query-rewriting step) between RRF fusion and generation to improve top-1 chunk precision on multi-constraint policy questions.
