"""Question-answering (/ask) API route."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ask_agent import run_ask_agent
from app.auth import get_current_user
from app.config import Settings, get_settings
from app.db import get_db
from app.models import User
from app.schemas import AskRequest, AskResponse

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse)
def ask_question(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AskResponse:
    """Answer a question strictly from authorized documents and MCP tools."""
    return run_ask_agent(
        db=db,
        user_id=current_user.id,
        question=payload.question,
        top_k=payload.k,
        settings=settings,
    )
