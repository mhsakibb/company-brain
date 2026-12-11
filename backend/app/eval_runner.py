"""Evaluation runner for eval/questions.csv generating docs/eval-report.md."""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select

from app.ask_agent import run_ask_agent
from app.auth import hash_password
from app.config import get_settings
from app.db import get_session_factory, init_db
from app.models import Document, User
from app.retrieval import hybrid_search
from app.sync_service import run_sync


@dataclass
class EvalRowResult:
    """Evaluation outcome for a single question row."""

    question: str
    should_refuse: bool
    hit_at_5: bool
    citation_accurate: bool
    refusal_correct: bool
    latency_ms: int
    tokens: int
    cause: str


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _ensure_eval_users(db) -> tuple[User, User]:
    eval_a = db.execute(
        select(User).where(User.email == "eval_runner@northwind.example")
    ).scalar_one_or_none()
    if not eval_a:
        eval_a = User(
            email="eval_runner@northwind.example",
            name="Eval Runner",
            password_hash=hash_password("eval-pass-123"),
            auth_provider="local",
            role="user",
        )
        db.add(eval_a)

    eval_b = db.execute(
        select(User).where(User.email == "eval_other@northwind.example")
    ).scalar_one_or_none()
    if not eval_b:
        eval_b = User(
            email="eval_other@northwind.example",
            name="Eval Isolated User",
            password_hash=hash_password("eval-pass-123"),
            auth_provider="local",
            role="user",
        )
        db.add(eval_b)

    db.commit()
    db.refresh(eval_a)
    db.refresh(eval_b)
    return eval_a, eval_b


def run_evaluation(
    csv_path: Path = Path("/app/eval/questions.csv"),
    report_path: Path = Path("/app/docs/eval-report.md"),
) -> int:
    """Run all 20 evaluation questions and write docs/eval-report.md."""
    if not csv_path.exists():
        csv_path = Path(__file__).resolve().parent.parent.parent / "eval/questions.csv"
    if not report_path.parent.exists():
        report_path = (
            Path(__file__).resolve().parent.parent.parent / "docs/eval-report.md"
        )

    settings = get_settings()
    init_db()
    session_factory = get_session_factory(settings.database_url)

    with session_factory() as db:
        user_a, user_b = _ensure_eval_users(db)

        doc_count = (
            db.execute(select(Document).where(Document.owner_id == user_a.id))
            .scalars()
            .all()
        )
        if len(doc_count) < 20:
            print("[eval] Syncing local fixture corpus for eval user...")
            run_sync(db=db, user=user_a, settings=settings, source="fixture")

        rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8")))
        results: list[EvalRowResult] = []

        for idx, row in enumerate(rows, start=1):
            question = row["question"].strip()
            expected_docs = [
                d.strip().lower()
                for d in row["expected_doc_ids"].split(";")
                if d.strip()
            ]
            expected_keywords = [
                k.strip().lower()
                for k in row["expected_answer_keywords"].split(";")
                if k.strip()
            ]
            should_refuse = row["should_refuse"].strip().lower() == "y"

            candidates = hybrid_search(
                db=db,
                query=question,
                user_id=user_a.id,
                top_k=5,
                settings=settings,
            )
            retrieved_titles = [c.doc_title.lower() for c in candidates]
            hit_at_5 = (
                any(
                    exp in title
                    for exp in expected_docs
                    for title in retrieved_titles
                )
                if not should_refuse
                else False
            )

            ask_res = run_ask_agent(
                db=db,
                user_id=user_a.id,
                question=question,
                top_k=5,
                settings=settings,
            )

            cited_text = " ".join(c.snippet.lower() for c in ask_res.citations)
            keyword_hits = sum(1 for kw in expected_keywords if kw in cited_text)
            citation_acc = (
                keyword_hits >= min(2, len(expected_keywords))
                if (not should_refuse and ask_res.citations)
                else False
            )

            refusal_ok = (
                ask_res.status == "refusal"
                if should_refuse
                else ask_res.status == "grounded"
            )

            cause = "ok"
            if should_refuse and not refusal_ok:
                cause = "Answered instead of refusing unanswerable query"
            elif not should_refuse and not hit_at_5:
                cause = "Expected document missing from top-5 retrieved chunks"
            elif not should_refuse and not citation_acc:
                cause = "Cited chunk missing expected keywords or citation omitted"

            results.append(
                EvalRowResult(
                    question=question,
                    should_refuse=should_refuse,
                    hit_at_5=hit_at_5,
                    citation_accurate=citation_acc,
                    refusal_correct=refusal_ok,
                    latency_ms=ask_res.retrieval_meta.latency_ms,
                    tokens=ask_res.retrieval_meta.tokens,
                    cause=cause,
                )
            )
            print(
                f"[eval {idx:02d}/{len(rows)}] "
                f"hit@5={hit_at_5} cit={citation_acc} ref={refusal_ok} "
                f"lat={ask_res.retrieval_meta.latency_ms}ms"
            )
            time.sleep(0.4)

        # Verify zero permission leaks across users
        leak_check = run_ask_agent(
            db=db,
            user_id=user_b.id,
            question="What is the reimbursement limit for international travel?",
            top_k=5,
            settings=settings,
        )
        permission_leaks = 0 if leak_check.status == "no_access" else 1

    answerable = [r for r in results if not r.should_refuse]
    hit_rate = round(
        sum(1 for r in answerable if r.hit_at_5) / max(1, len(answerable)) * 100, 1
    )
    cit_rate = round(
        sum(1 for r in answerable if r.citation_accurate)
        / max(1, len(answerable))
        * 100,
        1,
    )
    refusal_rate = round(
        sum(1 for r in results if r.refusal_correct) / max(1, len(results)) * 100, 1
    )
    p50_ms = round(_median([float(r.latency_ms) for r in results]), 1)
    mean_tokens = round(sum(r.tokens for r in results) / max(1, len(results)), 1)

    worst = sorted(
        results,
        key=lambda r: (
            int(r.refusal_correct),
            int(r.citation_accurate),
            int(r.hit_at_5),
            -r.latency_ms,
        ),
    )[:5]

    report_lines = [
        "# Evaluation Report (`eval/questions.csv`)",
        "",
        "| Metric | Value | Target |",
        "|---|---:|---:|",
        f"| hit@5 | {hit_rate}% | >= 70% |",
        f"| Citation accuracy | {cit_rate}% | >= 80% |",
        f"| Refusal correctness | {refusal_rate}% | >= 80% |",
        f"| Permission leaks | {permission_leaks} | 0 |",
        f"| p50 latency | {p50_ms} ms | — |",
        f"| Tokens per question (mean) | {mean_tokens} | — |",
        "",
        "## Five Worst Questions & Causes",
        "",
        "| Question | Cause | Latency (ms) |",
        "|---|---|---:|",
    ]
    for w in worst:
        report_lines.append(f"| {w.question} | {w.cause} | {w.latency_ms} |")

    report_lines.extend(
        [
            "",
            "## One Future Change",
            "",
            "- Add a lightweight cross-encoder reranker (or query-rewriting step) "
            "between RRF fusion and generation to improve top-1 chunk precision on "
            "multi-constraint policy questions.",
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"[eval] Report written to {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_evaluation())
