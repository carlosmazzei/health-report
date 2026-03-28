"""FastAPI application entry point for Health Report Dashboard."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure the project root is on sys.path so `health_report` is importable
_project_root = Path(__file__).resolve().parents[2]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from backend.app.api.routes import analysis, metrics, upload, workouts
from backend.app.models.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-28s  %(levelname)-7s  %(message)s",
)

app = FastAPI(
    title="Health Report Dashboard API",
    version="1.0.0",
    description="Backend API for the Health Report interactive dashboard.",
)

# CORS – allow the React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(upload.router)
app.include_router(metrics.router)
app.include_router(workouts.router)
app.include_router(analysis.router)


@app.on_event("startup")
def on_startup():
    init_db()
    logging.getLogger(__name__).info("Database initialized.")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
