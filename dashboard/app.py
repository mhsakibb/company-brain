"""One-page Streamlit operations & evaluation dashboard reading PostgreSQL."""

from __future__ import annotations

import os

import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(
    page_title="Company Brain · Operations",
    page_icon="CB",
    layout="wide",
)

st.title("Company Brain — Operations & Evaluation")
st.caption("Live telemetry read directly from PostgreSQL `query_logs`.")

raw_db_url = os.environ.get(
    "DATABASE_URL",
    "postgresql://brain:brain_dev_password@postgres:5432/company_brain",
)
psycopg_url = raw_db_url.replace("postgresql+psycopg2://", "postgresql://")


@st.cache_data(ttl=10)
def load_query_logs(db_url: str) -> pd.DataFrame:
    with psycopg2.connect(db_url) as conn:
        return pd.read_sql(
            """
            SELECT
                created_at,
                trace_id,
                question,
                COALESCE(top_document, '—') AS top_document,
                citation_count,
                missing_citation,
                retrieval_count,
                latency_ms,
                tokens,
                provider,
                model,
                error_code
            FROM query_logs
            ORDER BY created_at DESC
            LIMIT 50
            """,
            conn,
        )


try:
    df = load_query_logs(psycopg_url)
except Exception as exc:
    st.error(f"Unable to connect to PostgreSQL: {exc}")
    st.stop()

if df.empty:
    st.info("No questions logged yet. Ask a question in the app to see live metrics.")
    st.stop()

p50_ms = float(df["latency_ms"].median())
avg_tokens = int(df["tokens"].mean())
total_retrievals = int(df["retrieval_count"].sum())
missing_citations = int(df["missing_citation"].sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("p50 Latency", f"{p50_ms / 1000:.2f} s")
c2.metric("Mean Tokens / Question", f"{avg_tokens:,}")
c3.metric("Total Chunks Retrieved", f"{total_retrievals:,}")
c4.metric("Missing-Citation Count", f"{missing_citations}")

st.subheader("API & 429 Counts by Provider")
provider_summary = (
    df.groupby("provider", as_index=False)
    .agg(
        requests=("trace_id", "count"),
        errors_429=("error_code", lambda s: int((s == 429).sum())),
        avg_latency_ms=("latency_ms", lambda s: round(float(s.mean()), 1)),
    )
)
st.dataframe(provider_summary, use_container_width=True, hide_index=True)

st.subheader("Last 50 Questions")
st.dataframe(
    df[
        [
            "created_at",
            "question",
            "top_document",
            "citation_count",
            "retrieval_count",
            "latency_ms",
            "tokens",
            "provider",
            "error_code",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)
