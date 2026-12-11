"""Operations metrics (/ops/metrics) reading live PostgreSQL query_logs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import QueryLog, User
from app.schemas import OpsMetricsResponse, OpsQuestionLog

router = APIRouter(prefix="/ops", tags=["ops"])


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return round(ordered[mid], 2)
    return round((ordered[mid - 1] + ordered[mid]) / 2.0, 2)


@router.get("/metrics", response_model=OpsMetricsResponse)
def get_ops_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpsMetricsResponse:
    """Return last 50 query logs and computed retrieval/latency metrics."""
    logs = (
        db.execute(
            select(QueryLog)
            .where(QueryLog.user_id == current_user.id)
            .order_by(QueryLog.created_at.desc())
            .limit(50)
        )
        .scalars()
        .all()
    )

    if not logs:
        return OpsMetricsResponse(
            hit_at_5_pct=0,
            citation_accuracy_pct=0,
            refusals_correct=0,
            refusals_total=0,
            p50_latency_sec=0.0,
            total_sampled=0,
            errors_429_count=0,
            recent_questions=[],
        )

    answerable_or_retrieved = [row for row in logs if row.retrieval_count > 0]
    refusals = [row for row in logs if row.retrieval_count == 0]

    hits = sum(1 for row in answerable_or_retrieved if row.citation_count > 0)
    hit_pct = (
        round((hits / len(answerable_or_retrieved)) * 100)
        if answerable_or_retrieved
        else 0
    )

    non_missing = sum(
        1 for row in answerable_or_retrieved if not row.missing_citation
    )
    cit_acc = (
        round((non_missing / len(answerable_or_retrieved)) * 100)
        if answerable_or_retrieved
        else 0
    )

    refusals_correct = sum(1 for row in refusals if row.citation_count == 0)
    p50_sec = _median([row.latency_ms / 1000.0 for row in logs])
    errors_429 = sum(1 for row in logs if row.error_code == 429)

    recent = [
        OpsQuestionLog(
            id=row.id,
            time=row.created_at.strftime("%H:%M"),
            question=row.question,
            top_document=row.top_document or "—",
            citations_count=row.citation_count,
            latency_sec=round(row.latency_ms / 1000.0, 2),
            tokens=row.tokens,
            provider=row.provider,
            error_code=row.error_code,
        )
        for row in logs[:20]
    ]

    return OpsMetricsResponse(
        hit_at_5_pct=hit_pct,
        citation_accuracy_pct=cit_acc,
        refusals_correct=refusals_correct,
        refusals_total=len(refusals),
        p50_latency_sec=p50_sec,
        total_sampled=len(logs),
        errors_429_count=errors_429,
        recent_questions=recent,
    )
