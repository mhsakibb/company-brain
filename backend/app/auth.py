"""Authentication helpers: bcrypt password hashing, JWT sessions, and Google OAuth."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import bcrypt
import httpx
from fastapi import Cookie, Depends, Header, HTTPException, Response, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.models import User

SESSION_COOKIE_NAME = "cb_session"
JWT_ALGORITHM = "HS256"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password_hash:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(
    user_id: str,
    email: str,
    settings: Settings | None = None,
    expires_hours: int | None = None,
) -> str:
    """Create a signed HS256 JWT token for session or OAuth state."""
    cfg = settings or get_settings()
    ttl = expires_hours if expires_hours is not None else cfg.session_expire_hours
    expire_at = datetime.now(timezone.utc) + timedelta(hours=ttl)
    payload = {"sub": user_id, "email": email, "exp": expire_at}
    return jwt.encode(payload, cfg.secret_key, algorithm=JWT_ALGORITHM)


def create_oauth_state_token(settings: Settings) -> str:
    """Create a short-lived signed state token for Google OAuth CSRF checks."""
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    payload = {"purpose": "google_oauth_state", "exp": expire_at}
    return jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)


def verify_oauth_state_token(state: str, settings: Settings) -> bool:
    """Validate the signed OAuth state parameter."""
    try:
        payload = jwt.decode(state, settings.secret_key, algorithms=[JWT_ALGORITHM])
        return payload.get("purpose") == "google_oauth_state"
    except JWTError:
        return False


def decode_access_token(token: str, settings: Settings | None = None) -> dict:
    """Decode and validate a signed session JWT."""
    cfg = settings or get_settings()
    try:
        return jwt.decode(token, cfg.secret_key, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        ) from exc


def set_session_cookie(
    response: Response,
    token: str,
    settings: Settings | None = None,
) -> None:
    """Attach HTTP-only session cookie to an HTTP response."""
    cfg = settings or get_settings()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=cfg.app_env == "production",
        max_age=cfg.session_expire_hours * 3600,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    """Clear the active session cookie."""
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


def extract_bearer_or_cookie_token(
    authorization: str | None = Header(default=None),
    cb_session: str | None = Cookie(default=None),
) -> str:
    """Read JWT token from Authorization Bearer header or cb_session cookie."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        if token:
            return token

    if cb_session:
        return cb_session

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
    )


def get_current_user(
    token: str = Depends(extract_bearer_or_cookie_token),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    """Resolve the currently authenticated User from the session token."""
    payload = decode_access_token(token, settings=settings)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session payload.",
        )

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account no longer exists.",
        )
    return user


def build_google_authorize_url(settings: Settings) -> str:
    """Build the Google OAuth 2.0 consent redirect URL with Drive readonly scopes."""
    state = create_oauth_state_token(settings)
    scopes = (
        "openid email profile "
        "https://www.googleapis.com/auth/drive.readonly "
        "https://www.googleapis.com/auth/drive.metadata.readonly"
    )
    params = {
        "client_id": settings.google_client_id.strip(),
        "redirect_uri": settings.google_redirect_uri.strip(),
        "response_type": "code",
        "scope": scopes,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_google_code_for_userinfo(
    code: str, settings: Settings
) -> dict[str, str]:
    """Exchange Google OAuth code for profile info plus Drive access/refresh tokens."""
    with httpx.Client(timeout=15.0) as client:
        token_resp = client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id.strip(),
                "client_secret": settings.google_client_secret.strip(),
                "redirect_uri": settings.google_redirect_uri.strip(),
                "grant_type": "authorization_code",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Google token exchange failed: {token_resp.text}",
            )

        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google OAuth did not return an access token.",
            )

        userinfo_resp = client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if userinfo_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to fetch Google user profile.",
            )

        profile = dict(userinfo_resp.json())
        profile["access_token"] = access_token
        if token_data.get("refresh_token"):
            profile["refresh_token"] = token_data["refresh_token"]
        return profile


def refresh_google_access_token(
    refresh_token: str, settings: Settings
) -> str | None:
    """Refresh an expired Google Drive access token using a stored refresh token."""
    if (
        not refresh_token
        or not settings.google_client_id.strip()
        or not settings.google_client_secret.strip()
    ):
        return None

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id.strip(),
                "client_secret": settings.google_client_secret.strip(),
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code != 200:
            return None
        return resp.json().get("access_token")
