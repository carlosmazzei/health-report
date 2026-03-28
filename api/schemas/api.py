"""Pydantic response schemas for the Health Report API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


# ── Dataset ────────────────────────────────────────────────────────
class DatasetOut(BaseModel):
    id: int
    name: str
    created_at: datetime
    status: str
    progress_pct: int = 0
    progress_stage: str = ""
    error_message: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    record_count: int = 0
    sleep_count: int = 0
    workout_count: int = 0

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    dataset_id: int
    status: str
    message: str


# ── Daily metrics ──────────────────────────────────────────────────
class DailyMetricRow(BaseModel):
    """A single day of metrics – dynamic keys."""

    date: str
    values: Dict[str, Optional[float]]


class MetricsResponse(BaseModel):
    dates: List[str]
    series: Dict[str, List[Optional[float]]]


# ── Body composition ───────────────────────────────────────────────
class BodyCompResponse(BaseModel):
    dates: List[str]
    weight_kg: List[Optional[float]]
    body_fat_pct: List[Optional[float]]
    lean_mass_kg: List[Optional[float]]
    muscle_mass_kg: List[Optional[float]]
    weight_kg_7d: List[Optional[float]]
    body_fat_pct_7d: List[Optional[float]]
    lean_mass_kg_7d: List[Optional[float]]
    water_pct: List[Optional[float]]
    # Segmental
    seg_muscle_l_arm: List[Optional[float]]
    seg_muscle_r_arm: List[Optional[float]]
    seg_muscle_trunk: List[Optional[float]]
    seg_muscle_l_leg: List[Optional[float]]
    seg_muscle_r_leg: List[Optional[float]]


# ── Recovery ───────────────────────────────────────────────────────
class RecoveryResponse(BaseModel):
    dates: List[str]
    rhr: List[Optional[float]]
    hrv: List[Optional[float]]
    vo2max: List[Optional[float]]
    wrist_temp_delta: List[Optional[float]]
    hr_recovery: List[Optional[float]]
    rhr_7d: List[Optional[float]]
    hrv_7d: List[Optional[float]]
    vo2max_7d: List[Optional[float]]


# ── Sleep ──────────────────────────────────────────────────────────
class SleepResponse(BaseModel):
    dates: List[str]
    sleep_rem_min: List[Optional[float]]
    sleep_core_min: List[Optional[float]]
    sleep_deep_min: List[Optional[float]]
    sleep_awake_min: List[Optional[float]]
    sleep_total_min: List[Optional[float]]
    sleep_efficiency: List[Optional[float]]
    sleep_total_min_7d: List[Optional[float]]
    sleep_efficiency_7d: List[Optional[float]]


# ── Training load ──────────────────────────────────────────────────
class TrainingLoadResponse(BaseModel):
    dates: List[str]
    workout_load: List[Optional[float]]
    acwr_acute: List[Optional[float]]
    acwr_chronic: List[Optional[float]]
    acwr: List[Optional[float]]


# ── Running ────────────────────────────────────────────────────────
class RunningResponse(BaseModel):
    dates: List[str]
    run_power_w: List[Optional[float]]
    run_cadence_spm: List[Optional[float]]
    run_stride_m: List[Optional[float]]
    run_vert_osc_cm: List[Optional[float]]
    run_gct_ms: List[Optional[float]]
    run_form_score: List[Optional[float]]


# ── Wellness ───────────────────────────────────────────────────────
class WellnessResponse(BaseModel):
    dates: List[str]
    steps: List[Optional[float]]
    active_cal: List[Optional[float]]
    exercise_min: List[Optional[float]]
    stand_min: List[Optional[float]]
    daylight_min: List[Optional[float]]
    mindful_min: List[Optional[float]]
    flights: List[Optional[float]]


# ── Workouts ───────────────────────────────────────────────────────
class WorkoutRow(BaseModel):
    date: str
    workout_type: Optional[str]
    duration_min: Optional[float]
    calories: Optional[float]
    distance_km: Optional[float]
    avg_hr: Optional[float]
    max_hr: Optional[float]

    model_config = {"from_attributes": True}


# ── Strength / Fitbod ─────────────────────────────────────────────
class StrengthDayRow(BaseModel):
    date: str
    total_volume_kg: float
    max_e1rm: float
    total_sets: int
    muscle_groups: List[str]


class StrengthResponse(BaseModel):
    daily: List[StrengthDayRow]
    volume_by_muscle: Dict[str, float]


class ExerciseProgressionRow(BaseModel):
    exercise: str
    dates: List[str]
    e1rm: List[Optional[float]]
    volume: List[Optional[float]]


# ── Correlations ───────────────────────────────────────────────────
class CorrelationPair(BaseModel):
    metric1: str
    metric2: str
    r: float
    p_value: float


class CorrelationsResponse(BaseModel):
    labels: List[str]
    matrix: List[List[Optional[float]]]
    significant: List[CorrelationPair]


# ── Analysis / Recomp ─────────────────────────────────────────────
class TrendOut(BaseModel):
    metric: str
    direction: str  # improving | declining | stable
    rate_per_month: float
    percent_change: float
    p_value: float
    baseline: float
    current: float


class RecompStatus(BaseModel):
    is_recomposition: bool
    score: float  # 0-100
    lean_mass_delta_kg: float
    body_fat_delta_pct: float
    weight_delta_kg: float
    lean_mass_ratio: float
    days_to_goal_bf: Optional[float] = None
    projected_lean_3m_kg: Optional[float] = None


class AnalysisSummary(BaseModel):
    overall_score: float
    fitness_rating: str
    body_comp_rating: str
    strength_rating: str
    most_improved: str
    needs_attention: str
    recommendations: List[str]
    trends: List[TrendOut]
    recomp: Optional[RecompStatus] = None
