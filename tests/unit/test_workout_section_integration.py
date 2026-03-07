"""Integration tests for Workout Deep Dive section with registry."""

import tempfile
from pathlib import Path
from datetime import datetime

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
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
            }
        )
        for i in range(1, 16)
    ]
    return workouts


@pytest.fixture
def sample_parsed_data(sample_workouts):
    """Create sample parsed data with workouts."""
    return {
        'apple_health': {
            'workouts': sample_workouts
        }
    }


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "steps": [8000 for _ in range(len(dates))],
    }, index=dates)
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_workout_section_registration():
    """Test that workout section can be registered."""
    registry = SectionRegistry()
    section = WorkoutDeepDiveSection()
    
    registry.register(section)
    
    retrieved = registry.get("workout_deepdive")
    assert retrieved is not None
    assert retrieved.metadata.name == "workout_deepdive"


def test_workout_section_in_ordered_list():
    """Test that workout section appears in correct order."""
    registry = SectionRegistry()
    
    # Register multiple sections
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    from health_report.reporting.sections.correlations import CorrelationsSection
    from health_report.reporting.sections.running import RunningFormSection
    from health_report.reporting.sections.wellness import WellnessSection
    
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(TrainingLoadSection())
    registry.register(BodyCompositionSection())
    registry.register(StrengthProgressionSection())
    registry.register(CorrelationsSection())
    registry.register(RunningFormSection())
    registry.register(WellnessSection())
    registry.register(WorkoutDeepDiveSection())
    
    sections = registry.list_sections()
    
    # Find workout section in the list
    workout_section = next(s for s in sections if s.metadata.name == "workout_deepdive")
    assert workout_section.metadata.order == 9
    
    # Verify it's in the correct position (after wellness, last section)
    section_names = [s.metadata.name for s in sections]
    workout_index = section_names.index("workout_deepdive")
    wellness_index = section_names.index("wellness")
    
    assert workout_index > wellness_index
    assert workout_index == len(section_names) - 1  # Last section


def test_workout_section_end_to_end(sample_daily_metrics, sample_parsed_data, viz_engine):
    """Test complete workflow: register, check, and generate."""
    registry = SectionRegistry()
    section = WorkoutDeepDiveSection()
    registry.register(section)
    
    # Retrieve from registry
    retrieved = registry.get("workout_deepdive")
    
    # Check if can generate
    assert retrieved.can_generate(sample_daily_metrics, parsed_data=sample_parsed_data) is True
    
    # Generate section
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = retrieved.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=sample_parsed_data)
        
        assert result is not None
        assert result.exists()
        assert result.name == "workout_deepdive.png"


def test_workout_section_skipped_when_data_missing(sample_daily_metrics, viz_engine):
    """Test that workout section is skipped when workout data is missing."""
    registry = SectionRegistry()
    section = WorkoutDeepDiveSection()
    registry.register(section)
    
    # Create parsed data without workouts
    empty_parsed_data = {
        'apple_health': {
            'workouts': []
        }
    }
    
    # Check that section cannot be generated
    retrieved = registry.get("workout_deepdive")
    assert retrieved.can_generate(sample_daily_metrics, parsed_data=empty_parsed_data) is False


def test_multiple_sections_ordering():
    """Test that workout section orders correctly with all other sections."""
    registry = SectionRegistry()
    
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    from health_report.reporting.sections.correlations import CorrelationsSection
    from health_report.reporting.sections.running import RunningFormSection
    from health_report.reporting.sections.wellness import WellnessSection
    
    # Register sections in random order
    registry.register(WorkoutDeepDiveSection())
    registry.register(TrainingLoadSection())
    registry.register(RecoveryDashboardSection())
    registry.register(WellnessSection())
    registry.register(StrengthProgressionSection())
    registry.register(SleepAnalysisSection())
    registry.register(BodyCompositionSection())
    registry.register(CorrelationsSection())
    registry.register(RunningFormSection())
    
    sections = registry.list_sections()
    
    # Verify sections are ordered correctly
    expected_order = [
        "recovery_dashboard",   # order 1
        "sleep_analysis",       # order 2
        "training_load",        # order 3
        "body_composition",     # order 4
        "strength_progression", # order 5
        "correlations",         # order 6
        "running_form",         # order 7
        "wellness",             # order 8
        "workout_deepdive",     # order 9
    ]
    
    actual_order = [s.metadata.name for s in sections]
    assert actual_order == expected_order


def test_workout_section_with_complete_workflow(sample_daily_metrics, sample_parsed_data):
    """Test complete workflow: register multiple sections and generate workout deep dive."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.wellness import WellnessSection
    
    registry = SectionRegistry()
    
    # Register multiple sections
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(WellnessSection())
    registry.register(WorkoutDeepDiveSection())
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Generate all sections that can be generated
        generated_sections = []
        for section in registry.list_sections():
            if section.can_generate(sample_daily_metrics, parsed_data=sample_parsed_data):
                result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=sample_parsed_data)
                if result:
                    generated_sections.append(section.metadata.name)
        
        # Workout deep dive should be generated
        assert "workout_deepdive" in generated_sections
        
        # Verify the file exists
        workout_path = output_dir / "workout_deepdive.png"
        assert workout_path.exists()


def test_workout_section_metadata_consistency():
    """Test that workout section metadata is consistent with other sections."""
    section = WorkoutDeepDiveSection()
    metadata = section.metadata
    
    # Verify metadata structure
    assert isinstance(metadata.name, str)
    assert isinstance(metadata.title, str)
    assert isinstance(metadata.order, int)
    assert isinstance(metadata.required_metrics, list)
    assert isinstance(metadata.optional_metrics, list)
    
    # Verify all required metrics are strings
    assert all(isinstance(m, str) for m in metadata.required_metrics)
    assert all(isinstance(m, str) for m in metadata.optional_metrics)
    
    # Verify no overlap between required and optional
    required_set = set(metadata.required_metrics)
    optional_set = set(metadata.optional_metrics)
    assert len(required_set & optional_set) == 0


def test_workout_section_requires_parsed_data():
    """Test that workout section requires parsed_data instead of daily metrics."""
    section = WorkoutDeepDiveSection()
    metadata = section.metadata
    
    # Workout section should have no required metrics from daily_metrics
    assert len(metadata.required_metrics) == 0
    assert len(metadata.optional_metrics) == 0


def test_workout_section_with_mixed_data_sources(sample_daily_metrics, viz_engine):
    """Test that workout section handles data from multiple sources."""
    # Create workouts from different sources
    apple_workouts = [
        ParsedWorkout(
            start_time=datetime(2024, 1, i),
            workout_type="Running",
            duration_min=30,
            calories=300,
            distance_km=5.0,
            stats={'hr_avg': 150}
        )
        for i in range(1, 11)
    ]
    
    parsed_data = {
        'apple_health': {
            'workouts': apple_workouts
        },
        'fitbod': {
            'workouts': []  # Empty Fitbod data
        }
    }
    
    section = WorkoutDeepDiveSection()
    
    # Should still work with Apple Health data
    assert section.can_generate(sample_daily_metrics, parsed_data=parsed_data) is True
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir, parsed_data=parsed_data)
        
        assert result is not None
        assert result.exists()


def test_workout_section_generation_with_all_sections(sample_daily_metrics, sample_parsed_data):
    """Test workout section generation alongside all other sections."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    from health_report.reporting.sections.correlations import CorrelationsSection
    from health_report.reporting.sections.running import RunningFormSection
    from health_report.reporting.sections.wellness import WellnessSection
    
    registry = SectionRegistry()
    
    # Register all sections
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(TrainingLoadSection())
    registry.register(BodyCompositionSection())
    registry.register(StrengthProgressionSection())
    registry.register(CorrelationsSection())
    registry.register(RunningFormSection())
    registry.register(WellnessSection())
    registry.register(WorkoutDeepDiveSection())
    
    # Verify all sections are registered
    sections = registry.list_sections()
    assert len(sections) == 9
    
    # Verify workout section is last
    assert sections[-1].metadata.name == "workout_deepdive"
    assert sections[-1].metadata.order == 9


def test_workout_section_handles_kwargs_properly(sample_daily_metrics, sample_parsed_data, viz_engine):
    """Test that workout section properly handles kwargs with parsed_data."""
    section = WorkoutDeepDiveSection()
    
    # Test with parsed_data in kwargs
    assert section.can_generate(sample_daily_metrics, parsed_data=sample_parsed_data) is True
    
    # Test with additional kwargs
    assert section.can_generate(
        sample_daily_metrics,
        parsed_data=sample_parsed_data,
        extra_param="ignored"
    ) is True
    
    # Test generation with kwargs
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(
            sample_daily_metrics,
            viz_engine,
            output_dir,
            parsed_data=sample_parsed_data,
            extra_param="ignored"
        )
        
        assert result is not None
        assert result.exists()
