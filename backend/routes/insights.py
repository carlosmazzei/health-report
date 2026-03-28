"""Insights endpoint — text summary generation."""

from typing import Any, Dict, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from backend.storage import get_session

router = APIRouter()


def _safe_val(val):
    """Convert numpy types to Python native for JSON."""
    if val is None:
        return None
    try:
        if np.isnan(val) or np.isinf(val):
            return None
    except (TypeError, ValueError):
        pass
    return round(float(val), 2)


@router.get("/insights")
def get_insights(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """Generate text insights for the selected period."""
    session = get_session()
    if not session:
        raise HTTPException(404, "No data uploaded.")

    df = session.daily_df.copy()
    if start:
        df = df[df.index >= start]
    if end:
        df = df[df.index <= end]

    insights = {"period": {"start": start or session.start_date, "end": end or session.end_date}}

    # Body composition insights
    if "weight_kg" in df.columns:
        w = df["weight_kg"].dropna()
        if len(w) >= 2:
            insights["body_composition"] = {
                "weight_start": _safe_val(w.iloc[0]),
                "weight_end": _safe_val(w.iloc[-1]),
                "weight_delta": _safe_val(w.iloc[-1] - w.iloc[0]),
            }

    if "lean_mass_kg" in df.columns:
        lm = df["lean_mass_kg"].dropna()
        if len(lm) >= 2:
            insights.setdefault("body_composition", {}).update({
                "lean_mass_start": _safe_val(lm.iloc[0]),
                "lean_mass_end": _safe_val(lm.iloc[-1]),
                "lean_mass_delta": _safe_val(lm.iloc[-1] - lm.iloc[0]),
            })

    if "body_fat_pct" in df.columns:
        bf = df["body_fat_pct"].dropna()
        if len(bf) >= 2:
            insights.setdefault("body_composition", {}).update({
                "body_fat_start": _safe_val(bf.iloc[0] * 100),
                "body_fat_end": _safe_val(bf.iloc[-1] * 100),
                "body_fat_delta": _safe_val((bf.iloc[-1] - bf.iloc[0]) * 100),
            })

    # Recovery insights
    for metric in ["rhr", "hrv", "vo2max"]:
        if metric in df.columns:
            s = df[metric].dropna()
            if len(s) >= 2:
                insights.setdefault("recovery", {})[metric] = {
                    "avg": _safe_val(s.mean()),
                    "trend": "improving" if (
                        (metric == "rhr" and s.iloc[-1] < s.iloc[0]) or
                        (metric != "rhr" and s.iloc[-1] > s.iloc[0])
                    ) else "declining",
                    "delta": _safe_val(s.iloc[-1] - s.iloc[0]),
                }

    # Sleep insights
    if "sleep_total_min" in df.columns:
        sl = df["sleep_total_min"].dropna()
        if len(sl) > 0:
            insights["sleep"] = {
                "avg_hours": _safe_val(sl.mean() / 60),
                "avg_efficiency": _safe_val(
                    df["sleep_efficiency"].dropna().mean()
                ) if "sleep_efficiency" in df.columns else None,
            }

    # Training load
    if "acwr" in df.columns:
        acwr = df["acwr"].dropna()
        if len(acwr) > 0:
            optimal_days = int(((acwr >= 0.8) & (acwr <= 1.3)).sum())
            insights["training"] = {
                "avg_acwr": _safe_val(acwr.mean()),
                "optimal_days": optimal_days,
                "total_days": len(acwr),
            }

    return insights
