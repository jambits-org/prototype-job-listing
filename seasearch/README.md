# SeaSearch — Setup & Run

## Prerequisites
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) installed
- Supabase PostgreSQL credentials
- OpenAI API key

---

## 1. Fill in .env

Edit `seasearch/.env`:
```
OPENAI_API_KEY=sk-...
DB_PASSWORD=your_supabase_password
```

---

## 2. Install dependencies with uv

```bash
cd seasearch/backend
uv sync
```

This creates a `.venv` inside `backend/` and installs all deps from `pyproject.toml`.

---

## 3. Seed the database (creates tables + 1 client + 1 recruiter + 10 candidates + 10 AI-generated jobs)

```bash
cd seasearch/backend
uv run python seed.py
```

This will print the client ID and recruiter ID — save them, the frontend uses them.

---

## 4. Run the backend

```bash
cd seasearch/backend
uv run uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

---

## 5. Open the app

Visit: http://localhost:8000

Access code: `seasearch2026`

---

## User flows

### As Client
1. Enter code → select "I'm a Client"
2. Describe a job in plain text → AI structures it → publish
3. View your posted jobs

### As Recruiter
1. Enter code → select "I'm a Recruiter"
2. Browse job listings → pick a role
3. Go to role workspace → add candidates
4. Run AI matching → see scores, flags, reasoning
5. Draft outreach / generate interview questions
6. Move candidates through pipeline stages

---

## Re-running seed

The seed script is idempotent — it skips existing users/jobs/candidates.
To reset completely, drop and recreate the tables:

```bash
cd seasearch/backend
uv run python -c "from db import engine, Base; Base.metadata.drop_all(engine); Base.metadata.create_all(engine); print('reset')"
```

Then re-run `uv run python seed.py`.
