"""Integration tests for Training Load section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.training import TrainingLoadSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with training load data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [300 + (i % 7) * 100 if i % 3 != 0 else 0 for i in range(len(dates))],
        "acwr_acute": [250 + i * 5 for i in range(len(dates))],
        "acwr_chronic": [200 + i * 3 for i in range(len(dates))],
        "acwr": [1.0 + 0.01 * (i % 20 - 10) for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_training_section_registration():
    """Test that training section can be registered."""
    registry = SectionRegistry()
    section = TrainingLoadSection()
    
    registry.register(section)
    
    retrieved = registry.get("training_load")
    assert retrieved is not None
    assert retrieved.metadata.name == "training_load"


def test_training_section_in_ordered_list():
    """Test that training section appears in correct order."""
    registry = SectionRegistry()
    
    # Register multiple sections
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(TrainingLoadSection())
    
    sections = registry.list_sections()
    
    # Check that sections are in order
    assert len(sections) == 3
    assert sections[0].metadata.name == "recovery_dashboard"
    assert sections[0].metadata.order == 1
    assert sections[1].metadata.name == "sleep_analysis"
    assert sections[1].metadata.order == 2
    assert sections[2].metadata.name == "training_load"
    assert sections[2].metadata.order == 3


def test_training_section_end_to_end(sample_daily_metrics, viz_engine):
    """Test complete workflow: register, check, and generate."""
    registry = SectionRegistry()
    section = TrainingLoadSection()
    registry.register(section)
    
    # Retrieve from registry
    retrieved = registry.get("training_load")
    assert retrieved is not None
    
    # Check if can generate
    assert retrieved.can_generate(sample_daily_metrics) is True
    
    # Generate output
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = retrieved.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "training_load.png"


def test_training_section_skipped_when_data_missing(viz_engine):
    """Test that training section is skipped when required data is missing."""
    registry = SectionRegistry()
    section = TrainingLoadSection()
    registry.register(section)
    
    # Create metrics without training load data
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [60 for _ in range(len(dates))],
        "hrv": [50 for _ in range(len(dates))],
    }, index=dates)
    metrics = DailyMetrics(data=data)
    
    # Check that section cannot be generated
    retrieved = registry.get("training_load")
    assert retrieved.can_generate(metrics) is False
