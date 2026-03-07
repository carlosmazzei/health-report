"""Integration tests for Strength Progression section with registry."""

import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from health_report.parsers.base import ParsedWorkout
from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.strength import StrengthProgressionSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_workouts():
    """Create sample Fitbod workout data."""
    workouts = []
    
    for i in range(10):
        date = datetime(2024, 1, 1 + i * 2)
        
        workout = ParsedWorkout(
            start_time=date,
            workout_type="Strength Training",
            duration_min=60.0,
            calories=300.0,
            distance_km=None,
            stats={
                'total_volume_kg': 5000 + i * 200,
                'max_e1rm': 100 + i * 5,
                'unique_exercises': 6,
                'total_sets': 20,
                'muscle_groups': ['Chest', 'Back'] if i % 2 == 0 else ['Quads', 'Hamstrings'],
            }
        )
        workouts.append(workout)
    
    return workouts


@pytest.fixture
def empty_daily_metrics():
    """Create empty daily metrics."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame(index=dates)
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_strength_section_registration():
    """Test that strength section can be registered."""
    registry = SectionRegistry()
    section = StrengthProgressionSection()
    
    registry.register(section)
    
    retrieved = registry.get("strength_progression")
    assert retrieved is not None
    assert retrieved.metadata.name == "strength_progression"


def test_strength_section_in_ordered_list():
    """Test that strength section appears in correct order."""
    registry = SectionRegistry()
    
    # Register multiple sections
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(TrainingLoadSection())
    registry.register(BodyCompositionSection())
    registry.register(StrengthProgressionSection())
    
    sections = registry.list_sections()
    
    # Check that sections are in order
    assert len(sections) == 5
    assert sections[0].metadata.name == "recovery_dashboard"
    assert sections[0].metadata.order == 1
    assert sections[1].metadata.name == "sleep_analysis"
    assert sections[1].metadata.order == 2
    assert sections[2].metadata.name == "training_load"
    assert sections[2].metadata.order == 3
    assert sections[3].metadata.name == "body_composition"
    assert sections[3].metadata.order == 4
    assert sections[4].metadata.name == "strength_progression"
    assert sections[4].metadata.order == 5


def test_strength_section_end_to_end(empty_daily_metrics, sample_workouts, viz_engine):
    """Test complete workflow: register, check, and generate."""
    registry = SectionRegistry()
    section = StrengthProgressionSection()
    registry.register(section)
    
    # Retrieve from registry
    retrieved = registry.get("strength_progression")
    assert retrieved is not None
    
    # Prepare parsed data
    parsed_data = {
        'fitbod': {
            'workouts': sample_workouts
        }
    }
    
    # Check if can generate
    assert retrieved.can_generate(empty_daily_metrics, parsed_data=parsed_data) is True
    
    # Generate output
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = retrieved.generate(
            empty_daily_metrics, 
            viz_engine, 
            output_dir, 
            parsed_data=parsed_data
        )
        
        assert result is not None
        assert result.exists()
        assert result.name == "strength_progression.png"


def test_strength_section_skipped_when_data_missing(empty_daily_metrics, viz_engine):
    """Test that strength section is skipped when Fitbod data is missing."""
    registry = SectionRegistry()
    section = StrengthProgressionSection()
    registry.register(section)
    
    # No parsed_data provided
    retrieved = registry.get("strength_progression")
    assert retrieved.can_generate(empty_daily_metrics) is False
    
    # Empty parsed_data
    assert retrieved.can_generate(empty_daily_metrics, parsed_data={}) is False
    
    # Empty workouts
    parsed_data = {'fitbod': {'workouts': []}}
    assert retrieved.can_generate(empty_daily_metrics, parsed_data=parsed_data) is False


def test_strength_section_with_other_sections(empty_daily_metrics, sample_workouts, viz_engine):
    """Test that strength section works alongside other sections."""
    registry = SectionRegistry()
    
    # Register multiple sections
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.training import TrainingLoadSection
    
    registry.register(BodyCompositionSection())
    registry.register(TrainingLoadSection())
    registry.register(StrengthProgressionSection())
    
    # Create metrics with body comp and training data
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "weight_kg": [75.0] * len(dates),
        "body_fat_pct": [0.15] * len(dates),
        "lean_mass_kg": [63.75] * len(dates),
        "muscle_mass_kg": [35.0] * len(dates),
        "workout_load": [300] * len(dates),
        "acwr_acute": [250] * len(dates),
        "acwr_chronic": [200] * len(dates),
        "acwr": [1.25] * len(dates),
    }, index=dates)
    metrics = DailyMetrics(data=data)
    
    parsed_data = {
        'fitbod': {
            'workouts': sample_workouts
        }
    }
    
    # All sections should be able to generate
    body_comp = registry.get("body_composition")
    training = registry.get("training_load")
    strength = registry.get("strength_progression")
    
    assert body_comp.can_generate(metrics) is True
    assert training.can_generate(metrics) is True
    assert strength.can_generate(metrics, parsed_data=parsed_data) is True
    
    # Generate all sections
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        result1 = body_comp.generate(metrics, viz_engine, output_dir)
        result2 = training.generate(metrics, viz_engine, output_dir)
        result3 = strength.generate(metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result1 is not None and result1.exists()
        assert result2 is not None and result2.exists()
        assert result3 is not None and result3.exists()
        
        # Check that all files are different
        assert result1.name != result2.name
        assert result2.name != result3.name
        assert result1.name != result3.name
