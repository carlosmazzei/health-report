"""Integration tests for Wellness section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.wellness import WellnessSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with wellness data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "spo2": [97 + i % 3 for i in range(len(dates))],
        "resp_rate": [14 + i % 4 for i in range(len(dates))],
        "noise_db": [60 + i % 20 for i in range(len(dates))],
        "daylight_min": [30 + i % 60 for i in range(len(dates))],
        "mindful_min": [5 + i % 15 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


def test_wellness_section_can_be_registered():
    """Test that wellness section can be registered in the section registry."""
    registry = SectionRegistry()
    section = WellnessSection()
    
    registry.register(section)
    
    retrieved = registry.get("wellness")
    assert retrieved is not None
    assert retrieved.metadata.name == "wellness"


def test_wellness_section_appears_in_list():
    """Test that wellness section appears in the section list."""
    registry = SectionRegistry()
    section = WellnessSection()
    
    registry.register(section)
    
    sections = registry.list_sections()
    assert len(sections) == 1
    assert sections[0].metadata.name == "wellness"


def test_wellness_section_ordering():
    """Test that wellness section has correct order."""
    section = WellnessSection()
    assert section.metadata.order == 8


def test_end_to_end_generation(sample_daily_metrics):
    """Test end-to-end generation through registry."""
    registry = SectionRegistry()
    section = WellnessSection()
    registry.register(section)
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Get section from registry
        wellness_section = registry.get("wellness")
        
        # Check if it can generate
        assert wellness_section.can_generate(sample_daily_metrics)
        
        # Generate
        result = wellness_section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "wellness.png"
