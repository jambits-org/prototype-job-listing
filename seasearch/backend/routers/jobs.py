from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import uuid, math

from db import get_db
from models import Job, User, PickedRole
from ai import call_gpt
from prompts import STRUCTURE_JOB_PROMPT

router = APIRouter(prefix="/jobs", tags=["jobs"])

class RawJobInput(BaseModel):
    raw_input: str
    client_id: str

class PickRoleInput(BaseModel):
    job_id: str
    recruiter_id: str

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
        "client_id": job.client_id,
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

@router.post("/structure")
def structure_job(body: RawJobInput, db: Session = Depends(get_db)):
    """AI structures a rough job description into a full listing."""
    client_user = db.query(User).filter_by(id=body.client_id, role="client").first()
    if not client_user:
        raise HTTPException(404, "Client not found")

    prompt = STRUCTURE_JOB_PROMPT.format(raw_input=body.raw_input)
    data = call_gpt(prompt)

    if not isinstance(data, dict):
        raise HTTPException(500, "AI returned unexpected format")

    reward_min, reward_max = compute_reward(
        data.get("salary_min", "0"),
        data.get("salary_max", "0"),
        float(data.get("reward_pct", 18))
    )

    job = Job(
        id=str(uuid.uuid4()),
        client_id=body.client_id,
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
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job_to_dict(job)

@router.get("/")
def list_jobs(recruiter_id: Optional[str] = None, db: Session = Depends(get_db)):
    """List all active jobs."""
    jobs = db.query(Job).filter_by(status="active").order_by(Job.created_at.desc()).all()
    return [job_to_dict(j, recruiter_id, db) for j in jobs]

@router.get("/{job_id}")
def get_job(job_id: str, recruiter_id: Optional[str] = None, db: Session = Depends(get_db)):
    job = db.query(Job).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    return job_to_dict(job, recruiter_id, db)

@router.post("/pick")
def pick_role(body: PickRoleInput, db: Session = Depends(get_db)):
    """Recruiter picks a role."""
    existing = db.query(PickedRole).filter_by(job_id=body.job_id, recruiter_id=body.recruiter_id).first()
    if existing:
        return {"status": "already_picked"}
    pick = PickedRole(id=str(uuid.uuid4()), job_id=body.job_id, recruiter_id=body.recruiter_id)
    db.add(pick)
    db.commit()
    return {"status": "picked"}

@router.get("/picked/{recruiter_id}")
def get_picked_roles(recruiter_id: str, db: Session = Depends(get_db)):
    """Get all roles picked by a recruiter."""
    picks = db.query(PickedRole).filter_by(recruiter_id=recruiter_id).all()
    job_ids = [p.job_id for p in picks]
    jobs = db.query(Job).filter(Job.id.in_(job_ids)).all()
    return [job_to_dict(j, recruiter_id, db) for j in jobs]
