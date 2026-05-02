# PlaceBoard — AI Recruitment Platform

**Powered by [Jambits.io](https://jambits.io)**

PlaceBoard is a recruitment platform for agencies that source executive candidates. AI handles job structuring, CV parsing, candidate matching, and outreach drafting — so agencies can place faster.

---

## What it does

| Feature | Who uses it | What happens |
|---|---|---|
| **Job structuring** | Admin | Paste a rough client brief → AI returns a fully structured listing with title, salary, requirements, flags, screening Q&A, reward calculation |
| **CV parsing** | Recruiter | Paste a CV → AI extracts name, role, skills, experience, education into a structured candidate profile |
| **Candidate matching** | Recruiter | AI scores every pipeline candidate against job requirements — overall %, breakdown by category, green/red flags |
| **Outreach drafting** | Recruiter | AI writes a personalized outreach message referencing the candidate's background and the role's selling points |
| **Pipeline management** | Both | 5-stage pipeline (Sourced → Screened → Interviewed → Offered → Hired) with Kanban board, candidate table, and stage controls |
| **Access control** | Admin | Approve/reject recruiter registrations, publish/close jobs, monitor all pipelines |

---

## Two distinct flows

**Admin flow** (amber theme)
- `/admin-register` → `/admin-login` → `/admin-dashboard`
- Post jobs, manage recruiters, publish listings, oversee pipelines

**Recruiter flow** (green/blue theme)
- `/register` → `/login` → `/dashboard`
- Browse mandates, pick roles, upload CVs, run AI matching, manage pipeline

Separate registration, login, pending approval, and dashboard pages for each role. Flows never merge.

---

## Setup

### Prerequisites
- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL (Supabase or any Postgres)
- OpenAI API key

### Configure .env

Create `seasearch/.env`:
```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
DB_HOST=your-db-host
DB_PORT=5432
DB_NAME=postgres
DB_USER=your-user
DB_PASSWORD=your-password
SESSION_SECRET=change-this-to-a-random-string
```

### Install and run

```bash
cd seasearch
uv sync
uv run uvicorn main:app --reload --port 8000
```

Open http://localhost:8000

### Default admin

On first startup, a default admin is created:
- **Email:** `admin@jambits.io`
- **Password:** `admin123`

Change the password after first login.

### Reset database

```bash
cd seasearch
uv run python -c "import sys; sys.path.insert(0,'backend'); from db import engine, Base; import models; Base.metadata.drop_all(engine); Base.metadata.create_all(engine); from seed import ensure_admin; ensure_admin()"
```

---

## Tech stack

- **Backend:** FastAPI + SQLAlchemy + PostgreSQL
- **Auth:** bcrypt password hashing + DB-backed sessions (cookie-based, no in-memory state)
- **AI:** OpenAI GPT-4o-mini
- **Rate limiting:** slowapi (60 req/min)
- **Frontend:** Vanilla HTML/CSS/JS
- **Deployment:** FastAPI Cloud compatible

---

## Contact

**connect@jambits.io** · [jambits.io](https://jambits.io)
