"""Unit tests for Wellness section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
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
        "spo2_7d": [97 + i % 3 for i in range(len(dates))],
        "resp_rate_7d": [14 + i % 4 for i in range(len(dates))],
        "noise_db_7d": [60 + i % 20 for i in range(len(dates))],
        "daylight_min_7d": [30 + i % 60 for i in range(len(dates))],
        "mindful_min_7d": [5 + i % 15 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required wellness data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "spo2": [97 + i % 3 for i in range(len(dates))],
        "resp_rate": [14 + i % 4 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required wellness data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "spo2": [97 + i % 3 for i in range(len(dates))],
        # Missing resp_rate
        "noise_db": [60 + i % 20 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_wellness_section_metadata():
    """Test that wellness section has correct metadata."""
    section = WellnessSection()
    metadata = section.metadata
    
    assert metadata.name == "wellness"
    assert metadata.title == "Wellness Metrics"
    assert metadata.order == 8
    assert set(metadata.required_metrics) == {"spo2", "resp_rate"}
    assert "noise_db" in metadata.optional_metrics
    assert "daylight_min" in metadata.optional_metrics
    assert "mindful_min" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = WellnessSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = WellnessSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = WellnessSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "spo2": [float('nan')] * len(dates),
        "resp_rate": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = WellnessSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = WellnessSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "wellness.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = WellnessSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = WellnessSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "nested" / "output"
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert output_dir.exists()


def test_generate_handles_sparse_data(viz_engine):
    """Test that generate handles sparse data with many NaN values."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Create data with some NaN values
    data = pd.DataFrame({
        "spo2": [97 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "resp_rate": [14 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "noise_db": [60 if i % 4 == 0 else float('nan') for i in range(len(dates))],
        "daylight_min": [30 if i % 5 == 0 else float('nan') for i in range(len(dates))],
        "mindful_min": [5 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = WellnessSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_handles_missing_optional_metrics(minimal_daily_metrics, viz_engine):
    """Test that generate gracefully handles missing optional metrics."""
    section = WellnessSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        # Should still generate successfully with only required metrics
        assert result is not None
        assert result.exists()
