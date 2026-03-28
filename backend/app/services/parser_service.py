"""Service layer wrapping existing health_report parsers and processor.

This module bridges the existing health_report package with the FastAPI backend,
handling file uploads, parsing, processing, and persisting to SQLite.
"""

from __future__ import annotations

import logging
import math
import shutil
import tempfile
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.models.database import DailyMetric, Dataset, FitbodSet, SessionLocal, Workout

logger = logging.getLogger(__name__)

# Column names that exist on the DailyMetric model (for dynamic assignment)
DAILY_METRIC_COLUMNS = {c.name for c in DailyMetric.__table__.columns} - {"id", "dataset_id", "date"}


def _update_progress(dataset_id: int, pct: int, stage: str) -> None:
    """Update progress on the dataset using a short-lived session."""
    s = SessionLocal()
    try:
        ds = s.query(Dataset).get(dataset_id)
        if ds:
            ds.progress_pct = pct
            ds.progress_stage = stage
            s.commit()
    finally:
        s.close()


def _safe_float(v) -> Optional[float]:
    """Convert a value to float, returning None for NaN/Inf."""
    if v is None:
        return None
    try:
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def process_upload(
    db: Session,
    dataset: Dataset,
    apple_health_path: Optional[str],
    fitbod_path: Optional[str],
) -> None:
    """Parse uploaded files and persist processed data to the database.

    This runs synchronously (called from a background thread). It uses the
    existing health_report parsers and processor, then stores everything in
    the SQLite database.
    """
    try:
        # Late imports so the heavy health_report package is only loaded when needed
        from health_report.parsers.apple_health import AppleHealthParser
        from health_report.parsers.fitbod import FitbodParser
        from health_report.processing.processor import DataProcessor

        _update_progress(dataset.id, 5, "Initializing parsers...")

        # Determine date range: parse all data (1970-2099) then let the frontend filter
        start_date = datetime(2000, 1, 1)
        end_date = datetime(2099, 12, 31)

        all_records: list = []
        all_sleep: list = []
        all_workouts: list = []
        fitbod_sets_raw: list = []

        # ── Parse Apple Health ─────────────────────────────────
        if apple_health_path:
            _update_progress(dataset.id, 10, "Parsing Apple Health export...")
            logger.info("Parsing Apple Health export: %s", apple_health_path)
            parser = AppleHealthParser()
            parsed = parser.parse(apple_health_path, start_date, end_date)
            all_records.extend(parsed.get("records", []))
            all_sleep.extend(parsed.get("sleep", []))
            all_workouts.extend(parsed.get("workouts", []))
            logger.info(
                "Apple Health parsed: %d records, %d sleep, %d workouts",
                len(parsed.get("records", [])),
                len(parsed.get("sleep", [])),
                len(parsed.get("workouts", [])),
            )
            _update_progress(dataset.id, 40, "Apple Health parsed successfully")

        # ── Parse Fitbod ───────────────────────────────────────
        if fitbod_path:
            _update_progress(dataset.id, 45, "Parsing Fitbod export...")
            logger.info("Parsing Fitbod CSV: %s", fitbod_path)
            parser_fb = FitbodParser()
            parsed_fb = parser_fb.parse(fitbod_path, start_date, end_date)
            all_workouts.extend(parsed_fb.get("workouts", []))

            # Also parse raw sets for strength detail
            fitbod_sets_raw = _parse_fitbod_sets(fitbod_path, start_date, end_date)
            logger.info("Fitbod parsed: %d workouts, %d raw sets", len(parsed_fb.get("workouts", [])), len(fitbod_sets_raw))
            _update_progress(dataset.id, 55, "Fitbod parsed successfully")

        if not all_records and not all_sleep and not all_workouts:
            dataset.status = "error"
            dataset.error_message = "No data found in uploaded files."
            db.commit()
            return

        # ── Determine actual date range from data ──────────────
        dates = []
        for r in all_records:
            dates.append(r.timestamp)
        for s in all_sleep:
            dates.append(s.end_time)
        for w in all_workouts:
            dates.append(w.start_time)

        if dates:
            actual_start = min(dates)
            actual_end = max(dates)
        else:
            actual_start = start_date
            actual_end = end_date

        # ── Process into daily metrics ─────────────────────────
        _update_progress(dataset.id, 60, "Building daily metrics...")
        logger.info("Processing data into daily metrics...")
        processor = DataProcessor(actual_start, actual_end)
        daily_metrics = processor.process(
            {"records": all_records, "sleep": all_sleep, "workouts": all_workouts}
        )

        df = daily_metrics.data
        logger.info("Processed %d days with %d columns", len(df), len(df.columns))

        # ── Persist daily metrics ──────────────────────────────
        _update_progress(dataset.id, 75, "Saving daily metrics to database...")
        metric_rows = []
        for date_idx, row in df.iterrows():
            dm = DailyMetric(dataset_id=dataset.id, date=str(date_idx.date()))
            for col in df.columns:
                if col in DAILY_METRIC_COLUMNS:
                    setattr(dm, col, _safe_float(row.get(col)))
            metric_rows.append(dm)

        db.bulk_save_objects(metric_rows)
        db.commit()

        # ── Persist workouts ───────────────────────────────────
        _update_progress(dataset.id, 85, "Saving workouts to database...")
        workout_rows = []
        for w in all_workouts:
            wr = Workout(
                dataset_id=dataset.id,
                date=str(w.start_time.date()),
                workout_type=w.workout_type,
                duration_min=_safe_float(w.duration_min),
                calories=_safe_float(w.calories),
                distance_km=_safe_float(w.distance_km),
                avg_hr=_safe_float(w.stats.get("avg_hr")) if w.stats else None,
                max_hr=_safe_float(w.stats.get("max_hr")) if w.stats else None,
            )
            workout_rows.append(wr)
        db.bulk_save_objects(workout_rows)
        db.commit()

        # ── Persist Fitbod sets ────────────────────────────────
        if fitbod_sets_raw:
            _update_progress(dataset.id, 90, "Saving strength data to database...")
            set_rows = []
            for s in fitbod_sets_raw:
                sr = FitbodSet(
                    dataset_id=dataset.id,
                    date=s["date"],
                    exercise=s["exercise"],
                    muscle_group=s.get("muscle_group", "Other"),
                    weight_kg=_safe_float(s.get("weight_kg")),
                    reps=_safe_float(s.get("reps")),
                    volume_kg=_safe_float(s.get("volume_kg")),
                    e1rm=_safe_float(s.get("e1rm")),
                    duration_s=_safe_float(s.get("duration_s")),
                )
                set_rows.append(sr)
            db.bulk_save_objects(set_rows)
            db.commit()

        # ── Update dataset metadata ────────────────────────────
        _update_progress(dataset.id, 95, "Finalizing...")
        # Re-fetch dataset since we committed earlier
        dataset = db.query(Dataset).get(dataset.id)
        dataset.status = "ready"
        dataset.progress_pct = 100
        dataset.progress_stage = "Complete"
        dataset.start_date = str(actual_start.date())
        dataset.end_date = str(actual_end.date())
        dataset.record_count = len(all_records)
        dataset.sleep_count = len(all_sleep)
        dataset.workout_count = len(all_workouts)

        db.commit()
        logger.info("Dataset %d processed and saved successfully.", dataset.id)

    except Exception as exc:
        logger.error("Error processing dataset %d: %s", dataset.id, exc)
        logger.error(traceback.format_exc())
        try:
            ds = db.query(Dataset).get(dataset.id)
            if ds:
                ds.status = "error"
                ds.error_message = str(exc)[:500]
                db.commit()
        except Exception:
            pass


def _parse_fitbod_sets(
    csv_path: str, start_date: datetime, end_date: datetime
) -> List[Dict]:
    """Parse Fitbod CSV into individual sets (not grouped into workouts).

    Re-uses the FitbodParser's internal row parsing but collects all sets.
    """
    from health_report.parsers.fitbod import FitbodParser

    parser = FitbodParser()
    import csv

    sets: list = []
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                reader.fieldnames = [col.strip() for col in reader.fieldnames]
            for line_number, row in enumerate(reader, 1):
                try:
                    result = parser._parse_row(row, start_date, end_date, csv_path, line_number)
                    if result:
                        sets.append({
                            "date": str(result["date"].date()),
                            "exercise": result["exercise"],
                            "muscle_group": result["muscle_group"],
                            "weight_kg": result["weight_kg"],
                            "reps": result["reps"],
                            "volume_kg": result["volume_kg"],
                            "e1rm": result["e1rm"],
                            "duration_s": result["duration_s"],
                        })
                except Exception:
                    continue
    except Exception as exc:
        logger.warning("Could not parse Fitbod sets: %s", exc)

    return sets
