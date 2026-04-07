"""
Root entry point for FastAPI Cloud / Uvicorn.

Run from the seasearch/ directory:
    uvicorn main:app
"""

import importlib
import sys
from pathlib import Path

# Add backend/ to sys.path so bare imports (config, db, models, routers…) resolve
_backend = str(Path(__file__).resolve().parent / "backend")
if _backend not in sys.path:
    sys.path.insert(0, _backend)

# Load backend/main.py by spec to avoid name collision with this file
_spec = importlib.util.spec_from_file_location(
    "backend_main", Path(__file__).resolve().parent / "backend" / "main.py"
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

app = _mod.app
