from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from db import Base

def gen_id():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    role = Column(String, nullable=False)  # "client" | "recruiter"
    company = Column(String)
    avatar_initials = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True, default=gen_id)
    client_id = Column(String, ForeignKey("users.id"), nullable=False)
    # raw input from client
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
    responsibilities = Column(JSON)   # list of strings
    must_have = Column(JSON)          # list of strings
    nice_to_have = Column(JSON)       # list of strings
    green_flags = Column(JSON)        # list of strings
    red_flags = Column(JSON)          # list of strings
    screening_qa = Column(JSON)       # list of {question}
    tags = Column(JSON)               # list of strings
    ideal_companies = Column(JSON)    # list of strings
    reward_min = Column(String)
    reward_max = Column(String)
    reward_pct = Column(Float)
    is_exclusive = Column(Boolean, default=False)
    is_featured = Column(Boolean, default=False)
    status = Column(String, default="active")  # active | closed
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("User", foreign_keys=[client_id])
    pipeline_entries = relationship("PipelineEntry", back_populates="job")

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(String, primary_key=True, default=gen_id)
    # raw CV text
    raw_cv = Column(Text)
    # AI-parsed fields
    name = Column(String)
    current_title = Column(String)
    current_company = Column(String)
    location = Column(String)
    years_experience = Column(Integer)
    email = Column(String)
    linkedin = Column(String)
    skills = Column(JSON)       # list of strings
    industries = Column(JSON)   # list of strings
    education = Column(JSON)    # list of strings
    summary = Column(Text)
    avatar_initials = Column(String)
    avatar_color = Column(String, default="#E8F2FB")
    avatar_text_color = Column(String, default="#0B4F8A")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    pipeline_entries = relationship("PipelineEntry", back_populates="candidate")

class PipelineEntry(Base):
    __tablename__ = "pipeline_entries"
    id = Column(String, primary_key=True, default=gen_id)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    candidate_id = Column(String, ForeignKey("candidates.id"), nullable=False)
    recruiter_id = Column(String, ForeignKey("users.id"), nullable=False)
    stage = Column(String, default="sourced")  # sourced|screened|interviewed|offered|hired
    ai_score = Column(Float)
    ai_breakdown = Column(JSON)   # {experience, industry_fit, scope_match, leadership}
    ai_green_flags = Column(JSON)
    ai_red_flags = Column(JSON)
    ai_reasoning = Column(Text)
    ai_rank = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    job = relationship("Job", back_populates="pipeline_entries")
    candidate = relationship("Candidate", back_populates="pipeline_entries")
    recruiter = relationship("User", foreign_keys=[recruiter_id])

class PickedRole(Base):
    __tablename__ = "picked_roles"
    id = Column(String, primary_key=True, default=gen_id)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    recruiter_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
