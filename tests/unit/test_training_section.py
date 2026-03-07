"""Unit tests for Training Load section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.training import TrainingLoadSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with training load data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Create realistic training load data
    # Simulate varying workout intensity
    workout_loads = [300 + (i % 7) * 100 if i % 3 != 0 else 0 for i in range(len(dates))]
    
    data = pd.DataFrame({
        "workout_load": workout_loads,
        "acwr_acute": [250 + i * 5 for i in range(len(dates))],
        "acwr_chronic": [200 + i * 3 for i in range(len(dates))],
        "acwr": [1.0 + 0.01 * (i % 20 - 10) for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required training load data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [300 if i % 2 == 0 else 0 for i in range(len(dates))],
        "acwr_acute": [250 for _ in range(len(dates))],
        "acwr_chronic": [200 for _ in range(len(dates))],
        "acwr": [1.25 for _ in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required training load data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [300 if i % 2 == 0 else 0 for i in range(len(dates))],
        "acwr_acute": [250 for _ in range(len(dates))],
        # Missing acwr_chronic and acwr
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_training_section_metadata():
    """Test that training section has correct metadata."""
    section = TrainingLoadSection()
    metadata = section.metadata
    
    assert metadata.name == "training_load"
    assert metadata.title == "Training Load"
    assert metadata.order == 3
    assert set(metadata.required_metrics) == {
        "workout_load", "acwr_acute", "acwr_chronic", "acwr"
    }
    assert metadata.optional_metrics == []


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = TrainingLoadSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = TrainingLoadSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = TrainingLoadSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "workout_load": [float('nan')] * len(dates),
        "acwr_acute": [float('nan')] * len(dates),
        "acwr_chronic": [float('nan')] * len(dates),
        "acwr": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = TrainingLoadSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "training_load.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = TrainingLoadSection()
    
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
        "workout_load": [300 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "acwr_acute": [250 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "acwr_chronic": [200 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "acwr": [1.0 if i % 2 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_high_acwr(viz_engine):
    """Test that generate handles high ACWR values (injury risk zone)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [500 for _ in range(len(dates))],
        "acwr_acute": [400 for _ in range(len(dates))],
        "acwr_chronic": [250 for _ in range(len(dates))],
        "acwr": [1.6 for _ in range(len(dates))],  # High ACWR (injury risk)
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_low_acwr(viz_engine):
    """Test that generate handles low ACWR values (detraining risk zone)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [100 for _ in range(len(dates))],
        "acwr_acute": [150 for _ in range(len(dates))],
        "acwr_chronic": [250 for _ in range(len(dates))],
        "acwr": [0.6 for _ in range(len(dates))],  # Low ACWR (detraining risk)
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_zero_workout_load(viz_engine):
    """Test that generate handles periods with no workouts."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "workout_load": [0 for _ in range(len(dates))],
        "acwr_acute": [50 for _ in range(len(dates))],
        "acwr_chronic": [100 for _ in range(len(dates))],
        "acwr": [0.5 for _ in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = TrainingLoadSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
