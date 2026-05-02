"""
Job routes — admins create/manage, recruiters browse/pick.
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ai import call_gpt
from auth import get_current_user, require_admin, require_recruiter
from db import get_db
from models import Job, PickedRole, User
from prompts import STRUCTURE_JOB_PROMPT

router = APIRouter(prefix="/jobs", tags=["jobs"])


class RawJobInput(BaseModel):
    raw_input: str


class PickRoleInput(BaseModel):
    job_id: str


class JobStatusInput(BaseModel):
    job_id: str
    status: str  # "active" | "closed" | "draft"


def compute_reward(salary_min: str, salary_max: str, pct: float):
    try:
        lo = float(salary_min) * pct / 100
        hi = float(salary_max) * pct / 100
        return str(int(lo)), str(int(hi))
    except Exception:
        return "0", "0"


def job_to_dict(job: Job, recruiter_id: str = None, db: Session = None):
    picked = False
    if recruiter_id and db:
        picked = db.query(PickedRole).filter_by(job_id=job.id, recruiter_id=recruiter_id).first() is not None
    return {
        "id": job.id,
        "created_by": job.created_by,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "employment_type": job.employment_type,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "currency": job.currency,
        "seniority": job.seniority,
        "industry": job.industry,
        "openings": job.openings,
        "description": job.description,
        "responsibilities": job.responsibilities or [],
        "must_have": job.must_have or [],
        "nice_to_have": job.nice_to_have or [],
        "green_flags": job.green_flags or [],
        "red_flags": job.red_flags or [],
        "screening_qa": job.screening_qa or [],
        "tags": job.tags or [],
        "ideal_companies": job.ideal_companies or [],
        "reward_min": job.reward_min,
        "reward_max": job.reward_max,
        "reward_pct": job.reward_pct,
        "is_exclusive": job.is_exclusive,
        "is_featured": job.is_featured,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "picked": picked,
    }


# ── Admin routes ───────────────────────────────────────────────────────────────

@router.post("/structure")
def structure_job(body: RawJobInput, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """AI structures a rough job description into a full listing. Admin only."""
    prompt = STRUCTURE_JOB_PROMPT.format(raw_input=body.raw_input)
    data = call_gpt(prompt)

    if not isinstance(data, dict):
        raise HTTPException(500, "AI returned unexpected format")

    reward_min, reward_max = compute_reward(
        data.get("salary_min", "0"),
        data.get("salary_max", "0"),
        float(data.get("reward_pct", 18)),
    )

    job = Job(
        id=str(uuid.uuid4()),
        created_by=admin.id,
        raw_input=body.raw_input,
        title=data.get("title"),
        company=data.get("company"),
        location=data.get("location"),
        employment_type=data.get("employment_type", "Full-time"),
        salary_min=data.get("salary_min"),
        salary_max=data.get("salary_max"),
        currency=data.get("currency", "SGD"),
        seniority=data.get("seniority"),
        industry=data.get("industry"),
        openings=data.get("openings", 1),
        description=data.get("description"),
        responsibilities=data.get("responsibilities", []),
        must_have=data.get("must_have", []),
        nice_to_have=data.get("nice_to_have", []),
        green_flags=data.get("green_flags", []),
        red_flags=data.get("red_flags", []),
        screening_qa=data.get("screening_qa", []),
        tags=data.get("tags", []),
        ideal_companies=data.get("ideal_companies", []),
        reward_min=reward_min,
        reward_max=reward_max,
        reward_pct=data.get("reward_pct", 18),
        is_exclusive=data.get("is_exclusive", False),
        is_featured=data.get("is_featured", False),
        status="draft",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job_to_dict(job)


@router.post("/publish")
def publish_job(body: JobStatusInput, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Change job status (publish, close, etc). Admin only."""
    job = db.query(Job).filter_by(id=body.job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    if body.status not in ("active", "closed", "draft"):
        raise HTTPException(400, "Invalid status")
    job.status = body.status
    if body.status == "active" and not job.approved_by:
        job.approved_by = admin.id
    db.commit()
    return job_to_dict(job)


@router.get("/admin/all")
def list_all_jobs_admin(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """List ALL jobs (any status) for admin management."""
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    return [job_to_dict(j) for j in jobs]


# ── Recruiter routes ───────────────────────────────────────────────────────────

@router.get("/")
def list_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all active jobs. Any authenticated user."""
    jobs = db.query(Job).filter_by(status="active").order_by(Job.created_at.desc()).all()
    recruiter_id = user.id if user.role == "recruiter" else None
    return [job_to_dict(j, recruiter_id, db) for j in jobs]


@router.get("/{job_id}")
def get_job(job_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    recruiter_id = user.id if user.role == "recruiter" else None
    return job_to_dict(job, recruiter_id, db)


@router.post("/pick")
def pick_role(body: PickRoleInput, recruiter: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Recruiter picks a role."""
    job = db.query(Job).filter_by(id=body.job_id, status="active").first()
    if not job:
        raise HTTPException(404, "Job not found or not active")
    existing = db.query(PickedRole).filter_by(job_id=body.job_id, recruiter_id=recruiter.id).first()
    if existing:
        return {"status": "already_picked"}
    pick = PickedRole(id=str(uuid.uuid4()), job_id=body.job_id, recruiter_id=recruiter.id)
    db.add(pick)
    db.commit()
    return {"status": "picked"}


@router.get("/picked/mine")
def get_my_picked_roles(recruiter: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Get all roles picked by the current recruiter."""
    picks = db.query(PickedRole).filter_by(recruiter_id=recruiter.id).all()
    job_ids = [p.job_id for p in picks]
    if not job_ids:
        return []
    jobs = db.query(Job).filter(Job.id.in_(job_ids)).all()
    return [job_to_dict(j, recruiter.id, db) for j in jobs]
