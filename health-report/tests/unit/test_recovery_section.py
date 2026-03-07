"""Unit tests for Recovery Dashboard section."""

import tempfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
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
        "rhr_7d": [60 + i % 10 for i in range(len(dates))],
        "hrv_7d": [50 + i % 15 for i in range(len(dates))],
        "vo2max_7d": [45 + i % 5 for i in range(len(dates))],
        "wrist_temp_delta_7d": [0.1 * (i % 5) for i in range(len(dates))],
        "hr_recovery_7d": [25 + i % 8 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required recovery data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60 + i % 10 for i in range(len(dates))],
        "hrv": [50 + i % 15 for i in range(len(dates))],
        "vo2max": [45 + i % 5 for i in range(len(dates))],
        "wrist_temp_delta": [0.1 * (i % 5) for i in range(len(dates))],
        "hr_recovery": [25 + i % 8 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required recovery data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "rhr": [60 + i % 10 for i in range(len(dates))],
        "hrv": [50 + i % 15 for i in range(len(dates))],
        # Missing vo2max, wrist_temp_delta, hr_recovery
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_recovery_section_metadata():
    """Test that recovery section has correct metadata."""
    section = RecoveryDashboardSection()
    metadata = section.metadata
    
    assert metadata.name == "recovery_dashboard"
    assert metadata.title == "Recovery Dashboard"
    assert metadata.order == 1
    assert set(metadata.required_metrics) == {
        "rhr", "hrv", "vo2max", "wrist_temp_delta", "hr_recovery"
    }
    assert "rhr_7d" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = RecoveryDashboardSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = RecoveryDashboardSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = RecoveryDashboardSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [float('nan')] * len(dates),
        "hrv": [float('nan')] * len(dates),
        "vo2max": [float('nan')] * len(dates),
        "wrist_temp_delta": [float('nan')] * len(dates),
        "hr_recovery": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RecoveryDashboardSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = RecoveryDashboardSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "recovery_dashboard.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = RecoveryDashboardSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = RecoveryDashboardSection()
    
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
        "rhr": [60 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "hrv": [50 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "vo2max": [45 if i % 4 == 0 else float('nan') for i in range(len(dates))],
        "wrist_temp_delta": [0.1 if i % 5 == 0 else float('nan') for i in range(len(dates))],
        "hr_recovery": [25 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RecoveryDashboardSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
