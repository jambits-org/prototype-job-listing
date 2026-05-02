from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from config import get_settings
from db import engine, Base
import models  # noqa: F401 – registers all models

from routers import auth, jobs, candidates, matching, users

settings = get_settings()

# Rate limiter
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])

# Create all tables
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-seed initial admin if DB is empty
    try:
        from seed import ensure_admin
        ensure_admin()
    except Exception as e:
        print(f"Seed warning: {e}")
    yield


app = FastAPI(
    title="PlaceBoard API",
    version="0.2.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(candidates.router)
app.include_router(matching.router)
app.include_router(users.router)

# Serve frontend static files
frontend_path = Path(__file__).parent / ".." / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")


# ── Page routes ────────────────────────────────────────────────────────────────

@app.get("/")
async def landing_page():
    return FileResponse(str(frontend_path / "index.html"))


@app.get("/login")
@app.get("/login.html")
async def login_page():
    return FileResponse(str(frontend_path / "login.html"))


@app.get("/register")
@app.get("/register.html")
async def register_page():
    return FileResponse(str(frontend_path / "register.html"))


@app.get("/admin-login")
@app.get("/admin-login.html")
async def admin_login_page():
    return FileResponse(str(frontend_path / "admin-login.html"))


@app.get("/admin-register")
@app.get("/admin-register.html")
async def admin_register_page():
    return FileResponse(str(frontend_path / "admin-register.html"))


@app.get("/pending")
@app.get("/pending.html")
async def pending_page():
    return FileResponse(str(frontend_path / "pending.html"))


@app.get("/admin-pending")
@app.get("/admin-pending.html")
async def admin_pending_page():
    return FileResponse(str(frontend_path / "admin-pending.html"))


@app.get("/dashboard")
@app.get("/dashboard.html")
async def dashboard_page():
    return FileResponse(str(frontend_path / "dashboard.html"))


@app.get("/job-listings")
@app.get("/job-listings.html")
async def job_listings_page():
    return FileResponse(str(frontend_path / "job-listings.html"))


@app.get("/candidates")
@app.get("/candidates.html")
async def candidates_page():
    return FileResponse(str(frontend_path / "candidates.html"))


@app.get("/role-workspace")
@app.get("/role-workspace.html")
async def role_workspace_page():
    return FileResponse(str(frontend_path / "role-workspace.html"))


@app.get("/post-job")
@app.get("/post-job.html")
async def post_job_page():
    return FileResponse(str(frontend_path / "post-job.html"))


@app.get("/admin")
@app.get("/admin.html")
@app.get("/admin-dashboard")
@app.get("/admin-dashboard.html")
async def admin_dashboard_page():
    return FileResponse(str(frontend_path / "admin-dashboard.html"))


@app.get("/admin-recruiters")
@app.get("/admin-recruiters.html")
async def admin_recruiters_page():
    return FileResponse(str(frontend_path / "admin-recruiters.html"))


@app.get("/admin-jobs")
@app.get("/admin-jobs.html")
async def admin_jobs_page():
    return FileResponse(str(frontend_path / "admin-jobs.html"))


# ── Catch-all: redirect unknown paths to landing page ──────────────────────────

@app.get("/{path:path}")
async def catch_all(path: str):
    return RedirectResponse(url="/", status_code=302)
