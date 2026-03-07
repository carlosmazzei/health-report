"""Unit tests for Correlations section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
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


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required correlation data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60.0 - i * 0.1 for i in range(len(dates))],
        "hrv": [50.0 + i * 0.5 for i in range(len(dates))],
        "vo2max": [45.0 + i * 0.05 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing required correlation data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60.0 - i * 0.1 for i in range(len(dates))],
        # Missing hrv
        "vo2max": [45.0 + i * 0.05 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def sparse_daily_metrics():
    """Create daily metrics with sparse data (many NaN values)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60.0 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "hrv": [50.0 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "vo2max": [45.0 if i % 4 == 0 else float('nan') for i in range(len(dates))],
        "sleep_total_min": [420.0 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_correlations_section_metadata():
    """Test that correlations section has correct metadata."""
    section = CorrelationsSection()
    metadata = section.metadata
    
    assert metadata.name == "correlations"
    assert metadata.title == "Metric Correlations"
    assert metadata.order == 6
    assert set(metadata.required_metrics) == {"rhr", "hrv"}
    assert "vo2max" in metadata.optional_metrics
    assert "sleep_total_min" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = CorrelationsSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with minimum required metrics."""
    section = CorrelationsSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = CorrelationsSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_insufficient_metrics():
    """Test can_generate returns False when fewer than 3 metrics available."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Only 2 metrics available
    data = pd.DataFrame({
        "rhr": [60.0 - i * 0.1 for i in range(len(dates))],
        "hrv": [50.0 + i * 0.5 for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = CorrelationsSection()
    assert section.can_generate(metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [float('nan')] * len(dates),
        "hrv": [float('nan')] * len(dates),
        "vo2max": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = CorrelationsSection()
    assert section.can_generate(metrics) is False


def test_get_available_metrics_returns_all(sample_daily_metrics):
    """Test _get_available_metrics returns all available metrics."""
    section = CorrelationsSection()
    available = section._get_available_metrics(sample_daily_metrics)
    
    # Should return all 9 correlation metrics
    assert len(available) == 9
    assert "rhr" in available
    assert "hrv" in available
    assert "vo2max" in available


def test_get_available_metrics_filters_sparse_data(sparse_daily_metrics):
    """Test _get_available_metrics filters out metrics with insufficient data."""
    section = CorrelationsSection()
    available = section._get_available_metrics(sparse_daily_metrics)
    
    # Should only include metrics with at least 10 non-null values
    assert len(available) >= 2  # At least rhr and hrv should have enough data


def test_get_available_metrics_with_minimal_data(minimal_daily_metrics):
    """Test _get_available_metrics with minimal data."""
    section = CorrelationsSection()
    available = section._get_available_metrics(minimal_daily_metrics)
    
    assert len(available) == 3
    assert "rhr" in available
    assert "hrv" in available
    assert "vo2max" in available


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = CorrelationsSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "correlations.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = CorrelationsSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = CorrelationsSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "nested" / "output"
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert output_dir.exists()


def test_generate_handles_sparse_data(sparse_daily_metrics, viz_engine):
    """Test that generate handles sparse data with many NaN values."""
    section = CorrelationsSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sparse_daily_metrics, viz_engine, output_dir)
        
        # Should still generate if we have at least 3 metrics with sufficient data
        if section.can_generate(sparse_daily_metrics):
            assert result is not None
            assert result.exists()


def test_generate_returns_none_with_insufficient_data(incomplete_daily_metrics, viz_engine):
    """Test that generate returns None when data is insufficient."""
    section = CorrelationsSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(incomplete_daily_metrics, viz_engine, output_dir)
        
        # Should return None because can_generate would be False
        assert result is None


def test_scatter_pairs_defined():
    """Test that scatter pairs are properly defined."""
    section = CorrelationsSection()
    
    assert len(section.SCATTER_PAIRS) > 0
    
    # Check structure of scatter pairs
    for pair in section.SCATTER_PAIRS:
        assert len(pair) == 3
        metric1, metric2, description = pair
        assert isinstance(metric1, str)
        assert isinstance(metric2, str)
        assert isinstance(description, str)


def test_correlation_metrics_defined():
    """Test that correlation metrics are properly defined."""
    section = CorrelationsSection()
    
    assert len(section.CORRELATION_METRICS) > 0
    
    # Check that all are strings
    for metric in section.CORRELATION_METRICS:
        assert isinstance(metric, str)
