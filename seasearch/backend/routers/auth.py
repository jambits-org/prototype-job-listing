"""
Auth routes — separate flows for admins and recruiters.

Admin login:    POST /auth/admin/login
Recruiter reg:  POST /auth/recruiter/register
Recruiter login:POST /auth/recruiter/login
Logout:         POST /auth/logout
Session check:  GET  /auth/me
"""
import uuid
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from db import get_db
from models import User
from auth import (
    hash_password, verify_password,
    create_session, delete_session,
    set_session_cookie, clear_session_cookie,
    get_current_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    password: str
    company: str | None = None


class LoginInput(BaseModel):
    email: EmailStr
    password: str


def user_to_dict(u: User):
    return {
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "company": u.company,
        "avatar_initials": u.avatar_initials,
        "status": u.status,
    }


# ── Admin auth ─────────────────────────────────────────────────────────────────

@router.post("/admin/login")
def admin_login(body: LoginInput, response: Response, db: Session = Depends(get_db)):
    """Admin-only login. Rejects non-admin accounts."""
    user = db.query(User).filter_by(email=body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")

    if user.role != "admin":
        raise HTTPException(403, "This login is for agency admins only")

    if user.status == "deactivated":
        raise HTTPException(403, "Your account has been deactivated. Contact connect@jambits.io")

    token = create_session(db, user.id)
    set_session_cookie(response, token)
    return {"user": user_to_dict(user)}


@router.post("/admin/register")
def admin_register(body: RegisterInput, response: Response, db: Session = Depends(get_db)):
    """
    Admin self-registration.
    First admin is auto-approved. Subsequent admins require approval by an existing admin.
    """
    existing = db.query(User).filter_by(email=body.email).first()
    if existing:
        raise HTTPException(400, "An account with this email already exists")

    initials = "".join(p[0].upper() for p in body.name.split()[:2]) if body.name else "??"

    # First admin ever → auto-approve. Otherwise → pending.
    any_active_admin = db.query(User).filter_by(role="admin", status="active").first()
    status = "active" if not any_active_admin else "pending_approval"

    user = User(
        id=str(uuid.uuid4()),
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role="admin",
        company=body.company or "Jambits",
        avatar_initials=initials,
        status=status,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_session(db, user.id)
    set_session_cookie(response, token)
    return {"status": status, "user": user_to_dict(user)}


# ── Recruiter auth ─────────────────────────────────────────────────────────────

@router.post("/recruiter/register")
def recruiter_register(body: RegisterInput, response: Response, db: Session = Depends(get_db)):
    """Recruiter self-registration. Creates a pending account."""
    existing = db.query(User).filter_by(email=body.email).first()
    if existing:
        raise HTTPException(400, "An account with this email already exists")

    initials = "".join(p[0].upper() for p in body.name.split()[:2]) if body.name else "??"

    user = User(
        id=str(uuid.uuid4()),
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role="recruiter",
        company=body.company or "",
        avatar_initials=initials,
        status="pending_approval",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_session(db, user.id)
    set_session_cookie(response, token)
    return {"status": "pending_approval", "user": user_to_dict(user)}


@router.post("/recruiter/login")
def recruiter_login(body: LoginInput, response: Response, db: Session = Depends(get_db)):
    """Recruiter-only login. Rejects admin accounts."""
    user = db.query(User).filter_by(email=body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")

    if user.role != "recruiter":
        raise HTTPException(403, "This login is for recruiters only")

    if user.status == "rejected":
        raise HTTPException(403, "Your account has been rejected. Contact connect@jambits.io")
    if user.status == "deactivated":
        raise HTTPException(403, "Your account has been deactivated. Contact connect@jambits.io")

    token = create_session(db, user.id)
    set_session_cookie(response, token)
    return {"user": user_to_dict(user)}


# ── Shared ─────────────────────────────────────────────────────────────────────

@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if session_token:
        delete_session(db, session_token)
    clear_session_cookie(response)
    return {"status": "logged_out"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_to_dict(user)
