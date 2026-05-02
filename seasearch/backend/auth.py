"""
Authentication helpers: password hashing, session management, FastAPI dependencies.
Sessions are stored in PostgreSQL — no in-memory state.
"""
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session as DBSession

from config import get_settings
from db import get_db
from models import Session as SessionModel, User

settings = get_settings()


# ── Password hashing ──────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


# ── Session helpers ────────────────────────────────────────────────────────────

def create_session(db: DBSession, user_id: str) -> str:
    """Create a new DB-backed session and return the token."""
    token = secrets.token_urlsafe(48)
    expires = datetime.now(timezone.utc) + timedelta(seconds=settings.session_max_age)
    sess = SessionModel(
        id=str(uuid.uuid4()),
        user_id=user_id,
        token=token,
        expires_at=expires,
    )
    db.add(sess)
    db.commit()
    return token


def delete_session(db: DBSession, token: str):
    """Remove a session from DB."""
    db.query(SessionModel).filter_by(token=token).delete()
    db.commit()


def set_session_cookie(response: Response, token: str):
    """Set the session cookie on the response."""
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=settings.session_max_age,
        path="/",
    )


def clear_session_cookie(response: Response):
    response.delete_cookie("session_token", path="/")


# ── FastAPI dependencies ───────────────────────────────────────────────────────

def get_current_user(
    session_token: str | None = Cookie(None),
    db: DBSession = Depends(get_db),
) -> User:
    """Require a valid session. Returns the User or raises 401."""
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    sess = (
        db.query(SessionModel)
        .filter(
            SessionModel.token == session_token,
            SessionModel.expires_at > datetime.now(timezone.utc),
        )
        .first()
    )
    if not sess:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return sess.user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def require_recruiter(user: User = Depends(get_current_user)) -> User:
    if user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter access required")
    if user.status != "active":
        raise HTTPException(status_code=403, detail="Account not yet approved")
    return user


def require_active_user(user: User = Depends(get_current_user)) -> User:
    if user.status not in ("active",):
        raise HTTPException(status_code=403, detail="Account not active")
    return user
