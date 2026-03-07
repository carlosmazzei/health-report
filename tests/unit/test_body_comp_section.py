"""Unit tests for Body Composition section."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.body_comp import BodyCompositionSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with body composition data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [0.15 + i * 0.001 for i in range(len(dates))],  # Stored as decimal
        "lean_mass_kg": [63.75 + i * 0.08 for i in range(len(dates))],
        "muscle_mass_kg": [35.0 + i * 0.05 for i in range(len(dates))],
        "weight_kg_7d": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct_7d": [0.15 + i * 0.001 for i in range(len(dates))],
        "lean_mass_kg_7d": [63.75 + i * 0.08 for i in range(len(dates))],
        "muscle_mass_kg_7d": [35.0 + i * 0.05 for i in range(len(dates))],
        "water_pct": [0.60 for _ in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def sample_with_segmental():
    """Create sample daily metrics with segmental body composition data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [0.15 + i * 0.001 for i in range(len(dates))],
        "lean_mass_kg": [63.75 + i * 0.08 for i in range(len(dates))],
        "muscle_mass_kg": [35.0 + i * 0.05 for i in range(len(dates))],
        "seg_muscle_l_arm": [3.5 + i * 0.01 for i in range(len(dates))],
        "seg_muscle_r_arm": [3.6 + i * 0.01 for i in range(len(dates))],
        "seg_muscle_trunk": [20.0 + i * 0.02 for i in range(len(dates))],
        "seg_muscle_l_leg": [8.0 + i * 0.015 for i in range(len(dates))],
        "seg_muscle_r_leg": [8.1 + i * 0.015 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def minimal_daily_metrics():
    """Create minimal daily metrics with only required body composition data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [15.0 + i * 0.1 for i in range(len(dates))],  # Stored as percentage
        "lean_mass_kg": [63.75 + i * 0.08 for i in range(len(dates))],
        "muscle_mass_kg": [35.0 + i * 0.05 for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def incomplete_daily_metrics():
    """Create daily metrics missing some required body composition data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "weight_kg": [75.0 + i * 0.1 for i in range(len(dates))],
        "body_fat_pct": [0.15 + i * 0.001 for i in range(len(dates))],
        # Missing lean_mass_kg and muscle_mass_kg
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_body_comp_section_metadata():
    """Test that body composition section has correct metadata."""
    section = BodyCompositionSection()
    metadata = section.metadata
    
    assert metadata.name == "body_composition"
    assert metadata.title == "Body Composition"
    assert metadata.order == 4
    assert set(metadata.required_metrics) == {
        "weight_kg", "body_fat_pct", "lean_mass_kg", "muscle_mass_kg"
    }
    assert "weight_kg_7d" in metadata.optional_metrics
    assert "seg_muscle_l_arm" in metadata.optional_metrics


def test_can_generate_with_complete_data(sample_daily_metrics):
    """Test can_generate returns True when all required metrics are present."""
    section = BodyCompositionSection()
    assert section.can_generate(sample_daily_metrics) is True


def test_can_generate_with_minimal_data(minimal_daily_metrics):
    """Test can_generate returns True with only required metrics."""
    section = BodyCompositionSection()
    assert section.can_generate(minimal_daily_metrics) is True


def test_can_generate_with_segmental_data(sample_with_segmental):
    """Test can_generate returns True with segmental data."""
    section = BodyCompositionSection()
    assert section.can_generate(sample_with_segmental) is True


def test_can_generate_with_incomplete_data(incomplete_daily_metrics):
    """Test can_generate returns False when required metrics are missing."""
    section = BodyCompositionSection()
    assert section.can_generate(incomplete_daily_metrics) is False


def test_can_generate_with_empty_metrics():
    """Test can_generate returns False when metrics are all NaN."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "weight_kg": [float('nan')] * len(dates),
        "body_fat_pct": [float('nan')] * len(dates),
        "lean_mass_kg": [float('nan')] * len(dates),
        "muscle_mass_kg": [float('nan')] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = BodyCompositionSection()
    assert section.can_generate(metrics) is False


def test_has_segmental_data_returns_true(sample_with_segmental):
    """Test _has_segmental_data returns True when segmental data exists."""
    section = BodyCompositionSection()
    assert section._has_segmental_data(sample_with_segmental) is True


def test_has_segmental_data_returns_false(sample_daily_metrics):
    """Test _has_segmental_data returns False when no segmental data exists."""
    section = BodyCompositionSection()
    assert section._has_segmental_data(sample_daily_metrics) is False


def test_generate_creates_output_file(sample_daily_metrics, viz_engine):
    """Test that generate creates an output file."""
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "body_composition.png"
        assert result.stat().st_size > 0


def test_generate_with_minimal_data(minimal_daily_metrics, viz_engine):
    """Test that generate works with only required metrics."""
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(minimal_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_with_segmental_data(sample_with_segmental, viz_engine):
    """Test that generate works with segmental data."""
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(sample_with_segmental, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_creates_output_directory(sample_daily_metrics, viz_engine):
    """Test that generate creates output directory if it doesn't exist."""
    section = BodyCompositionSection()
    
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
        "weight_kg": [75.0 if i % 3 == 0 else float('nan') for i in range(len(dates))],
        "body_fat_pct": [0.15 if i % 2 == 0 else float('nan') for i in range(len(dates))],
        "lean_mass_kg": [63.75 if i % 4 == 0 else float('nan') for i in range(len(dates))],
        "muscle_mass_kg": [35.0 if i % 3 == 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_handles_percentage_conversion(viz_engine):
    """Test that generate correctly handles body fat percentage in decimal format."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-10", freq="D")
    
    # Body fat stored as decimal (0-1)
    data = pd.DataFrame({
        "weight_kg": [75.0] * len(dates),
        "body_fat_pct": [0.15] * len(dates),  # 15% stored as 0.15
        "lean_mass_kg": [63.75] * len(dates),
        "muscle_mass_kg": [35.0] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()


def test_generate_handles_percentage_as_percentage(viz_engine):
    """Test that generate correctly handles body fat percentage already in percentage format."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-10", freq="D")
    
    # Body fat stored as percentage (0-100)
    data = pd.DataFrame({
        "weight_kg": [75.0] * len(dates),
        "body_fat_pct": [15.0] * len(dates),  # 15% stored as 15.0
        "lean_mass_kg": [63.75] * len(dates),
        "muscle_mass_kg": [35.0] * len(dates),
    }, index=dates)
    
    metrics = DailyMetrics(data=data)
    section = BodyCompositionSection()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
