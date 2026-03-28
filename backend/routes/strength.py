"""Strength training endpoints — Fitbod data, progressive overload."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from backend.storage import get_session

router = APIRouter()


@router.get("/strength")
def get_strength_data(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    """Return Fitbod processed data."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded.")

    if session.fitbod_df is None or session.fitbod_df.empty:
        return []

    df = session.fitbod_df.copy()
    if start:
        df = df[df["date"] >= start]
    if end:
        df = df[df["date"] <= end]

    return df.replace({np.nan: None}).to_dict(orient="records")


@router.get("/strength/progression")
def get_strength_progression(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    """Return week-over-week volume progression by muscle group."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded.")

    if session.fitbod_df is None or session.fitbod_df.empty:
        return []

    df = session.fitbod_df.copy()
    if start:
        df = df[df["date"] >= start]
    if end:
        df = df[df["date"] <= end]

    if "muscle_group" not in df.columns or "volume_kg" not in df.columns:
        return []

    # Convert dates and group by week + muscle group
    df["date"] = pd.to_datetime(df["date"])
    df["week"] = df["date"].dt.to_period("W").dt.start_time.dt.strftime("%Y-%m-%d")

    weekly = df.groupby(["week", "muscle_group"])["volume_kg"].sum().reset_index()

    results = []
    for mg in weekly["muscle_group"].unique():
        mg_data = weekly[weekly["muscle_group"] == mg].sort_values("week")
        for i, row in mg_data.iterrows():
            prev_vol = mg_data["volume_kg"].shift(1).loc[i]
            change_pct = (
                ((row["volume_kg"] - prev_vol) / prev_vol * 100)
                if pd.notna(prev_vol) and prev_vol > 0
                else None
            )
            results.append({
                "muscle_group": row["muscle_group"],
                "week": row["week"],
                "volume": round(row["volume_kg"], 1),
                "prev_volume": round(prev_vol, 1) if pd.notna(prev_vol) else None,
                "change_pct": round(change_pct, 1) if change_pct is not None else None,
            })

    return results
