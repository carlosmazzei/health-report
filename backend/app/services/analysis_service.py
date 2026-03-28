"""Analysis service – produces trends, recomp status, and correlations.

Operates purely on data already stored in the DB (no file I/O).
"""

from __future__ import annotations

import logging
import math
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats as sp_stats
from sqlalchemy.orm import Session

from backend.app.models.database import DailyMetric, FitbodSet
from backend.app.schemas.api import (
    AnalysisSummary,
    CorrelationPair,
    CorrelationsResponse,
    RecompStatus,
    TrendOut,
)

logger = logging.getLogger(__name__)

TREND_METRICS = [
    ("rhr", "bpm/month", True),     # lower is better
    ("hrv", "ms/month", False),      # higher is better
    ("vo2max", "ml/kg/min/month", False),
    ("hr_recovery", "bpm/month", False),
    ("weight_kg", "kg/month", None),  # depends on goal
    ("body_fat_pct", "%/month", True),
    ("lean_mass_kg", "kg/month", False),
    ("muscle_mass_kg", "kg/month", False),
    ("sleep_total_min", "min/month", False),
    ("sleep_efficiency", "%/month", False),
    ("steps", "steps/month", False),
    ("active_cal", "cal/month", False),
]

CORRELATION_METRICS = [
    "rhr", "hrv", "vo2max", "sleep_total_min", "sleep_efficiency",
    "steps", "active_cal", "workout_load", "body_fat_pct", "lean_mass_kg",
    "weight_kg",
]


def _safe(v) -> Optional[float]:
    if v is None:
        return None
    try:
        f = float(v)
        return None if (math.isnan(f) or math.isinf(f)) else round(f, 4)
    except (TypeError, ValueError):
        return None


def _query_daily_df(
    db: Session, dataset_id: int, start: Optional[str], end: Optional[str]
) -> pd.DataFrame:
    """Load daily metrics from DB into a DataFrame."""
    q = db.query(DailyMetric).filter(DailyMetric.dataset_id == dataset_id)
    if start:
        q = q.filter(DailyMetric.date >= start)
    if end:
        q = q.filter(DailyMetric.date <= end)
    rows = q.order_by(DailyMetric.date).all()

    if not rows:
        return pd.DataFrame()

    data = []
    for r in rows:
        d: dict = {"date": r.date}
        for col in DailyMetric.__table__.columns:
            if col.name not in ("id", "dataset_id", "date"):
                d[col.name] = getattr(r, col.name, None)
        data.append(d)

    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"])
    df.set_index("date", inplace=True)
    return df


def compute_trend(series: pd.Series) -> Optional[TrendOut]:
    """Compute linear regression trend for a metric series."""
    clean = series.dropna()
    if len(clean) < 14:
        return None

    x = (clean.index - clean.index[0]).days.values.astype(float)
    y = clean.values.astype(float)

    slope, intercept, r_value, p_value, std_err = sp_stats.linregress(x, y)

    baseline = float(clean.iloc[:30].mean()) if len(clean) >= 30 else float(clean.iloc[:7].mean())
    current = float(clean.iloc[-30:].mean()) if len(clean) >= 30 else float(clean.iloc[-7:].mean())

    rate_per_month = slope * 30.0
    pct_change = ((current - baseline) / abs(baseline) * 100) if baseline != 0 else 0.0

    if abs(pct_change) < 2 or p_value > 0.1:
        direction = "stable"
    elif rate_per_month > 0:
        direction = "improving"
    else:
        direction = "declining"

    return TrendOut(
        metric=series.name,
        direction=direction,
        rate_per_month=round(rate_per_month, 4),
        percent_change=round(pct_change, 2),
        p_value=round(p_value, 6),
        baseline=round(baseline, 2),
        current=round(current, 2),
    )


def analyze_trends(
    db: Session, dataset_id: int, start: Optional[str] = None, end: Optional[str] = None
) -> List[TrendOut]:
    df = _query_daily_df(db, dataset_id, start, end)
    if df.empty:
        return []

    trends = []
    for metric_name, unit, lower_better in TREND_METRICS:
        if metric_name in df.columns:
            t = compute_trend(df[metric_name])
            if t:
                # Adjust direction semantics for metrics where lower=better
                if lower_better is True and t.direction != "stable":
                    t.direction = "improving" if t.rate_per_month < 0 else "declining"
                trends.append(t)
    return trends


def analyze_recomp(
    db: Session, dataset_id: int, start: Optional[str] = None, end: Optional[str] = None,
    bf_goal: Optional[float] = None,
) -> Optional[RecompStatus]:
    df = _query_daily_df(db, dataset_id, start, end)
    if df.empty:
        return None

    required = ["weight_kg", "body_fat_pct", "lean_mass_kg"]
    for m in required:
        if m not in df.columns or df[m].dropna().empty:
            return None

    w = df["weight_kg"].dropna()
    bf = df["body_fat_pct"].dropna()
    lm = df["lean_mass_kg"].dropna()

    if len(w) < 7 or len(bf) < 7 or len(lm) < 7:
        return None

    # Deltas
    w_first = float(w.iloc[:7].mean())
    w_last = float(w.iloc[-7:].mean())
    bf_first = float(bf.iloc[:7].mean())
    bf_last = float(bf.iloc[-7:].mean())
    lm_first = float(lm.iloc[:7].mean())
    lm_last = float(lm.iloc[-7:].mean())

    delta_w = w_last - w_first
    delta_bf = bf_last - bf_first
    delta_lm = lm_last - lm_first

    # Recomp detection: lean mass up AND (body fat down or stable)
    is_recomp = delta_lm > 0.1 and delta_bf <= 0.005

    # Score 0-100
    score = 50.0
    if delta_lm > 0:
        score += min(delta_lm * 10, 25)  # up to +25 for lean gain
    else:
        score += max(delta_lm * 10, -25)
    if delta_bf < 0:
        score += min(abs(delta_bf) * 500, 25)  # up to +25 for fat loss
    else:
        score -= min(delta_bf * 500, 25)
    score = max(0.0, min(100.0, score))

    lean_mass_ratio = delta_lm / delta_w if abs(delta_w) > 0.01 else 0.0

    # Projection: days to BF goal
    days_to_goal = None
    if bf_goal is not None and delta_bf != 0:
        bf_trend = compute_trend(bf)
        if bf_trend and bf_trend.rate_per_month != 0 and bf_last > bf_goal:
            remaining = bf_last - bf_goal
            months_needed = remaining / abs(bf_trend.rate_per_month)
            days_to_goal = round(months_needed * 30, 0)

    # Projected lean mass in 3 months
    lm_trend = compute_trend(lm)
    projected_3m = None
    if lm_trend and lm_trend.rate_per_month > 0:
        projected_3m = round(lm_last + lm_trend.rate_per_month * 3, 2)

    return RecompStatus(
        is_recomposition=is_recomp,
        score=round(score, 1),
        lean_mass_delta_kg=round(delta_lm, 3),
        body_fat_delta_pct=round(delta_bf, 4),
        weight_delta_kg=round(delta_w, 3),
        lean_mass_ratio=round(lean_mass_ratio, 3),
        days_to_goal_bf=days_to_goal,
        projected_lean_3m_kg=projected_3m,
    )


def analyze_correlations(
    db: Session, dataset_id: int, start: Optional[str] = None, end: Optional[str] = None,
) -> CorrelationsResponse:
    df = _query_daily_df(db, dataset_id, start, end)
    available = [m for m in CORRELATION_METRICS if m in df.columns and df[m].dropna().shape[0] > 14]

    if len(available) < 2:
        return CorrelationsResponse(labels=[], matrix=[], significant=[])

    sub = df[available].dropna(how="all")
    corr_matrix = sub.corr(method="pearson")
    matrix_values = corr_matrix.values.tolist()
    # Replace NaN with None
    matrix_clean = [
        [_safe(v) for v in row]
        for row in matrix_values
    ]

    # Find significant pairs
    significant: list[CorrelationPair] = []
    for i, m1 in enumerate(available):
        for j, m2 in enumerate(available):
            if j <= i:
                continue
            pair = sub[[m1, m2]].dropna()
            if len(pair) < 14:
                continue
            r, p = sp_stats.pearsonr(pair[m1], pair[m2])
            if p < 0.05 and abs(r) > 0.3:
                significant.append(CorrelationPair(
                    metric1=m1, metric2=m2, r=round(r, 4), p_value=round(p, 6)
                ))

    significant.sort(key=lambda c: abs(c.r), reverse=True)

    return CorrelationsResponse(
        labels=available,
        matrix=matrix_clean,
        significant=significant[:20],
    )


def generate_summary(
    db: Session, dataset_id: int, start: Optional[str] = None, end: Optional[str] = None,
) -> AnalysisSummary:
    trends = analyze_trends(db, dataset_id, start, end)
    recomp = analyze_recomp(db, dataset_id, start, end)

    # Simple scoring
    score = 50.0
    improvements = []
    declines = []
    for t in trends:
        if t.direction == "improving":
            score += 5
            improvements.append(t.metric)
        elif t.direction == "declining":
            score -= 3
            declines.append(t.metric)
    score = max(0, min(100, score))

    def _rate(items: list, label: str) -> str:
        count = sum(1 for t in trends if t.metric in items and t.direction == "improving")
        if count >= 2:
            return "Excellent"
        elif count >= 1:
            return "Good"
        return "Needs Improvement"

    fitness_metrics = ["rhr", "hrv", "vo2max", "hr_recovery"]
    body_metrics = ["weight_kg", "body_fat_pct", "lean_mass_kg", "muscle_mass_kg"]
    strength_metrics = ["active_cal", "workout_load"]

    recommendations: list[str] = []
    if recomp and recomp.is_recomposition:
        recommendations.append("You're in body recomposition! Keep current training and nutrition.")
    if any(t.metric == "sleep_total_min" and t.direction == "declining" for t in trends):
        recommendations.append("Sleep duration is declining. Aim for 7-9 hours consistently.")
    if any(t.metric == "body_fat_pct" and t.direction == "declining" for t in trends):
        recommendations.append("Body fat trending down. Ensure adequate protein intake (1.6-2.2g/kg).")
    if any(t.metric == "lean_mass_kg" and t.direction == "improving" for t in trends):
        recommendations.append("Lean mass increasing. Progressive overload is working.")
    if not recommendations:
        recommendations.append("Upload more data for personalized recommendations.")

    return AnalysisSummary(
        overall_score=round(score, 1),
        fitness_rating=_rate(fitness_metrics, "Fitness"),
        body_comp_rating=_rate(body_metrics, "Body Comp"),
        strength_rating=_rate(strength_metrics, "Strength"),
        most_improved=improvements[0] if improvements else "N/A",
        needs_attention=declines[0] if declines else "N/A",
        recommendations=recommendations,
        trends=trends,
        recomp=recomp,
    )
