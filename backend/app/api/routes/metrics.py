"""Metrics routes – serve daily metrics for the dashboard charts."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.models.database import DailyMetric, Workout, get_db
from backend.app.schemas.api import (
    BodyCompResponse,
    MetricsResponse,
    RecoveryResponse,
    RunningResponse,
    SleepResponse,
    TrainingLoadResponse,
    WellnessResponse,
    WorkoutRow,
)

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


def _query_rows(
    db: Session,
    dataset_id: int,
    start: Optional[str],
    end: Optional[str],
) -> list[DailyMetric]:
    q = db.query(DailyMetric).filter(DailyMetric.dataset_id == dataset_id)
    if start:
        q = q.filter(DailyMetric.date >= start)
    if end:
        q = q.filter(DailyMetric.date <= end)
    return q.order_by(DailyMetric.date).all()


def _col_values(rows: list[DailyMetric], attr: str) -> list[Optional[float]]:
    return [getattr(r, attr, None) for r in rows]


# ── Generic daily ──────────────────────────────────────────────────
@router.get("/daily", response_model=MetricsResponse)
def get_daily_metrics(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    if not rows:
        return MetricsResponse(dates=[], series={})

    dates = [r.date for r in rows]
    # Build series for all non-null columns
    columns = [c.name for c in DailyMetric.__table__.columns if c.name not in ("id", "dataset_id", "date")]
    series = {}
    for col in columns:
        vals = _col_values(rows, col)
        if any(v is not None for v in vals):
            series[col] = vals

    return MetricsResponse(dates=dates, series=series)


# ── Body Composition ───────────────────────────────────────────────
@router.get("/body-comp", response_model=BodyCompResponse)
def get_body_comp(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return BodyCompResponse(
        dates=[r.date for r in rows],
        weight_kg=_col_values(rows, "weight_kg"),
        body_fat_pct=_col_values(rows, "body_fat_pct"),
        lean_mass_kg=_col_values(rows, "lean_mass_kg"),
        muscle_mass_kg=_col_values(rows, "muscle_mass_kg"),
        weight_kg_7d=_col_values(rows, "weight_kg_7d"),
        body_fat_pct_7d=_col_values(rows, "body_fat_pct_7d"),
        lean_mass_kg_7d=_col_values(rows, "lean_mass_kg_7d"),
        water_pct=_col_values(rows, "water_pct"),
        seg_muscle_l_arm=_col_values(rows, "seg_muscle_l_arm"),
        seg_muscle_r_arm=_col_values(rows, "seg_muscle_r_arm"),
        seg_muscle_trunk=_col_values(rows, "seg_muscle_trunk"),
        seg_muscle_l_leg=_col_values(rows, "seg_muscle_l_leg"),
        seg_muscle_r_leg=_col_values(rows, "seg_muscle_r_leg"),
    )


# ── Recovery ───────────────────────────────────────────────────────
@router.get("/recovery", response_model=RecoveryResponse)
def get_recovery(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return RecoveryResponse(
        dates=[r.date for r in rows],
        rhr=_col_values(rows, "rhr"),
        hrv=_col_values(rows, "hrv"),
        vo2max=_col_values(rows, "vo2max"),
        wrist_temp_delta=_col_values(rows, "wrist_temp_delta"),
        hr_recovery=_col_values(rows, "hr_recovery"),
        rhr_7d=_col_values(rows, "rhr_7d"),
        hrv_7d=_col_values(rows, "hrv_7d"),
        vo2max_7d=_col_values(rows, "vo2max_7d"),
    )


# ── Sleep ──────────────────────────────────────────────────────────
@router.get("/sleep", response_model=SleepResponse)
def get_sleep(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return SleepResponse(
        dates=[r.date for r in rows],
        sleep_rem_min=_col_values(rows, "sleep_rem_min"),
        sleep_core_min=_col_values(rows, "sleep_core_min"),
        sleep_deep_min=_col_values(rows, "sleep_deep_min"),
        sleep_awake_min=_col_values(rows, "sleep_awake_min"),
        sleep_total_min=_col_values(rows, "sleep_total_min"),
        sleep_efficiency=_col_values(rows, "sleep_efficiency"),
        sleep_total_min_7d=_col_values(rows, "sleep_total_min_7d"),
        sleep_efficiency_7d=_col_values(rows, "sleep_efficiency_7d"),
    )


# ── Training Load ──────────────────────────────────────────────────
@router.get("/training-load", response_model=TrainingLoadResponse)
def get_training_load(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return TrainingLoadResponse(
        dates=[r.date for r in rows],
        workout_load=_col_values(rows, "workout_load"),
        acwr_acute=_col_values(rows, "acwr_acute"),
        acwr_chronic=_col_values(rows, "acwr_chronic"),
        acwr=_col_values(rows, "acwr"),
    )


# ── Running Form ───────────────────────────────────────────────────
@router.get("/running", response_model=RunningResponse)
def get_running(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return RunningResponse(
        dates=[r.date for r in rows],
        run_power_w=_col_values(rows, "run_power_w"),
        run_cadence_spm=_col_values(rows, "run_cadence_spm"),
        run_stride_m=_col_values(rows, "run_stride_m"),
        run_vert_osc_cm=_col_values(rows, "run_vert_osc_cm"),
        run_gct_ms=_col_values(rows, "run_gct_ms"),
        run_form_score=_col_values(rows, "run_form_score"),
    )


# ── Wellness ───────────────────────────────────────────────────────
@router.get("/wellness", response_model=WellnessResponse)
def get_wellness(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = _query_rows(db, dataset_id, start, end)
    return WellnessResponse(
        dates=[r.date for r in rows],
        steps=_col_values(rows, "steps"),
        active_cal=_col_values(rows, "active_cal"),
        exercise_min=_col_values(rows, "exercise_min"),
        stand_min=_col_values(rows, "stand_min"),
        daylight_min=_col_values(rows, "daylight_min"),
        mindful_min=_col_values(rows, "mindful_min"),
        flights=_col_values(rows, "flights"),
    )
