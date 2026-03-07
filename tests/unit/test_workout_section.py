"""Unit tests for Workout Deep Dive section."""

import tempfile
from pathlib import Path
from datetime import datetime

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.workout import WorkoutDeepDiveSection
from health_report.visualization.engine import VisualizationEngine
from health_report.parsers.base import ParsedWorkout


@pytest.fixture
def sample_workouts():
    """Create sample workout data."""
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Running",
            duration_min=30 + i,
            calories=300 + i * 10,
            distance_km=5.0 + i * 0.1,
            stats={
                'hr_avg': 150 + i,
                'hr_max': 180 + i,
                'run_power_w': 250 + i * 5,
                'run_cadence': 175,
                'avg_mets': 10.5,
                'elev_asc_m': 50 + i * 2,
            }
        )
        for i in range(1, 16)
    ]
    
    # Add some cycling workouts
    workouts.extend([
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Cycling",
            duration_min=45 + i,
            calories=400 + i * 15,
            distance_km=20.0 + i * 0.5,
            stats={
                'hr_avg': 140 + i,
                'hr_max': 170 + i,
            }
        )
        for i in range(16, 21)
    ])
    
    # Add strength training workouts
    workouts.extend([
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Strength Training",
            duration_min=60,
            calories=250,
            distance_km=None,
            stats={
                'hr_avg': 120,
                'hr_max': 150,
            }
        )
        for i in range(21, 26)
    ])
    
    return workouts


@pytest.fixture
def minimal_workouts():
    """Create minimal workout data without stats."""
    return [
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Walking",
            duration_min=20,
            calories=100,
            distance_km=2.0,
            stats=None
        )
        for i in range(1, 6)
    ]


@pytest.fixture
def sample_parsed_data(sample_workouts):
    """Create sample parsed data with workouts."""
    return {
        'apple_health': {
            'workouts': sample_workouts
        }
    }


@pytest.fixture
def minimal_parsed_data(minimal_workouts):
    """Create minimal parsed data with workouts."""
    return {
        'apple_health': {
            'workouts': minimal_workouts
        }
    }


@pytest.fixture
def empty_parsed_data():
    """Create empty parsed data."""
    return {
        'apple_health': {
            'workouts': []
        }
    }


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics (unused by workout section)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "steps": [8000 for _ in range(len(dates))],
    }, index=dates)
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_workout_section_metadata():
    """Test that workout section has correct metadata."""
    section = WorkoutDeepDiveSection()
    metadata = section.metadata
    
    assert metadata.name == "workout_deepdive"
    assert metadata.title == "Workout Deep Dive"
    assert metadata.order == 9
    assert metadata.required_metrics == []
    assert metadata.optional_metrics == []


def test_can_generate_with_workout_data(sample_daily_metrics, sample_parsed_data):
    """Test can_generate returns True when workout data is present."""
    section = WorkoutDeepDiveSection()
    assert section.can_generate(sample_daily_metrics, parsed_data=sample_parsed_data) is True


def test_can_generate_with_minimal_workout_data(sample_daily_metrics, minimal_parsed_data):
    """Test can_generate returns True with minimal workout data."""
    section = WorkoutDeepDiveSection()
    assert section.can_generate(sample_daily_metrics, parsed_data=minimal_parsed_data) is True


def test_can_generate_without_workout_data(sample_daily_metrics, empty_parsed_data):
    """Test can_generate returns False when no workout data is present."""
    section = WorkoutDeepDiveSection()
    assert section.can_generate(sample_daily_metrics, parsed_data=empty_parsed_data) is False


def test_can_generate_without_parsed_data(sample_daily_metrics):
    """Test can_generate returns False when parsed_data is not provided."""
    section = WorkoutDeepDiveSection()
    assert section.can_generate(sample_daily_metrics) is False


def test_can_generate_with_missing_apple_health_key(sample_daily_metrics):
    """Test can_generate returns False when apple_health key is missing."""
    section = WorkoutDeepDiveSection()
    parsed_data = {'other_source': {}}
    assert section.can_generate(sample_daily_metrics, parsed_data=parsed_data) is False


def test_generate_creates_output_file(sample_daily_metrics, sample_parsed_data, viz_engine):
    """Test that generate creates an output file."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=sample_parsed_data)
        
        assert result is not None
        assert result.exists()
        assert result.name == "workout_deepdive.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(sample_daily_metrics, minimal_parsed_data, viz_engine):
    """Test that generate works with minimal workout data."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=minimal_parsed_data)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, sample_parsed_data, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "nested" / "output"
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=sample_parsed_data)
        
        assert result is not None
        assert result.exists()
        assert output_dir.exists()


def test_generate_returns_none_without_workout_data(sample_daily_metrics, empty_parsed_data, viz_engine):
    """Test that generate returns None when no workout data is present."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=empty_parsed_data)
        
        assert result is None


def test_generate_returns_none_without_parsed_data(sample_daily_metrics, viz_engine):
    """Test that generate returns None when parsed_data is not provided."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is None


def test_process_workouts_with_complete_data(sample_workouts):
    """Test _process_workouts with complete workout data."""
    section = WorkoutDeepDiveSection()
    df = section._process_workouts(sample_workouts)
    
    assert not df.empty
    assert len(df) == len(sample_workouts)
    assert 'date' in df.columns
    assert 'workout_type' in df.columns
    assert 'duration_min' in df.columns
    assert 'calories' in df.columns
    assert 'distance_km' in df.columns
    assert 'hr_avg' in df.columns
    assert 'hr_max' in df.columns


def test_process_workouts_with_minimal_data(minimal_workouts):
    """Test _process_workouts with minimal workout data (no stats)."""
    section = WorkoutDeepDiveSection()
    df = section._process_workouts(minimal_workouts)
    
    assert not df.empty
    assert len(df) == len(minimal_workouts)
    # Stats columns should be NaN
    assert df['hr_avg'].isna().all()
    assert df['hr_max'].isna().all()


def test_process_workouts_with_empty_list():
    """Test _process_workouts with empty workout list."""
    section = WorkoutDeepDiveSection()
    df = section._process_workouts([])
    
    assert df.empty


def test_process_workouts_handles_none_distance():
    """Test _process_workouts handles None distance values."""
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, 1),
            workout_type="Strength Training",
            duration_min=60,
            calories=250,
            distance_km=None,
            stats=None
        )
    ]
    
    section = WorkoutDeepDiveSection()
    df = section._process_workouts(workouts)
    
    assert not df.empty
    assert df['distance_km'].iloc[0] == 0


def test_process_workouts_handles_missing_stats():
    """Test _process_workouts handles workouts without stats attribute."""
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, 1),
            workout_type="Walking",
            duration_min=20,
            calories=100,
            distance_km=2.0,
            stats={}
        )
    ]
    
    section = WorkoutDeepDiveSection()
    df = section._process_workouts(workouts)
    
    assert not df.empty
    assert pd.isna(df['hr_avg'].iloc[0])
    assert pd.isna(df['hr_max'].iloc[0])


def test_generate_with_single_workout(sample_daily_metrics, viz_engine):
    """Test that generate handles a single workout."""
    single_workout = [
        ParsedWorkout(
            start_time=datetime(2024, 1, 1),
            workout_type="Running",
            duration_min=30,
            calories=300,
            distance_km=5.0,
            stats={'hr_avg': 150, 'hr_max': 180}
        )
    ]
    
    parsed_data = {
        'apple_health': {
            'workouts': single_workout
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()


def test_generate_with_multiple_workout_types(sample_daily_metrics, sample_parsed_data, viz_engine):
    """Test that generate handles multiple workout types."""
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=sample_parsed_data)
        
        assert result is not None
        assert result.exists()
        
        # Verify the parsed data contains multiple workout types
        workouts = sample_parsed_data['apple_health']['workouts']
        workout_types = set(w.workout_type for w in workouts)
        assert len(workout_types) > 1


def test_generate_with_workouts_without_heart_rate(sample_daily_metrics, viz_engine):
    """Test that generate handles workouts without heart rate data."""
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Yoga",
            duration_min=45,
            calories=150,
            distance_km=None,
            stats=None
        )
        for i in range(1, 11)
    ]
    
    parsed_data = {
        'apple_health': {
            'workouts': workouts
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()


def test_generate_with_varying_workout_frequency(sample_daily_metrics, viz_engine):
    """Test that generate handles varying workout frequency."""
    # Create workouts with gaps (some days have multiple workouts, some have none)
    workouts = []
    for i in range(1, 31):
        if i % 3 == 0:  # Workout every 3 days
            workouts.append(
                ParsedWorkout(
                    start_time=datetime(2024, 1, i),
                    workout_type="Running",
                    duration_min=30,
                    calories=300,
                    distance_km=5.0,
                    stats={'hr_avg': 150}
                )
            )
        if i % 7 == 0:  # Additional workout every 7 days
            workouts.append(
                ParsedWorkout(
                    start_time=datetime(2024, 1, i, 18, 0),  # Evening workout
                    workout_type="Strength Training",
                    duration_min=60,
                    calories=250,
                    distance_km=None,
                    stats={'hr_avg': 120}
                )
            )
    
    parsed_data = {
        'apple_health': {
            'workouts': workouts
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()


def test_generate_with_high_calorie_workouts(sample_daily_metrics, viz_engine):
    """Test that generate handles high calorie workouts."""
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Cycling",
            duration_min=120,
            calories=1000 + i * 50,
            distance_km=50.0,
            stats={'hr_avg': 160, 'hr_max': 185}
        )
        for i in range(1, 11)
    ]
    
    parsed_data = {
        'apple_health': {
            'workouts': workouts
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()


def test_generate_with_diverse_workout_types(sample_daily_metrics, viz_engine):
    """Test that generate handles many different workout types."""
    workout_types = [
        "Running", "Cycling", "Swimming", "Walking", "Hiking",
        "Strength Training", "HIIT", "Yoga", "Pilates", "Elliptical", "Rowing"
    ]
    
    workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, i + 1),
            workout_type=workout_types[i % len(workout_types)],
            duration_min=30 + i * 5,
            calories=200 + i * 20,
            distance_km=5.0 if i % 3 == 0 else None,
            stats={'hr_avg': 140 + i * 2, 'hr_max': 170 + i * 2}
        )
        for i in range(20)
    ]
    
    parsed_data = {
        'apple_health': {
            'workouts': workouts
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()
