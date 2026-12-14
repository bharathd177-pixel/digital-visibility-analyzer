"""FastAPI application entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

# Support both local uvicorn (cwd=backend) and Vercel (backend.app.main:app).
_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import audits, health, history, reports
from app.config import get_settings
from app.database.session import init_db

settings = get_settings()

app = FastAPI(
    title="Digital Visibility Analyzer",
    description="SEO, AEO & GEO Audit Platform (local)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(audits.router)
app.include_router(history.router)
app.include_router(reports.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    settings.reports_path.mkdir(parents=True, exist_ok=True)
