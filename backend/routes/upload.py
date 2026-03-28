"""Upload endpoint — parse Apple Health ZIP + optional Fitbod CSV."""

import shutil
import tempfile
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.models import UploadResponse
from backend.services.parser_service import parse_and_process
from backend.storage import store_session

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_files(
    apple_health_zip: UploadFile = File(...),
    fitbod_csv: Optional[UploadFile] = File(None),
    start_date: str = Form(...),
    end_date: str = Form(...),
):
    """Upload and parse health data files."""
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "Invalid date format. Use YYYY-MM-DD.")

    # Save uploads to temp files
    tmp_dir = tempfile.mkdtemp()
    try:
        zip_path = f"{tmp_dir}/export.zip"
        with open(zip_path, "wb") as f:
            shutil.copyfileobj(apple_health_zip.file, f)

        fitbod_path = None
        if fitbod_csv:
            fitbod_path = f"{tmp_dir}/fitbod.csv"
            with open(fitbod_path, "wb") as f:
                shutil.copyfileobj(fitbod_csv.file, f)

        # Parse and process
        daily_df, workout_df, fitbod_df = parse_and_process(
            zip_path=zip_path,
            start_date=start,
            end_date=end,
            fitbod_path=fitbod_path,
        )

        # Store in session
        session_id = store_session(
            daily_df=daily_df,
            workout_df=workout_df,
            fitbod_df=fitbod_df,
            start_date=start_date,
            end_date=end_date,
        )

        # Build response
        metrics_available = [
            col for col in daily_df.columns if not col.endswith("_7d")
        ]

        date_range = {
            "start": str(daily_df.index.min().date())
            if len(daily_df) > 0
            else start_date,
            "end": str(daily_df.index.max().date())
            if len(daily_df) > 0
            else end_date,
        }

        return UploadResponse(
            session_id=session_id,
            date_range=date_range,
            metrics_available=sorted(metrics_available),
            row_count=len(daily_df),
        )

    except Exception as e:
        raise HTTPException(500, f"Error processing files: {str(e)}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
