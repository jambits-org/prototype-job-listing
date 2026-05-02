"""
User management routes — admin-only operations.
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from db import get_db
from models import User
from auth import require_admin, hash_password

router = APIRouter(prefix="/users", tags=["users"])


class CreateAdminInput(BaseModel):
    name: str
    email: EmailStr
    password: str
    company: str | None = None


class ApproveRejectInput(BaseModel):
    user_id: str
    action: str  # "approve" | "reject" | "deactivate" | "reactivate"


def user_to_dict(u: User):
    return {
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "company": u.company,
        "avatar_initials": u.avatar_initials,
        "status": u.status,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }


@router.get("/")
def list_users(
    role: Optional[str] = None,
    status: Optional[str] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List users. Admin only."""
    q = db.query(User)
    if role:
        q = q.filter_by(role=role)
    if status:
        q = q.filter_by(status=status)
    return [user_to_dict(u) for u in q.order_by(User.created_at.desc()).all()]


@router.get("/pending")
def list_pending(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all pending registrations (recruiters and admins)."""
    users = db.query(User).filter_by(status="pending_approval").order_by(User.created_at.desc()).all()
    return [user_to_dict(u) for u in users]


@router.post("/manage")
def manage_user(
    body: ApproveRejectInput,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Approve, reject, deactivate, or reactivate a user."""
    user = db.query(User).filter_by(id=body.user_id).first()
    if not user:
        raise HTTPException(404, "User not found")

    valid_actions = {
        "approve": "active",
        "reject": "rejected",
        "deactivate": "deactivated",
        "reactivate": "active",
    }
    if body.action not in valid_actions:
        raise HTTPException(400, f"Invalid action. Must be one of: {list(valid_actions.keys())}")

    user.status = valid_actions[body.action]
    db.commit()
    return {"status": user.status, "user": user_to_dict(user)}


@router.post("/create-admin")
def create_admin(
    body: CreateAdminInput,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a new admin account. Admin only."""
    existing = db.query(User).filter_by(email=body.email).first()
    if existing:
        raise HTTPException(400, "An account with this email already exists")

    initials = "".join(p[0].upper() for p in body.name.split()[:2]) if body.name else "??"
    new_admin = User(
        id=str(uuid.uuid4()),
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
        role="admin",
        company=body.company or "Jambits",
        avatar_initials=initials,
        status="active",
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)
    return user_to_dict(new_admin)
