# PlaceBoard — AI Recruitment Platform · Powered by Jambits.io

## Prerequisites
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) installed
- PostgreSQL database (Supabase or any Postgres)
- OpenAI API key

---

## 1. Configure .env

Edit `seasearch/.env`:
```
OPENAI_API_KEY=sk-...
DB_HOST=your-db-host
DB_PORT=5432
DB_NAME=postgres
DB_USER=your-user
DB_PASSWORD=your-password
SESSION_SECRET=change-this-to-a-random-string
```

---

## 2. Install dependencies

```bash
cd seasearch
uv sync
```

---

## 3. Seed the default admin

On first startup, a default admin is created automatically:
- Email: `admin@jambits.io`
- Password: `admin123`

Change the password after first login.

To seed manually:
```bash
cd seasearch
uv run python backend/seed.py
```

---

## 4. Run the backend

```bash
cd seasearch
uv run uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

---

## 5. Open the app

Visit: http://localhost:8000

---

## User flows

### As Admin
1. Log in with admin credentials
2. Post jobs on behalf of clients (AI structures from plain text)
3. Publish/close/manage job listings
4. Approve or reject recruiter registrations
5. View all pipeline activity

### As Recruiter
1. Register at /register — account goes to pending approval
2. Admin approves your account
3. Log in → browse job listings → pick roles
4. Upload CVs → AI parses candidate profiles
5. Add candidates to role pipeline
6. Run AI matching → see scores, flags, reasoning
7. Draft outreach messages / generate interview questions
8. Move candidates through pipeline stages (Sourced → Hired)

---

## Architecture

- **Backend**: FastAPI + SQLAlchemy + PostgreSQL
- **Auth**: bcrypt password hashing + DB-backed sessions (cookie-based)
- **AI**: OpenAI GPT-4o-mini for job structuring, CV parsing, candidate matching
- **Rate limiting**: slowapi (60 req/min default)
- **Frontend**: Vanilla HTML/CSS/JS (no framework)
- **Deployment**: FastAPI Cloud compatible

---

## Contact

connect@jambits.io
