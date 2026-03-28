"""Metrics endpoints — daily data with date filtering."""

from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from backend.models import MetricsSummary, SummaryResponse
from backend.storage import get_session

router = APIRouter()


def _nan_to_none(val):
    """Convert NaN/inf to None for JSON serialization."""
    if val is None:
        return None
    try:
        if np.isnan(val) or np.isinf(val):
            return None
    except (TypeError, ValueError):
        pass
    return round(float(val), 4)


@router.get("/date-range")
def get_date_range():
    """Return the available date range from uploaded data."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded. Upload files first.")
    return {"start": session.start_date, "end": session.end_date}


@router.get("/metrics")
def get_metrics(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    """Return daily metrics as a list of date-keyed records."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded. Upload files first.")

    df = session.daily_df.copy()

    # Filter by date range
    if start:
        df = df[df.index >= start]
    if end:
        df = df[df.index <= end]

    # Convert to records, replacing NaN with None
    records = []
    for date, row in df.iterrows():
        record = {"date": str(date.date())}
        for col, val in row.items():
            record[col] = _nan_to_none(val)
        records.append(record)

    return records


@router.get("/metrics/summary")
def get_metrics_summary(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> SummaryResponse:
    """Return summary statistics for key metrics."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded. Upload files first.")

    df = session.daily_df.copy()
    if start:
        df = df[df.index >= start]
    if end:
        df = df[df.index <= end]

    key_metrics = [
        "weight_kg", "body_fat_pct", "lean_mass_kg", "muscle_mass_kg",
        "rhr", "hrv", "vo2max", "sleep_total_min", "sleep_efficiency",
        "steps", "active_cal", "acwr", "run_form_score",
    ]

    summaries = []
    for metric in key_metrics:
        if metric not in df.columns:
            continue

        series = df[metric].dropna()
        if len(series) == 0:
            continue

        # Split into halves for delta calculation
        mid = len(series) // 2
        first_half = series.iloc[:mid] if mid > 0 else series
        second_half = series.iloc[mid:] if mid > 0 else series

        current = series.iloc[-1] if len(series) > 0 else None
        previous = series.iloc[0] if len(series) > 0 else None
        delta = (current - previous) if current is not None and previous is not None else None
        delta_pct = (delta / abs(previous) * 100) if delta is not None and previous and previous != 0 else None

        summaries.append(MetricsSummary(
            metric=metric,
            current=_nan_to_none(current),
            previous=_nan_to_none(previous),
            delta=_nan_to_none(delta),
            delta_pct=_nan_to_none(delta_pct),
            avg=_nan_to_none(series.mean()),
            min_val=_nan_to_none(series.min()),
            max_val=_nan_to_none(series.max()),
        ))

    return SummaryResponse(
        period={
            "start": start or session.start_date,
            "end": end or session.end_date,
        },
        summaries=summaries,
    )
