"""Unit tests for Strength Progression section."""

import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from health_report.parsers.base import ParsedWorkout
from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.strength import StrengthProgressionSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_workouts():
    """Create sample Fitbod workout data."""
    workouts = []
    
    # Create 30 days of workouts (every other day)
    for i in range(15):
        date = datetime(2024, 1, 1 + i * 2)
        
        workout = ParsedWorkout(
            start_time=date,
            workout_type="Strength Training",
            duration_min=60.0,
            calories=300.0,
            distance_km=None,
            stats={
                'total_volume_kg': 5000 + i * 200,  # Progressive volume increase
                'max_e1rm': 100 + i * 5,  # Progressive strength increase
                'unique_exercises': 6,
                'total_sets': 20,
                'muscle_groups': ['Chest', 'Back', 'Shoulders'] if i % 2 == 0 else ['Quads', 'Hamstrings', 'Glutes'],
            }
        )
        workouts.append(workout)
    
    return workouts


@pytest.fixture
def minimal_workouts():
    """Create minimal workout data."""
    workouts = []
    
    for i in range(5):
        date = datetime(2024, 1, 1 + i * 3)
        
        workout = ParsedWorkout(
            start_time=date,
            workout_type="Strength Training",
            duration_min=45.0,
            calories=250.0,
            distance_km=None,
            stats={
                'total_volume_kg': 3000,
                'max_e1rm': 80,
                'unique_exercises': 4,
                'total_sets': 15,
                'muscle_groups': ['Full Body'],
            }
        )
        workouts.append(workout)
    
    return workouts


@pytest.fixture
def empty_daily_metrics():
    """Create empty daily metrics (not used by strength section)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame(index=dates)
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_strength_section_metadata():
    """Test that strength section has correct metadata."""
    section = StrengthProgressionSection()
    metadata = section.metadata
    
    assert metadata.name == "strength_progression"
    assert metadata.title == "Strength Progression"
    assert metadata.order == 5
    assert metadata.required_metrics == []  # Uses parsed_data instead
    assert metadata.optional_metrics == []


def test_can_generate_with_workout_data(empty_daily_metrics, sample_workouts):
    """Test can_generate returns True when Fitbod workout data is present."""
    section = StrengthProgressionSection()
    
    parsed_data = {
        'fitbod': {
            'workouts': sample_workouts
        }
    }
    
    assert section.can_generate(empty_daily_metrics, parsed_data=parsed_data) is True


def test_can_generate_without_workout_data(empty_daily_metrics):
    """Test can_generate returns False when no workout data is present."""
    section = StrengthProgressionSection()
    
    # No parsed_data provided
    assert section.can_generate(empty_daily_metrics) is False
    
    # Empty parsed_data
    assert section.can_generate(empty_daily_metrics, parsed_data={}) is False
    
    # Empty workouts list
    parsed_data = {'fitbod': {'workouts': []}}
    assert section.can_generate(empty_daily_metrics, parsed_data=parsed_data) is False


def test_can_generate_with_minimal_data(empty_daily_metrics, minimal_workouts):
    """Test can_generate returns True with minimal workout data."""
    section = StrengthProgressionSection()
    
    parsed_data = {
        'fitbod': {
            'workouts': minimal_workouts
        }
    }
    
    assert section.can_generate(empty_daily_metrics, parsed_data=parsed_data) is True


def test_generate_creates_output_file(empty_daily_metrics, sample_workouts, viz_engine):
    """Test that generate creates an output file."""
    section = StrengthProgressionSection()
    
    parsed_data = {
        'fitbod': {
            'workouts': sample_workouts
        }
    }
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()
        assert result.name == "strength_progression.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(empty_daily_metrics, minimal_workouts, viz_engine):
    """Test that generate works with minimal workout data."""
    section = StrengthProgressionSection()
    
    parsed_data = {
        'fitbod': {
            'workouts': minimal_workouts
        }
    }
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()


def test_generate_without_workout_data(empty_daily_metrics, viz_engine):
    """Test that generate returns None when no workout data is present."""
    section = StrengthProgressionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(empty_daily_metrics, viz_engine, output_dir)
        
        assert result is None


def test_generate_creates_output_directory(empty_daily_metrics, sample_workouts, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = StrengthProgressionSection()
    
    parsed_data = {
        'fitbod': {
            'workouts': sample_workouts
        }
    }
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "nested" / "output"
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()
        assert output_dir.exists()


def test_process_workouts(sample_workouts):
    """Test _process_workouts converts workout list to DataFrame."""
    section = StrengthProgressionSection()
    
    df = section._process_workouts(sample_workouts)
    
    assert not df.empty
    assert len(df) == len(sample_workouts)
    assert 'total_volume_kg' in df.columns
    assert 'max_e1rm' in df.columns
    assert 'unique_exercises' in df.columns
    assert 'total_sets' in df.columns
    assert 'muscle_groups' in df.columns
    assert 'duration_min' in df.columns


def test_process_workouts_with_empty_list():
    """Test _process_workouts handles empty workout list."""
    section = StrengthProgressionSection()
    
    df = section._process_workouts([])
    
    assert df.empty


def test_process_workouts_with_missing_stats():
    """Test _process_workouts handles workouts with missing stats."""
    section = StrengthProgressionSection()
    
    # Create workout without stats
    workout = ParsedWorkout(
        start_time=datetime(2024, 1, 1),
        workout_type="Strength Training",
        duration_min=60.0,
        calories=300.0,
        distance_km=None,
        stats=None
    )
    
    df = section._process_workouts([workout])
    
    assert df.empty


def test_generate_with_varied_muscle_groups(empty_daily_metrics, viz_engine):
    """Test that generate handles varied muscle group distributions."""
    # Create workouts with different muscle group combinations
    workouts = []
    muscle_groups_list = [
        ['Chest', 'Shoulders'],
        ['Back'],
        ['Quads', 'Hamstrings', 'Glutes'],
        ['Arms'],
        ['Core'],
        ['Full Body'],
    ]
    
    for i, muscle_groups in enumerate(muscle_groups_list):
        date = datetime(2024, 1, 1 + i)
        workout = ParsedWorkout(
            start_time=date,
            workout_type="Strength Training",
            duration_min=60.0,
            calories=300.0,
            distance_km=None,
            stats={
                'total_volume_kg': 4000,
                'max_e1rm': 100,
                'unique_exercises': 5,
                'total_sets': 18,
                'muscle_groups': muscle_groups,
            }
        )
        workouts.append(workout)
    
    section = StrengthProgressionSection()
    parsed_data = {'fitbod': {'workouts': workouts}}
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()


def test_generate_with_zero_volume_workouts(empty_daily_metrics, viz_engine):
    """Test that generate handles workouts with zero volume."""
    workouts = []
    
    for i in range(5):
        date = datetime(2024, 1, 1 + i)
        workout = ParsedWorkout(
            start_time=date,
            workout_type="Cardio",
            duration_min=30.0,
            calories=200.0,
            distance_km=5.0,
            stats={
                'total_volume_kg': 0,  # Cardio has no volume
                'max_e1rm': 0,
                'unique_exercises': 1,
                'total_sets': 0,
                'muscle_groups': ['Cardio'],
            }
        )
        workouts.append(workout)
    
    section = StrengthProgressionSection()
    parsed_data = {'fitbod': {'workouts': workouts}}
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        # Should still generate even with zero volume
        assert result is not None
        assert result.exists()


def test_generate_with_single_workout(empty_daily_metrics, viz_engine):
    """Test that generate works with just one workout."""
    workout = ParsedWorkout(
        start_time=datetime(2024, 1, 1),
        workout_type="Strength Training",
        duration_min=60.0,
        calories=300.0,
        distance_km=None,
        stats={
            'total_volume_kg': 5000,
            'max_e1rm': 100,
            'unique_exercises': 6,
            'total_sets': 20,
            'muscle_groups': ['Chest', 'Back'],
        }
    )
    
    section = StrengthProgressionSection()
    parsed_data = {'fitbod': {'workouts': [workout]}}
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()
