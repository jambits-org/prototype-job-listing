from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import get_settings
from db import engine, Base
import models  # noqa: F401 – registers all models

from routers import jobs, candidates, matching, users

settings = get_settings()

# Create all tables
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-seed demo data if DB is empty
    try:
        from seed import run_seed
        run_seed()
    except Exception as e:
        print(f"Seed warning: {e}")
    yield


app = FastAPI(title="SeaSearch API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(candidates.router)
app.include_router(matching.router)
app.include_router(users.router)

# Serve frontend static files
frontend_path = Path(__file__).parent / ".." / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(str(frontend_path / "index.html"))

    @app.get("/{page}.html")
    def serve_page(page: str):
        fp = frontend_path / f"{page}.html"
        if fp.exists():
            return FileResponse(str(fp))
        return FileResponse(str(frontend_path / "index.html"))


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/verify-code")
def verify_code(code: str):
    return {"valid": code == settings.access_code}
