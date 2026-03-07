"""Integration tests for Sleep Analysis section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.sleep import SleepAnalysisSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with sleep data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "sleep_rem_min": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min": [180 + i % 40 for i in range(len(dates))],
        "sleep_deep_min": [60 + i % 20 for i in range(len(dates))],
        "sleep_efficiency": [85 + i % 10 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


def test_sleep_section_can_be_registered():
    """Test that sleep section can be registered in the section registry."""
    registry = SectionRegistry()
    section = SleepAnalysisSection()
    
    registry.register(section)
    
    retrieved = registry.get("sleep_analysis")
    assert retrieved is not None
    assert retrieved.metadata.name == "sleep_analysis"


def test_sleep_section_appears_in_list():
    """Test that sleep section appears in the section list."""
    registry = SectionRegistry()
    section = SleepAnalysisSection()
    
    registry.register(section)
    
    sections = registry.list_sections()
    assert len(sections) == 1
    assert sections[0].metadata.name == "sleep_analysis"


def test_sleep_section_ordering():
    """Test that sleep section has correct order."""
    section = SleepAnalysisSection()
    assert section.metadata.order == 2


def test_end_to_end_generation(sample_daily_metrics):
    """Test end-to-end generation through registry."""
    registry = SectionRegistry()
    section = SleepAnalysisSection()
    registry.register(section)
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Get section from registry
        sleep_section = registry.get("sleep_analysis")
        
        # Check if it can generate
        assert sleep_section.can_generate(sample_daily_metrics)
        
        # Generate
        result = sleep_section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "sleep_analysis.png"


def test_multiple_sections_ordering():
    """Test that multiple sections are ordered correctly."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    
    registry = SectionRegistry()
    recovery_section = RecoveryDashboardSection()
    sleep_section = SleepAnalysisSection()
    
    # Register in reverse order
    registry.register(sleep_section)
    registry.register(recovery_section)
    
    sections = registry.list_sections()
    assert len(sections) == 2
    assert sections[0].metadata.name == "recovery_dashboard"
    assert sections[0].metadata.order == 1
    assert sections[1].metadata.name == "sleep_analysis"
    assert sections[1].metadata.order == 2
