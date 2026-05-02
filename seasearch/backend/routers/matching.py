"""
Matching routes — AI scoring, pipeline management.
"""
import json
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ai import call_gpt, call_gpt_text
from auth import require_active_user, require_recruiter
from db import get_db
from models import Candidate, Job, PipelineEntry, PickedRole, User
from prompts import INTERVIEW_QUESTIONS_PROMPT, MATCH_CANDIDATES_PROMPT, OUTREACH_DRAFT_PROMPT

router = APIRouter(prefix="/matching", tags=["matching"])


class MatchRequest(BaseModel):
    job_id: str


class OutreachRequest(BaseModel):
    job_id: str
    candidate_id: str


class InterviewQRequest(BaseModel):
    job_id: str


class StageUpdateRequest(BaseModel):
    pipeline_id: str
    stage: str


class AddCandidateRequest(BaseModel):
    job_id: str
    candidate_id: str


def pipeline_to_dict(p: PipelineEntry):
    c = p.candidate
    return {
        "id": p.id,
        "job_id": p.job_id,
        "candidate_id": p.candidate_id,
        "recruiter_id": p.recruiter_id,
        "stage": p.stage,
        "ai_score": p.ai_score,
        "ai_breakdown": p.ai_breakdown or {},
        "ai_green_flags": p.ai_green_flags or [],
        "ai_red_flags": p.ai_red_flags or [],
        "ai_reasoning": p.ai_reasoning,
        "ai_rank": p.ai_rank,
        "candidate": {
            "id": c.id,
            "name": c.name,
            "current_title": c.current_title,
            "current_company": c.current_company,
            "location": c.location,
            "years_experience": c.years_experience,
            "avatar_initials": c.avatar_initials,
            "avatar_color": c.avatar_color,
            "avatar_text_color": c.avatar_text_color,
        } if c else {},
        "updated_at": p.updated_at.isoformat() if p.updated_at else (p.created_at.isoformat() if p.created_at else None),
    }


@router.post("/run")
def run_matching(body: MatchRequest, recruiter: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Run AI matching for all candidates in a job's pipeline."""
    job = db.query(Job).filter_by(id=body.job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")

    entries = db.query(PipelineEntry).filter_by(
        job_id=body.job_id, recruiter_id=recruiter.id
    ).all()

    if not entries:
        raise HTTPException(400, "No candidates in pipeline for this role. Add candidates first.")

    candidates_data = []
    for e in entries:
        c = e.candidate
        if c:
            candidates_data.append({
                "candidate_id": c.id,
                "name": c.name,
                "current_title": c.current_title,
                "current_company": c.current_company,
                "years_experience": c.years_experience,
                "skills": c.skills or [],
                "industries": c.industries or [],
                "summary": c.summary or "",
            })

    if not candidates_data:
        raise HTTPException(400, "No valid candidates found")

    prompt = MATCH_CANDIDATES_PROMPT.format(
        job_title=job.title,
        company=job.company,
        must_have=json.dumps(job.must_have or []),
        green_flags=json.dumps(job.green_flags or []),
        red_flags=json.dumps(job.red_flags or []),
        industry=job.industry,
        seniority=job.seniority,
        candidates_json=json.dumps(candidates_data, indent=2),
    )

    results = call_gpt(prompt)
    if not isinstance(results, list):
        if isinstance(results, dict):
            results = results.get("candidates", results.get("results", []))
        if not isinstance(results, list):
            raise HTTPException(500, "AI returned unexpected format")

    updated = []
    for r in results:
        cid = r.get("candidate_id")
        entry = next((e for e in entries if e.candidate_id == cid), None)
        if entry:
            entry.ai_score = r.get("overall_score")
            entry.ai_breakdown = r.get("breakdown", {})
            entry.ai_green_flags = r.get("green_flags", [])
            entry.ai_red_flags = r.get("red_flags", [])
            entry.ai_reasoning = r.get("reasoning")
            entry.ai_rank = r.get("rank")
            db.add(entry)
            updated.append(pipeline_to_dict(entry))

    db.commit()
    return {"status": "completed", "results": sorted(updated, key=lambda x: x["ai_score"] or 0, reverse=True)}


@router.get("/pipeline/{job_id}")
def get_pipeline(job_id: str, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    """Get pipeline entries for a job. Recruiters see their own, admins see all."""
    if user.role == "admin":
        entries = db.query(PipelineEntry).filter_by(job_id=job_id).all()
    else:
        entries = db.query(PipelineEntry).filter_by(job_id=job_id, recruiter_id=user.id).all()
    return [pipeline_to_dict(e) for e in entries]


@router.post("/add-candidate")
def add_candidate_to_pipeline(body: AddCandidateRequest, recruiter: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Add a candidate to a job's pipeline."""
    existing = db.query(PipelineEntry).filter_by(
        job_id=body.job_id, candidate_id=body.candidate_id, recruiter_id=recruiter.id
    ).first()
    if existing:
        return {"status": "already_in_pipeline", "pipeline_id": existing.id}

    entry = PipelineEntry(
        id=str(uuid.uuid4()),
        job_id=body.job_id,
        candidate_id=body.candidate_id,
        recruiter_id=recruiter.id,
        stage="sourced",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"status": "added", "pipeline_id": entry.id}


@router.post("/update-stage")
def update_stage(body: StageUpdateRequest, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    """Move a candidate to a different pipeline stage."""
    valid_stages = ["sourced", "screened", "interviewed", "offered", "hired"]
    if body.stage not in valid_stages:
        raise HTTPException(400, f"Invalid stage. Must be one of: {valid_stages}")
    entry = db.query(PipelineEntry).filter_by(id=body.pipeline_id).first()
    if not entry:
        raise HTTPException(404, "Pipeline entry not found")
    entry.stage = body.stage
    db.commit()
    return {"status": "updated", "stage": body.stage}


@router.post("/outreach")
def draft_outreach(body: OutreachRequest, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    """Generate a personalized outreach message."""
    job = db.query(Job).filter_by(id=body.job_id).first()
    candidate = db.query(Candidate).filter_by(id=body.candidate_id).first()
    if not job or not candidate:
        raise HTTPException(404, "Job or candidate not found")

    prompt = OUTREACH_DRAFT_PROMPT.format(
        job_title=job.title,
        company=job.company,
        candidate_name=candidate.name,
        current_title=candidate.current_title,
        current_company=candidate.current_company,
        description=job.description,
    )
    message = call_gpt_text(prompt)
    return {"message": message}


@router.post("/interview-questions")
def get_interview_questions(body: InterviewQRequest, user: User = Depends(require_active_user), db: Session = Depends(get_db)):
    """Generate interview questions for a role."""
    job = db.query(Job).filter_by(id=body.job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")

    prompt = INTERVIEW_QUESTIONS_PROMPT.format(
        job_title=job.title,
        company=job.company,
        must_have=json.dumps(job.must_have or []),
        industry=job.industry,
        seniority=job.seniority,
    )
    questions = call_gpt(prompt)
    if isinstance(questions, dict):
        questions = questions.get("questions", [])
    return {"questions": questions if isinstance(questions, list) else []}
