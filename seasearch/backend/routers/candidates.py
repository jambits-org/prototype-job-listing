"""
Candidate routes — parse CVs, list candidates.
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from db import get_db
from models import Candidate, User
from ai import call_gpt
from prompts import PARSE_CV_PROMPT
from auth import require_active_user

router = APIRouter(prefix="/candidates", tags=["candidates"])

AVATAR_COLORS = [
    ("#E8F2FB", "#0B4F8A"), ("#EAF4EB", "#1A4D1E"), ("#EEE9FB", "#2D1F6E"),
    ("#FDF0E8", "#7A3B0A"), ("#FBE8E8", "#7A1A1A"), ("#FDF8E1", "#6B4F00"),
]


class CVInput(BaseModel):
    cv_text: str


def candidate_to_dict(c: Candidate):
    return {
        "id": c.id,
        "name": c.name,
        "current_title": c.current_title,
        "current_company": c.current_company,
        "location": c.location,
        "years_experience": c.years_experience,
        "email": c.email,
        "linkedin": c.linkedin,
        "skills": c.skills or [],
        "industries": c.industries or [],
        "education": c.education or [],
        "summary": c.summary,
        "avatar_initials": c.avatar_initials,
        "avatar_color": c.avatar_color,
        "avatar_text_color": c.avatar_text_color,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.post("/parse")
def parse_cv(body: CVInput, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    """AI parses a CV text into a structured candidate profile."""
    prompt = PARSE_CV_PROMPT.format(cv_text=body.cv_text)
    data = call_gpt(prompt)

    if not isinstance(data, dict):
        raise HTTPException(500, "AI returned unexpected format")

    name = data.get("name", "Unknown")
    initials = "".join(p[0].upper() for p in name.split()[:2]) if name else "??"
    idx = hash(name) % len(AVATAR_COLORS)
    bg, fg = AVATAR_COLORS[idx]

    candidate = Candidate(
        id=str(uuid.uuid4()),
        raw_cv=body.cv_text,
        name=name,
        current_title=data.get("current_title"),
        current_company=data.get("current_company"),
        location=data.get("location"),
        years_experience=data.get("years_experience"),
        email=data.get("email", ""),
        linkedin=data.get("linkedin", ""),
        skills=data.get("skills", []),
        industries=data.get("industries", []),
        education=data.get("education", []),
        summary=data.get("summary"),
        avatar_initials=initials,
        avatar_color=bg,
        avatar_text_color=fg,
        uploaded_by=user.id,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate_to_dict(candidate)


@router.get("/")
def list_candidates(user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    candidates = db.query(Candidate).order_by(Candidate.created_at.desc()).all()
    return [candidate_to_dict(c) for c in candidates]


@router.get("/{candidate_id}")
def get_candidate(candidate_id: str, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    c = db.query(Candidate).filter_by(id=candidate_id).first()
    if not c:
        raise HTTPException(404, "Candidate not found")
    return candidate_to_dict(c)
