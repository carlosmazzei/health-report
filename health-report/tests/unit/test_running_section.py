"""Unit tests for Running Form section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.running import RunningFormSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with running form data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Create realistic running form data
    # Simulate varying running metrics
    data = pd.DataFrame({
        "run_power_w": [250 + (i % 10) * 20 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_cadence_spm": [175 + (i % 5) * 2 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_stride_m": [1.2 + (i % 8) * 0.05 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_vert_osc_cm": [8.0 + (i % 6) * 0.5 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_gct_ms": [240 + (i % 7) * 10 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        # Optional rolling averages
        "run_power_w_7d": [260 for _ in range(len(dates))],
        "run_cadence_spm_7d": [176 for _ in range(len(dates))],
        "run_stride_m_7d": [1.25 for _ in range(len(dates))],
        "run_vert_osc_cm_7d": [8.5 for _ in range(len(dates))],
        "run_gct_ms_7d": [245 for _ in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required running form data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "run_cadence_spm": [175 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "run_stride_m": [1.2 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "run_vert_osc_cm": [8.0 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "run_gct_ms": [240 if i % 2 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required running form data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250 for _ in range(len(dates))],
        "run_cadence_spm": [175 for _ in range(len(dates))],
        # Missing run_stride_m, run_vert_osc_cm, run_gct_ms
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_running_section_metadata():
    """Test that running section has correct metadata."""
    section = RunningFormSection()
    metadata = section.metadata
    
    assert metadata.name == "running_form"
    assert metadata.title == "Running Form"
    assert metadata.order == 7
    assert set(metadata.required_metrics) == {
        "run_power_w", "run_cadence_spm", "run_stride_m", 
        "run_vert_osc_cm", "run_gct_ms"
    }
    assert set(metadata.optional_metrics) == {
        "run_power_w_7d", "run_cadence_spm_7d", "run_stride_m_7d",
        "run_vert_osc_cm_7d", "run_gct_ms_7d", "run_form_score"
    }


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = RunningFormSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = RunningFormSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = RunningFormSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "run_power_w": [float('nan')] * len(dates),
        "run_cadence_spm": [float('nan')] * len(dates),
        "run_stride_m": [float('nan')] * len(dates),
        "run_vert_osc_cm": [float('nan')] * len(dates),
        "run_gct_ms": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    assert section.can_generate(metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "running_form.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "nested" / "output"
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert output_dir.exists()


def test_generate_handles_sparse_data(viz_engine):
    """Test that generate handles sparse data with many NaN values."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Create data with some NaN values (only running on some days)
    data = pd.DataFrame({
        "run_power_w": [250 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "run_cadence_spm": [175 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "run_stride_m": [1.2 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "run_vert_osc_cm": [8.0 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "run_gct_ms": [240 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_optimal_cadence(viz_engine):
    """Test that generate handles optimal cadence values (170-180 spm)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250 for _ in range(len(dates))],
        "run_cadence_spm": [175 for _ in range(len(dates))],  # Optimal cadence
        "run_stride_m": [1.2 for _ in range(len(dates))],
        "run_vert_osc_cm": [8.0 for _ in range(len(dates))],
        "run_gct_ms": [240 for _ in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_high_power(viz_engine):
    """Test that generate handles high running power values."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [400 for _ in range(len(dates))],  # High power
        "run_cadence_spm": [180 for _ in range(len(dates))],
        "run_stride_m": [1.5 for _ in range(len(dates))],
        "run_vert_osc_cm": [10.0 for _ in range(len(dates))],
        "run_gct_ms": [260 for _ in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_low_vertical_oscillation(viz_engine):
    """Test that generate handles low vertical oscillation (efficient running)."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250 for _ in range(len(dates))],
        "run_cadence_spm": [175 for _ in range(len(dates))],
        "run_stride_m": [1.2 for _ in range(len(dates))],
        "run_vert_osc_cm": [6.0 for _ in range(len(dates))],  # Low vertical oscillation
        "run_gct_ms": [220 for _ in range(len(dates))],  # Low ground contact time
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_varying_stride_length(viz_engine):
    """Test that generate handles varying stride lengths."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    # Simulate varying stride length (different paces)
    data = pd.DataFrame({
        "run_power_w": [200 + i * 10 for i in range(len(dates))],
        "run_cadence_spm": [175 for _ in range(len(dates))],
        "run_stride_m": [1.0 + i * 0.02 for i in range(len(dates))],  # Increasing stride
        "run_vert_osc_cm": [8.0 for _ in range(len(dates))],
        "run_gct_ms": [240 for _ in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_rolling_averages(sample_daily_metrics, viz_engine):
    """Test that generate includes rolling averages when available."""
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        # The sample_daily_metrics fixture includes rolling averages


def test_generate_without_rolling_averages(minimal_daily_metrics, viz_engine):
    """Test that generate works without rolling averages."""
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        # The minimal_daily_metrics fixture does not include rolling averages


def test_generate_with_single_data_point(viz_engine):
    """Test that generate handles a single data point."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-01", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250],
        "run_cadence_spm": [175],
        "run_stride_m": [1.2],
        "run_vert_osc_cm": [8.0],
        "run_gct_ms": [240],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = RunningFormSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
