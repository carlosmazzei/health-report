"""Workout and Strength routes."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.models.database import FitbodSet, Workout, get_db
from backend.app.schemas.api import (
    ExerciseProgressionRow,
    StrengthDayRow,
    StrengthResponse,
    WorkoutRow,
)

router = APIRouter(prefix="/api", tags=["workouts"])


@router.get("/workouts", response_model=list[WorkoutRow])
def get_workouts(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Workout).filter(Workout.dataset_id == dataset_id)
    if start:
        q = q.filter(Workout.date >= start)
    if end:
        q = q.filter(Workout.date <= end)
    return q.order_by(Workout.date).all()


@router.get("/strength", response_model=StrengthResponse)
def get_strength(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(FitbodSet).filter(FitbodSet.dataset_id == dataset_id)
    if start:
        q = q.filter(FitbodSet.date >= start)
    if end:
        q = q.filter(FitbodSet.date <= end)
    sets = q.order_by(FitbodSet.date).all()

    if not sets:
        return StrengthResponse(daily=[], volume_by_muscle={})

    # Group by date
    by_date: dict[str, list] = defaultdict(list)
    for s in sets:
        by_date[s.date].append(s)

    daily_rows: list[StrengthDayRow] = []
    for date_str in sorted(by_date.keys()):
        day_sets = by_date[date_str]
        total_vol = sum(s.volume_kg or 0 for s in day_sets)
        max_e1rm = max((s.e1rm or 0 for s in day_sets), default=0)
        muscles = list({s.muscle_group for s in day_sets if s.muscle_group})
        daily_rows.append(StrengthDayRow(
            date=date_str,
            total_volume_kg=round(total_vol, 1),
            max_e1rm=round(max_e1rm, 1),
            total_sets=len(day_sets),
            muscle_groups=muscles,
        ))

    # Volume by muscle
    vol_by_muscle: dict[str, float] = defaultdict(float)
    for s in sets:
        if s.muscle_group and s.volume_kg:
            vol_by_muscle[s.muscle_group] += s.volume_kg

    vol_by_muscle = {k: round(v, 1) for k, v in sorted(vol_by_muscle.items(), key=lambda x: -x[1])}

    return StrengthResponse(daily=daily_rows, volume_by_muscle=vol_by_muscle)


@router.get("/strength/exercises", response_model=list[ExerciseProgressionRow])
def get_exercise_progression(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    top_n: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    q = db.query(FitbodSet).filter(FitbodSet.dataset_id == dataset_id)
    if start:
        q = q.filter(FitbodSet.date >= start)
    if end:
        q = q.filter(FitbodSet.date <= end)
    sets = q.order_by(FitbodSet.date).all()

    if not sets:
        return []

    # Count frequency per exercise
    freq: dict[str, int] = defaultdict(int)
    for s in sets:
        freq[s.exercise] += 1

    top_exercises = sorted(freq, key=freq.get, reverse=True)[:top_n]

    result: list[ExerciseProgressionRow] = []
    for exercise in top_exercises:
        ex_sets = [s for s in sets if s.exercise == exercise]
        # Group by date, take max e1rm and sum volume
        by_date: dict[str, dict] = {}
        for s in ex_sets:
            if s.date not in by_date:
                by_date[s.date] = {"e1rm": 0, "volume": 0}
            by_date[s.date]["e1rm"] = max(by_date[s.date]["e1rm"], s.e1rm or 0)
            by_date[s.date]["volume"] += s.volume_kg or 0

        dates_sorted = sorted(by_date.keys())
        result.append(ExerciseProgressionRow(
            exercise=exercise,
            dates=dates_sorted,
            e1rm=[round(by_date[d]["e1rm"], 1) for d in dates_sorted],
            volume=[round(by_date[d]["volume"], 1) for d in dates_sorted],
        ))

    return result
