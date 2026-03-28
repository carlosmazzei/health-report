"""SQLAlchemy models and database setup for health report webapp."""

import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DATA_DIR / 'health_report.db'}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 30})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    """Enable WAL mode for concurrent read/write access."""
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.close()


class Base(DeclarativeBase):
    pass


class Dataset(Base):
    """Represents a single upload session (Apple Health + optional Fitbod)."""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="processing")  # processing | ready | error
    progress_pct = Column(Integer, default=0)  # 0-100
    progress_stage = Column(String, default="")  # human-readable stage description
    error_message = Column(Text, nullable=True)
    start_date = Column(String, nullable=True)
    end_date = Column(String, nullable=True)
    record_count = Column(Integer, default=0)
    sleep_count = Column(Integer, default=0)
    workout_count = Column(Integer, default=0)

    daily_metrics = relationship("DailyMetric", back_populates="dataset", cascade="all, delete-orphan")
    workouts = relationship("Workout", back_populates="dataset", cascade="all, delete-orphan")
    fitbod_sets = relationship("FitbodSet", back_populates="dataset", cascade="all, delete-orphan")


class DailyMetric(Base):
    """One row per day – stores all 70+ daily metrics as columns."""

    __tablename__ = "daily_metrics"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    date = Column(String, nullable=False, index=True)

    # Body composition
    weight_kg = Column(Float, nullable=True)
    body_fat_pct = Column(Float, nullable=True)
    lean_mass_kg = Column(Float, nullable=True)
    muscle_mass_kg = Column(Float, nullable=True)
    bmi = Column(Float, nullable=True)
    water_pct = Column(Float, nullable=True)
    visceral_fat = Column(Float, nullable=True)
    bone_mass_kg = Column(Float, nullable=True)

    # Segmental muscle
    seg_muscle_l_arm = Column(Float, nullable=True)
    seg_muscle_r_arm = Column(Float, nullable=True)
    seg_muscle_trunk = Column(Float, nullable=True)
    seg_muscle_l_leg = Column(Float, nullable=True)
    seg_muscle_r_leg = Column(Float, nullable=True)

    # Segmental fat
    seg_fat_l_arm = Column(Float, nullable=True)
    seg_fat_r_arm = Column(Float, nullable=True)
    seg_fat_trunk = Column(Float, nullable=True)
    seg_fat_l_leg = Column(Float, nullable=True)
    seg_fat_r_leg = Column(Float, nullable=True)

    # Vitals
    rhr = Column(Float, nullable=True)
    hrv = Column(Float, nullable=True)
    vo2max = Column(Float, nullable=True)
    spo2 = Column(Float, nullable=True)
    resp_rate = Column(Float, nullable=True)
    wrist_temp_delta = Column(Float, nullable=True)
    hr_recovery = Column(Float, nullable=True)
    bp_sys = Column(Float, nullable=True)
    bp_dia = Column(Float, nullable=True)

    # Activity
    steps = Column(Float, nullable=True)
    active_cal = Column(Float, nullable=True)
    bmr_cal = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    flights = Column(Float, nullable=True)
    exercise_min = Column(Float, nullable=True)
    stand_min = Column(Float, nullable=True)

    # Sleep
    sleep_rem_min = Column(Float, nullable=True)
    sleep_core_min = Column(Float, nullable=True)
    sleep_deep_min = Column(Float, nullable=True)
    sleep_awake_min = Column(Float, nullable=True)
    sleep_inbed_min = Column(Float, nullable=True)
    sleep_total_min = Column(Float, nullable=True)
    sleep_efficiency = Column(Float, nullable=True)

    # Training load
    workout_load = Column(Float, nullable=True)
    acwr_acute = Column(Float, nullable=True)
    acwr_chronic = Column(Float, nullable=True)
    acwr = Column(Float, nullable=True)

    # Running form
    run_power_w = Column(Float, nullable=True)
    run_cadence_spm = Column(Float, nullable=True)
    run_stride_m = Column(Float, nullable=True)
    run_vert_osc_cm = Column(Float, nullable=True)
    run_gct_ms = Column(Float, nullable=True)
    run_form_score = Column(Float, nullable=True)

    # Walking quality
    walk_steadiness = Column(Float, nullable=True)
    walk_speed_mps = Column(Float, nullable=True)
    walk_asymmetry = Column(Float, nullable=True)
    walk_dbl_support = Column(Float, nullable=True)

    # Wellness
    daylight_min = Column(Float, nullable=True)
    mindful_min = Column(Float, nullable=True)
    noise_db = Column(Float, nullable=True)

    # Rolling 7-day averages
    rhr_7d = Column(Float, nullable=True)
    hrv_7d = Column(Float, nullable=True)
    vo2max_7d = Column(Float, nullable=True)
    weight_kg_7d = Column(Float, nullable=True)
    body_fat_pct_7d = Column(Float, nullable=True)
    lean_mass_kg_7d = Column(Float, nullable=True)
    steps_7d = Column(Float, nullable=True)
    active_cal_7d = Column(Float, nullable=True)
    sleep_total_min_7d = Column(Float, nullable=True)
    sleep_efficiency_7d = Column(Float, nullable=True)
    workout_load_7d = Column(Float, nullable=True)

    dataset = relationship("Dataset", back_populates="daily_metrics")


class Workout(Base):
    """Individual workout sessions from Apple Health."""

    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    date = Column(String, nullable=False, index=True)
    workout_type = Column(String, nullable=True)
    duration_min = Column(Float, nullable=True)
    calories = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    avg_hr = Column(Float, nullable=True)
    max_hr = Column(Float, nullable=True)

    dataset = relationship("Dataset", back_populates="workouts")


class FitbodSet(Base):
    """Individual Fitbod exercise sets for strength analysis."""

    __tablename__ = "fitbod_sets"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    date = Column(String, nullable=False, index=True)
    exercise = Column(String, nullable=False)
    muscle_group = Column(String, nullable=True)
    weight_kg = Column(Float, nullable=True)
    reps = Column(Float, nullable=True)
    volume_kg = Column(Float, nullable=True)
    e1rm = Column(Float, nullable=True)
    duration_s = Column(Float, nullable=True)

    dataset = relationship("Dataset", back_populates="fitbod_sets")


def init_db() -> None:
    """Create all tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency that yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
