"""Integration tests for Body Composition section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.body_comp import BodyCompositionSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with body composition data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [0.15 + i * 0.001 for i in range(len(dates))],
        "lean_mass_kg": [63.75 + i * 0.08 for i in range(len(dates))],
        "muscle_mass_kg": [35.0 + i * 0.05 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


def test_body_comp_section_can_be_registered():
    """Test that body composition section can be registered in the section registry."""
    registry = SectionRegistry()
    section = BodyCompositionSection()
    
    registry.register(section)
    
    retrieved = registry.get("body_composition")
    assert retrieved is not None
    assert retrieved.metadata.name == "body_composition"


def test_body_comp_section_appears_in_list():
    """Test that body composition section appears in the section list."""
    registry = SectionRegistry()
    section = BodyCompositionSection()
    
    registry.register(section)
    
    sections = registry.list_sections()
    assert len(sections) == 1
    assert sections[0].metadata.name == "body_composition"


def test_body_comp_section_ordering():
    """Test that body composition section has correct order."""
    section = BodyCompositionSection()
    assert section.metadata.order == 4


def test_end_to_end_generation(sample_daily_metrics):
    """Test end-to-end generation through registry."""
    registry = SectionRegistry()
    section = BodyCompositionSection()
    registry.register(section)
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Get section from registry
        body_comp_section = registry.get("body_composition")
        
        # Check if it can generate
        assert body_comp_section.can_generate(sample_daily_metrics)
        
        # Generate
        result = body_comp_section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "body_composition.png"


def test_multiple_sections_ordering():
    """Test that body composition section orders correctly with other sections."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    
    registry = SectionRegistry()
    
    # Register sections in random order
    registry.register(BodyCompositionSection())
    registry.register(RecoveryDashboardSection())
    registry.register(TrainingLoadSection())
    registry.register(SleepAnalysisSection())
    
    # Get ordered list
    sections = registry.list_sections()
    
    # Verify order
    assert len(sections) == 4
    assert sections[0].metadata.name == "recovery_dashboard"  # order 1
    assert sections[1].metadata.name == "sleep_analysis"      # order 2
    assert sections[2].metadata.name == "training_load"       # order 3
    assert sections[3].metadata.name == "body_composition"    # order 4
