"""Unit tests for Hydration Analysis example section."""

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.hydration_example import HydrationAnalysisSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with hydration data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "water_intake_l": np.random.uniform(2.0, 4.0, len(dates)),
        "active_cal": np.random.randint(300, 800, len(dates)),
        "steps": np.random.randint(5000, 15000, len(dates)),
        "workout_load": np.random.randint(0, 500, len(dates)),
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required hydration data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "water_intake_l": np.random.uniform(2.0, 4.0, len(dates)),
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def insufficient_daily_metrics():
    """Create daily metrics with insufficient data points."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-05", freq="D")  # Only 5 days
    
    data = pd.DataFrame({
        "water_intake_l": np.random.uniform(2.0, 4.0, len(dates)),
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing required hydration data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "steps": np.random.randint(5000, 15000, len(dates)),
        # Missing water_intake_l
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_hydration_section_metadata():
    """Test that hydration section has correct metadata."""
    section = HydrationAnalysisSection()
    metadata = section.metadata
    
    assert metadata.name == "hydration_analysis"
    assert metadata.title == "Hydration Analysis"
    assert metadata.order == 10
    assert metadata.required_metrics == ["water_intake_l"]
    assert "active_cal" in metadata.optional_metrics
    assert "steps" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all metrics are present."""
    section = HydrationAnalysisSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = HydrationAnalysisSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_insufficient_data(insufficient_daily_metrics):
    """Test can_generate returns False when less than 7 days of data."""
    section = HydrationAnalysisSection()
    assert section.can_generate(insufficient_daily_metrics) is False


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = HydrationAnalysisSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "water_intake_l": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = HydrationAnalysisSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = HydrationAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "hydration_analysis.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = HydrationAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_handles_missing_optional_metrics(minimal_daily_metrics, viz_engine):
    """Test that generate handles missing optional metrics gracefully."""
    section = HydrationAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        # Should not raise an error even without optional metrics
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_hydration_goal_constant():
    """Test that hydration goal constant is defined."""
    section = HydrationAnalysisSection()
    assert hasattr(section, 'HYDRATION_GOAL_L')
    assert section.HYDRATION_GOAL_L == 3.0


def test_section_implements_report_section_interface():
    """Test that section properly implements ReportSection interface."""
    section = HydrationAnalysisSection()
    
    # Check that all required methods exist
    assert hasattr(section, 'metadata')
    assert hasattr(section, 'can_generate')
    assert hasattr(section, 'generate')
    
    # Check that metadata is a property
    assert isinstance(section.metadata, type(section.metadata))
