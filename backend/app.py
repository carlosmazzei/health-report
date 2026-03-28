"""FastAPI application for the Fitness Dashboard."""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Add project root to path so health_report package is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.routes import upload, metrics, strength, workouts, insights  # noqa: E402

app = FastAPI(title="Fitness Dashboard API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api")
app.include_router(metrics.router, prefix="/api")
app.include_router(strength.router, prefix="/api")
app.include_router(workouts.router, prefix="/api")
app.include_router(insights.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
