"""Integration tests for Recovery Dashboard section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.recovery import RecoveryDashboardSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with recovery data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60 + i % 10 for i in range(len(dates))],
        "hrv": [50 + i % 15 for i in range(len(dates))],
        "vo2max": [45 + i % 5 for i in range(len(dates))],
        "wrist_temp_delta": [0.1 * (i % 5) for i in range(len(dates))],
        "hr_recovery": [25 + i % 8 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


def test_recovery_section_can_be_registered():
    """Test that recovery section can be registered in the section registry."""
    registry = SectionRegistry()
    section = RecoveryDashboardSection()
    
    registry.register(section)
    
    retrieved = registry.get("recovery_dashboard")
    assert retrieved is not None
    assert retrieved.metadata.name == "recovery_dashboard"


def test_recovery_section_appears_in_list():
    """Test that recovery section appears in the section list."""
    registry = SectionRegistry()
    section = RecoveryDashboardSection()
    
    registry.register(section)
    
    sections = registry.list_sections()
    assert len(sections) == 1
    assert sections[0].metadata.name == "recovery_dashboard"


def test_recovery_section_ordering():
    """Test that recovery section has correct order."""
    section = RecoveryDashboardSection()
    assert section.metadata.order == 1


def test_end_to_end_generation(sample_daily_metrics):
    """Test end-to-end generation through registry."""
    registry = SectionRegistry()
    section = RecoveryDashboardSection()
    registry.register(section)
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Get section from registry
        recovery_section = registry.get("recovery_dashboard")
        
        # Check if it can generate
        assert recovery_section.can_generate(sample_daily_metrics)
        
        # Generate
        result = recovery_section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "recovery_dashboard.png"
