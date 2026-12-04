"""Unit tests for Step 2: bcrypt auth, sessions, Google OAuth, and user ACLs."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi import HTTPException, Response
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth import (
    create_oauth_state_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.config import Settings
from app.models import Base, Document
from app.routes_auth import (
    google_callback,
    google_login,
    login,
    me,
    register,
)
from app.routes_documents import get_document, list_documents
from app.schemas import LoginRequest, RegisterRequest


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite session for each test."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def test_settings() -> Settings:
    """Provide deterministic test settings."""
    return Settings(
        secret_key="test-secret-key-for-unit-tests",
        google_client_id="test-google-client-id",
        google_client_secret="test-google-client-secret",
        google_redirect_uri="http://localhost:8000/auth/google/callback",
        frontend_url="http://localhost:5173",
    )


def test_bcrypt_password_hashing() -> None:
    """Passwords must be stored as bcrypt hashes and never plaintext."""
    hashed = hash_password("12345678")
    assert hashed != "12345678"
    assert hashed.startswith("$2")
    assert verify_password("12345678", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_register_login_and_session_resolution(
    db_session: Session, test_settings: Settings
) -> None:
    """User registration, duplicate rejection, login, and /me should work."""
    resp = Response()
    created = register(
        payload=RegisterRequest(
            name="MH Sakib",
            email="mhsakib@gmail.com",
            password="password123",
        ),
        response=resp,
        db=db_session,
        settings=test_settings,
    )
    assert created.user.email == "mhsakib@gmail.com"
    assert "cb_session=" in resp.headers["set-cookie"]

    # Duplicate email must fail with 409
    with pytest.raises(HTTPException) as dup_exc:
        register(
            payload=RegisterRequest(
                name="Duplicate",
                email="mhsakib@gmail.com",
                password="password123",
            ),
            response=Response(),
            db=db_session,
            settings=test_settings,
        )
    assert dup_exc.value.status_code == 409

    # Login with valid password
    login_res = login(
        payload=LoginRequest(email="mhsakib@gmail.com", password="password123"),
        response=Response(),
        db=db_session,
        settings=test_settings,
    )
    resolved_user = get_current_user(
        token=login_res.access_token, db=db_session, settings=test_settings
    )
    assert me(current_user=resolved_user).email == "mhsakib@gmail.com"


def test_google_oauth_flow_creates_user_and_cookie(
    db_session: Session, test_settings: Settings
) -> None:
    """Google OAuth login redirect and callback should upsert user and cookie."""
    redirect_resp = google_login(settings=test_settings)
    assert redirect_resp.status_code == 302
    assert "accounts.google.com" in redirect_resp.headers["location"]

    valid_state = create_oauth_state_token(test_settings)
    mock_profile = {
        "email": "google.user@northwind.example",
        "sub": "google-sub-999",
        "name": "Google User",
    }

    with patch(
        "app.routes_auth.exchange_google_code_for_userinfo",
        return_value=mock_profile,
    ):
        callback_resp = google_callback(
            code="fake-auth-code",
            state=valid_state,
            db=db_session,
            settings=test_settings,
        )

    assert callback_resp.status_code == 302
    assert callback_resp.headers["location"] == "http://localhost:5173/app/ask"
    assert "cb_session=" in callback_resp.headers["set-cookie"]


def test_document_acl_isolates_users(
    db_session: Session, test_settings: Settings
) -> None:
    """User B must never see or fetch documents owned by User A."""
    user_a = register(
        payload=RegisterRequest(
            name="User A", email="usera@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=test_settings,
    ).user
    register(
        payload=RegisterRequest(
            name="User B", email="userb@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=test_settings,
    )

    doc_a = Document(
        id="doc-a-1",
        source_id="src-1",
        drive_file_id=None,
        revision="rev-1",
        title="Private Strategy",
        path="/Private/Strategy.pdf",
        mime="application/pdf",
        source_type="upload",
        owner_id=user_a.id,
        acl=[user_a.id],
        pages=4,
        checksum="abc123checksum",
        status="ready",
    )
    db_session.add(doc_a)
    db_session.commit()

    # Resolve ORM User models
    orm_a = get_current_user(
        token=login(
            LoginRequest(email="usera@northwind.example", password="password123"),
            Response(),
            db_session,
            test_settings,
        ).access_token,
        db=db_session,
        settings=test_settings,
    )
    orm_b = get_current_user(
        token=login(
            LoginRequest(email="userb@northwind.example", password="password123"),
            Response(),
            db_session,
            test_settings,
        ).access_token,
        db=db_session,
        settings=test_settings,
    )

    assert list_documents(current_user=orm_a, db=db_session).total == 1
    assert list_documents(current_user=orm_b, db=db_session).total == 0
    assert get_document("doc-a-1", current_user=orm_a, db=db_session).title == (
        "Private Strategy"
    )

    with pytest.raises(HTTPException) as denied:
        get_document("doc-a-1", current_user=orm_b, db=db_session)
    assert denied.value.status_code == 403
    assert denied.value.detail == "No access"
