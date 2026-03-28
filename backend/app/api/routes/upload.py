"""Upload route – handles Apple Health ZIP + Fitbod CSV uploads."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import tempfile
import threading
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.models.database import Dataset, SessionLocal, get_db
from backend.app.schemas.api import DatasetOut, UploadResponse
from backend.app.services.parser_service import process_upload

router = APIRouter(prefix="/api", tags=["upload"])
logger = logging.getLogger(__name__)

UPLOAD_DIR = Path(tempfile.gettempdir()) / "health_report_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload", response_model=UploadResponse)
async def upload_files(
    apple_health: UploadFile = File(None),
    fitbod: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    """Upload Apple Health export (ZIP) and/or Fitbod CSV.

    Processing runs in a background thread so the response returns immediately.
    Poll ``GET /api/datasets/{id}/status`` to check progress.
    """
    if apple_health is None and fitbod is None:
        raise HTTPException(status_code=400, detail="At least one file must be uploaded.")

    # Save uploads to temp dir
    apple_path = None
    fitbod_path = None

    ds_name_parts = []

    if apple_health and apple_health.filename:
        dest = UPLOAD_DIR / f"ah_{apple_health.filename}"
        with open(dest, "wb") as f:
            shutil.copyfileobj(apple_health.file, f)
        apple_path = str(dest)
        ds_name_parts.append("Apple Health")

    if fitbod and fitbod.filename:
        dest = UPLOAD_DIR / f"fb_{fitbod.filename}"
        with open(dest, "wb") as f:
            shutil.copyfileobj(fitbod.file, f)
        fitbod_path = str(dest)
        ds_name_parts.append("Fitbod")

    # Create dataset record
    dataset = Dataset(name=" + ".join(ds_name_parts) if ds_name_parts else "Upload", status="processing")
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    dataset_id = dataset.id

    # Process in background thread
    def _bg():
        from backend.app.models.database import SessionLocal

        session = SessionLocal()
        try:
            ds = session.query(Dataset).get(dataset_id)
            if ds:
                process_upload(session, ds, apple_path, fitbod_path)
        finally:
            session.close()

    thread = threading.Thread(target=_bg, daemon=True)
    thread.start()

    return UploadResponse(
        dataset_id=dataset_id,
        status="processing",
        message="Upload received. Processing in background.",
    )


@router.get("/datasets", response_model=list[DatasetOut])
def list_datasets(db: Session = Depends(get_db)):
    return db.query(Dataset).order_by(Dataset.created_at.desc()).all()


@router.get("/datasets/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    ds = db.query(Dataset).get(dataset_id)
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return ds


@router.delete("/datasets/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    ds = db.query(Dataset).get(dataset_id)
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    db.delete(ds)
    db.commit()
    return {"ok": True}


@router.get("/datasets/{dataset_id}/progress")
async def dataset_progress_sse(dataset_id: int):
    """Server-Sent Events stream for processing progress.

    Sends JSON events with {pct, stage, status} every second until
    the dataset reaches 'ready' or 'error'.
    """

    async def event_stream():
        last_pct = -1
        last_stage = ""
        ticks = 0
        while True:
            db = SessionLocal()
            try:
                db.expire_all()
                ds = db.query(Dataset).get(dataset_id)
                if not ds:
                    yield f"data: {json.dumps({'error': 'not_found'})}\n\n"
                    return

                pct = ds.progress_pct or 0
                stage = ds.progress_stage or ""
                status = ds.status or "processing"

                payload = {
                    "pct": pct,
                    "stage": stage,
                    "status": status,
                }

                # Send on any change, or as heartbeat every 5 ticks
                changed = pct != last_pct or stage != last_stage
                if changed or ticks % 5 == 0 or status in ("ready", "error"):
                    yield f"data: {json.dumps(payload)}\n\n"
                    last_pct = pct
                    last_stage = stage

                if status in ("ready", "error"):
                    return
            finally:
                db.close()

            ticks += 1
            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
