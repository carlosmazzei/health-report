"""Workout endpoints."""

from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from backend.storage import get_session

router = APIRouter()


@router.get("/workouts")
def get_workouts(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    """Return workout sessions."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded.")

    df = session.workout_df.copy()
    if df.empty:
        return []

    if start:
        df = df[df["date"] >= start]
    if end:
        df = df[df["date"] <= end]

    return df.replace({np.nan: None}).to_dict(orient="records")
