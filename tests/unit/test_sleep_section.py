"""Unit tests for Sleep Analysis section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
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
        "sleep_total_min": [330 + i % 50 for i in range(len(dates))],
        "sleep_inbed_min": [400 + i % 60 for i in range(len(dates))],
        "sleep_awake_min": [20 + i % 15 for i in range(len(dates))],
        "sleep_rem_min_7d": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min_7d": [180 + i % 40 for i in range(len(dates))],
        "sleep_deep_min_7d": [60 + i % 20 for i in range(len(dates))],
        "sleep_efficiency_7d": [85 + i % 10 for i in range(len(dates))],
        "sleep_total_min_7d": [330 + i % 50 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required sleep data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "sleep_rem_min": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min": [180 + i % 40 for i in range(len(dates))],
        "sleep_deep_min": [60 + i % 20 for i in range(len(dates))],
        "sleep_efficiency": [85 + i % 10 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required sleep data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "sleep_rem_min": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min": [180 + i % 40 for i in range(len(dates))],
        # Missing sleep_deep_min and sleep_efficiency
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_sleep_section_metadata():
    """Test that sleep section has correct metadata."""
    section = SleepAnalysisSection()
    metadata = section.metadata
    
    assert metadata.name == "sleep_analysis"
    assert metadata.title == "Sleep Analysis"
    assert metadata.order == 2
    assert set(metadata.required_metrics) == {
        "sleep_rem_min", "sleep_core_min", "sleep_deep_min", "sleep_efficiency"
    }
    assert "sleep_total_min" in metadata.optional_metrics
    assert "sleep_rem_min_7d" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = SleepAnalysisSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = SleepAnalysisSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = SleepAnalysisSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "sleep_rem_min": [float('nan')] * len(dates),
        "sleep_core_min": [float('nan')] * len(dates),
        "sleep_deep_min": [float('nan')] * len(dates),
        "sleep_efficiency": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = SleepAnalysisSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = SleepAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "sleep_analysis.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = SleepAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = SleepAnalysisSection()
    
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
        "sleep_rem_min": [90 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "sleep_core_min": [180 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "sleep_deep_min": [60 if i % 4 == 0 else float('nan') for i in range(len(dates))],
        "sleep_efficiency": [85 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = SleepAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_without_optional_inbed_data(viz_engine):
    """Test that generate works without optional time in bed data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "sleep_rem_min": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min": [180 + i % 40 for i in range(len(dates))],
        "sleep_deep_min": [60 + i % 20 for i in range(len(dates))],
        "sleep_efficiency": [85 + i % 10 for i in range(len(dates))],
        # No sleep_inbed_min or sleep_total_min
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = SleepAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_awake_time_only(viz_engine):
    """Test that generate works with awake time but no inbed time."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "sleep_rem_min": [90 + i % 30 for i in range(len(dates))],
        "sleep_core_min": [180 + i % 40 for i in range(len(dates))],
        "sleep_deep_min": [60 + i % 20 for i in range(len(dates))],
        "sleep_efficiency": [85 + i % 10 for i in range(len(dates))],
        "sleep_awake_min": [20 + i % 15 for i in range(len(dates))],
        # No sleep_inbed_min or sleep_total_min
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = SleepAnalysisSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
