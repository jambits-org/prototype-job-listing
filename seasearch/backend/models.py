from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from db import Base


def gen_id():
    return str(uuid.uuid4())


# ── Users ──────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # "admin" | "recruiter"
    company = Column(String)
    avatar_initials = Column(String)
    status = Column(String, default="active")  # "active" | "pending_approval" | "rejected" | "deactivated"
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ── DB-backed sessions ─────────────────────────────────────────────────────────

class Session(Base):
    __tablename__ = "sessions"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", lazy="joined")


# ── Jobs ───────────────────────────────────────────────────────────────────────

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True, default=gen_id)
    created_by = Column(String, ForeignKey("users.id"), nullable=False)  # admin who posted
    # raw input
    raw_input = Column(Text)
    # AI-structured fields
    title = Column(String)
    company = Column(String)
    location = Column(String)
    employment_type = Column(String, default="Full-time")
    salary_min = Column(String)
    salary_max = Column(String)
    currency = Column(String, default="SGD")
    seniority = Column(String)
    industry = Column(String)
    openings = Column(Integer, default=1)
    description = Column(Text)
    responsibilities = Column(JSON)
    must_have = Column(JSON)
    nice_to_have = Column(JSON)
    green_flags = Column(JSON)
    red_flags = Column(JSON)
    screening_qa = Column(JSON)
    tags = Column(JSON)
    ideal_companies = Column(JSON)
    reward_min = Column(String)
    reward_max = Column(String)
    reward_pct = Column(Float)
    is_exclusive = Column(Boolean, default=False)
    is_featured = Column(Boolean, default=False)
    status = Column(String, default="draft")  # draft | active | closed
    approved_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    creator = relationship("User", foreign_keys=[created_by])
    pipeline_entries = relationship("PipelineEntry", back_populates="job")


# ── Candidates ─────────────────────────────────────────────────────────────────

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(String, primary_key=True, default=gen_id)
    raw_cv = Column(Text)
    name = Column(String)
    current_title = Column(String)
    current_company = Column(String)
    location = Column(String)
    years_experience = Column(Integer)
    email = Column(String)
    linkedin = Column(String)
    skills = Column(JSON)
    industries = Column(JSON)
    education = Column(JSON)
    summary = Column(Text)
    avatar_initials = Column(String)
    avatar_color = Column(String, default="#E8F2FB")
    avatar_text_color = Column(String, default="#0B4F8A")
    uploaded_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    pipeline_entries = relationship("PipelineEntry", back_populates="candidate")


# ── Pipeline ───────────────────────────────────────────────────────────────────

class PipelineEntry(Base):
    __tablename__ = "pipeline_entries"
    id = Column(String, primary_key=True, default=gen_id)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    candidate_id = Column(String, ForeignKey("candidates.id"), nullable=False)
    recruiter_id = Column(String, ForeignKey("users.id"), nullable=False)
    stage = Column(String, default="sourced")  # sourced|screened|interviewed|offered|hired
    ai_score = Column(Float)
    ai_breakdown = Column(JSON)
    ai_green_flags = Column(JSON)
    ai_red_flags = Column(JSON)
    ai_reasoning = Column(Text)
    ai_rank = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    job = relationship("Job", back_populates="pipeline_entries")
    candidate = relationship("Candidate", back_populates="pipeline_entries")
    recruiter = relationship("User", foreign_keys=[recruiter_id])


# ── Picked Roles ───────────────────────────────────────────────────────────────

class PickedRole(Base):
    __tablename__ = "picked_roles"
    id = Column(String, primary_key=True, default=gen_id)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    recruiter_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
