"""Authentication API routes: register, login, logout, /me, and Google OAuth."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (
    build_google_authorize_url,
    clear_session_cookie,
    create_access_token,
    exchange_google_code_for_userinfo,
    get_current_user,
    hash_password,
    set_session_cookie,
    verify_oauth_state_token,
    verify_password,
)
from app.config import Settings, get_settings
from app.db import get_db
from app.models import DriveCredential, User
from app.schemas import AuthResponse, LoginRequest, RegisterRequest, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _to_public_user(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        name=user.name,
        auth_provider=user.auth_provider,
        role=user.role,
        created_at=user.created_at,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Register a new user with bcrypt-hashed password and issue a session."""
    normalized_email = payload.email.strip().lower()
    if not EMAIL_PATTERN.match(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Please provide a valid email address.",
        )

    existing = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        auth_provider="local",
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, settings=settings)
    set_session_cookie(response, token, settings=settings)

    return AuthResponse(user=_to_public_user(user), access_token=token)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    """Authenticate an existing email/password user and set session cookie."""
    normalized_email = payload.email.strip().lower()
    user = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()

    if not user or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, user.email, settings=settings)
    set_session_cookie(response, token, settings=settings)

    return AuthResponse(user=_to_public_user(user), access_token=token)


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    """Clear the session cookie."""
    clear_session_cookie(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserPublic)
def me(current_user: User = Depends(get_current_user)) -> UserPublic:
    """Return the authenticated user's profile."""
    return _to_public_user(current_user)


@router.get("/google/login")
def google_login(settings: Settings = Depends(get_settings)) -> RedirectResponse:
    """Redirect the browser to Google's OAuth 2.0 consent screen."""
    if (
        not settings.google_client_id.strip()
        or not settings.google_client_secret.strip()
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Google OAuth is not configured yet. Set GOOGLE_CLIENT_ID and "
                "GOOGLE_CLIENT_SECRET in .env."
            ),
        )

    authorize_url = build_google_authorize_url(settings)
    return RedirectResponse(url=authorize_url, status_code=status.HTTP_302_FOUND)


@router.get("/google/callback")
def google_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> RedirectResponse:
    """Handle Google OAuth callback, upsert user, set session cookie, redirect."""
    if not verify_oauth_state_token(state, settings):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Google OAuth state.",
        )

    profile = exchange_google_code_for_userinfo(code, settings)
    email = str(profile.get("email", "")).strip().lower()
    sub = str(profile.get("sub", "")).strip()
    name = str(profile.get("name") or email.split("@")[0]).strip()

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google profile did not include an email address.",
        )

    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not user:
        user = User(
            email=email,
            name=name,
            google_sub=sub or None,
            auth_provider="google",
            role="user",
        )
        db.add(user)
    else:
        if sub and not user.google_sub:
            user.google_sub = sub
        if name and not user.name:
            user.name = name

    db.commit()
    db.refresh(user)

    oauth_access = str(profile.get("access_token") or "").strip()
    oauth_refresh = str(profile.get("refresh_token") or "").strip()
    if oauth_access:
        cred = db.execute(
            select(DriveCredential).where(DriveCredential.user_id == user.id)
        ).scalar_one_or_none()
        if cred:
            cred.access_token = oauth_access
            if oauth_refresh:
                cred.refresh_token = oauth_refresh
        else:
            db.add(
                DriveCredential(
                    user_id=user.id,
                    access_token=oauth_access,
                    refresh_token=oauth_refresh or None,
                )
            )
        db.commit()

    token = create_access_token(user.id, user.email, settings=settings)
    redirect_target = f"{settings.frontend_url.rstrip('/')}/app/ask"
    redirect_resp = RedirectResponse(
        url=redirect_target, status_code=status.HTTP_302_FOUND
    )
    set_session_cookie(redirect_resp, token, settings=settings)
    return redirect_resp
