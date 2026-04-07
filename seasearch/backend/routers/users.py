from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db import get_db
from models import User

router = APIRouter(prefix="/users", tags=["users"])

def user_to_dict(u: User):
    return {
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "company": u.company,
        "avatar_initials": u.avatar_initials,
    }

@router.get("/")
def list_users(db: Session = Depends(get_db)):
    return [user_to_dict(u) for u in db.query(User).all()]

@router.get("/{user_id}")
def get_user(user_id: str, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(id=user_id).first()
    if not u:
        raise HTTPException(404, "User not found")
    return user_to_dict(u)

@router.get("/by-role/{role}")
def get_by_role(role: str, db: Session = Depends(get_db)):
    users = db.query(User).filter_by(role=role).all()
    return [user_to_dict(u) for u in users]
