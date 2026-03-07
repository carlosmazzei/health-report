"""Integration tests for Correlations section with section registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.correlations import CorrelationsSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with correlation data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60.0 - i * 0.1 for i in range(len(dates))],
        "hrv": [50.0 + i * 0.5 for i in range(len(dates))],
        "vo2max": [45.0 + i * 0.05 for i in range(len(dates))],
        "sleep_total_min": [420.0 + i * 2 for i in range(len(dates))],
        "sleep_efficiency": [0.85 + i * 0.001 for i in range(len(dates))],
        "workout_load": [300.0 + i * 5 for i in range(len(dates))],
        "steps": [8000 + i * 100 for i in range(len(dates))],
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [0.15 + i * 0.001 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


def test_correlations_section_can_be_registered():
    """Test that correlations section can be registered in the section registry."""
    registry = SectionRegistry()
    section = CorrelationsSection()
    
    registry.register(section)
    
    retrieved = registry.get("correlations")
    assert retrieved is not None
    assert retrieved.metadata.name == "correlations"


def test_correlations_section_ordering():
    """Test that correlations section is ordered correctly."""
    registry = SectionRegistry()
    section = CorrelationsSection()
    
    registry.register(section)
    
    sections = registry.list_sections()
    assert len(sections) == 1
    assert sections[0].metadata.order == 6


def test_correlations_section_integration_with_registry():
    """Test full integration: register, check, and generate."""
    registry = SectionRegistry()
    section = CorrelationsSection()
    registry.register(section)
    
    viz_engine = VisualizationEngine()
    
    # Create sample data
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [60.0 - i * 0.1 for i in range(len(dates))],
        "hrv": [50.0 + i * 0.5 for i in range(len(dates))],
        "vo2max": [45.0 + i * 0.05 for i in range(len(dates))],
        "sleep_total_min": [420.0 + i * 2 for i in range(len(dates))],
    }, index=dates)
    daily_metrics = DailyMetrics(data=data)
    
    # Retrieve from registry
    retrieved_section = registry.get("correlations")
    assert retrieved_section is not None
    
    # Check if can generate
    assert retrieved_section.can_generate(daily_metrics) is True
    
    # Generate
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = retrieved_section.generate(daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_correlations_section_skipped_when_data_missing():
    """Test that correlations section is skipped when required data is missing."""
    registry = SectionRegistry()
    section = CorrelationsSection()
    registry.register(section)
    
    # Create metrics without correlation data
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "steps": [8000 + i * 100 for i in range(len(dates))],
        "active_cal": [300.0 + i * 5 for i in range(len(dates))],
    }, index=dates)
    daily_metrics = DailyMetrics(data=data)
    
    # Retrieve from registry
    retrieved_section = registry.get("correlations")
    assert retrieved_section is not None
    
    # Should not be able to generate
    assert retrieved_section.can_generate(daily_metrics) is False


def test_multiple_sections_ordering():
    """Test that correlations section orders correctly with other sections."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    
    registry = SectionRegistry()
    
    # Register sections in random order
    registry.register(CorrelationsSection())
    registry.register(TrainingLoadSection())
    registry.register(RecoveryDashboardSection())
    registry.register(StrengthProgressionSection())
    registry.register(SleepAnalysisSection())
    registry.register(BodyCompositionSection())
    
    sections = registry.list_sections()
    
    # Should be ordered by order field
    assert len(sections) == 6
    assert sections[0].metadata.order == 1  # Recovery
    assert sections[1].metadata.order == 2  # Sleep
    assert sections[2].metadata.order == 3  # Training
    assert sections[3].metadata.order == 4  # Body Composition
    assert sections[4].metadata.order == 5  # Strength
    assert sections[5].metadata.order == 6  # Correlations


def test_correlations_section_with_complete_workflow(sample_daily_metrics):
    """Test complete workflow: register multiple sections and generate correlations."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    
    registry = SectionRegistry()
    
    # Register multiple sections
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(CorrelationsSection())
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Generate all sections that can be generated
        generated_files = []
        for section in registry.list_sections():
            if section.can_generate(sample_daily_metrics):
                result = section.generate(sample_daily_metrics, viz_engine, output_dir)
                if result:
                    generated_files.append(result)
        
        # Should have generated at least the correlations section
        assert len(generated_files) >= 1
        
        # Check that correlations file exists
        correlations_file = output_dir / "correlations.png"
        assert correlations_file.exists()


def test_correlations_section_metadata_consistency():
    """Test that correlations section metadata is consistent with other sections."""
    section = CorrelationsSection()
    metadata = section.metadata
    
    # Check required fields
    assert metadata.name is not None
    assert metadata.title is not None
    assert metadata.order > 0
    assert len(metadata.required_metrics) > 0
    
    # Check that order is 6 (after strength progression)
    assert metadata.order == 6
    
    # Check that name matches expected pattern
    assert metadata.name == "correlations"
    assert metadata.title == "Metric Correlations"
