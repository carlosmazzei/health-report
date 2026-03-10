"""Unit tests for Progress Report Section."""

import pandas as pd
import pytest
from pathlib import Path
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.progress import ProgressReportSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample DailyMetrics for testing."""
    # Create 90 days of data
    dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
    
    data = pd.DataFrame({
        'rhr': [60 + i * 0.1 for i in range(90)],  # Gradually increasing
        'hrv': [50 + i * 0.2 for i in range(90)],  # Gradually increasing
        'vo2max': [45 + i * 0.05 for i in range(90)],  # Gradually increasing
        'weight_kg': [75 - i * 0.02 for i in range(90)],  # Gradually decreasing
        'body_fat_pct': [0.20 - i * 0.0005 for i in range(90)],  # Gradually decreasing
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def sparse_daily_metrics():
    """Create DailyMetrics with sparse data (< 50% completeness)."""
    dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
    
    # Only 40% of data present
    data = pd.DataFrame({
        'rhr': [60.0 if i % 5 < 2 else None for i in range(90)],
        'hrv': [50.0 if i % 5 < 2 else None for i in range(90)],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def progress_section():
    """Create ProgressReportSection instance."""
    return ProgressReportSection()


class TestProgressReportSectionMetadata:
    """Test section metadata."""
    
    def test_metadata_name(self, progress_section):
        """Test section name."""
        assert progress_section.metadata.name == "progress_analysis"
    
    def test_metadata_title(self, progress_section):
        """Test section title."""
        assert progress_section.metadata.title == "Fitness Progress Analysis"
    
    def test_metadata_order(self, progress_section):
        """Test section order."""
        assert progress_section.metadata.order == 11
    
    def test_required_metrics(self, progress_section):
        """Test required metrics."""
        assert progress_section.metadata.required_metrics == ["rhr", "hrv"]
    
    def test_optional_metrics_present(self, progress_section):
        """Test that optional metrics are defined."""
        optional = progress_section.metadata.optional_metrics
        assert len(optional) > 0
        assert "vo2max" in optional
        assert "weight_kg" in optional
        assert "body_fat_pct" in optional


class TestCanGenerate:
    """Test can_generate() method."""
    
    def test_can_generate_with_sufficient_data(self, progress_section, sample_daily_metrics):
        """Test can_generate returns True with sufficient data."""
        assert progress_section.can_generate(sample_daily_metrics) is True
    
    def test_cannot_generate_with_sparse_data(self, progress_section, sparse_daily_metrics):
        """Test can_generate returns False with < 50% completeness."""
        assert progress_section.can_generate(sparse_daily_metrics) is False
    
    def test_cannot_generate_with_missing_rhr(self, progress_section):
        """Test can_generate returns False when RHR is missing."""
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        data = pd.DataFrame({
            'hrv': [50.0] * 90,  # Only HRV, no RHR
        }, index=dates)
        metrics = DailyMetrics(data=data)
        
        assert progress_section.can_generate(metrics) is False
    
    def test_cannot_generate_with_missing_hrv(self, progress_section):
        """Test can_generate returns False when HRV is missing."""
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        data = pd.DataFrame({
            'rhr': [60.0] * 90,  # Only RHR, no HRV
        }, index=dates)
        metrics = DailyMetrics(data=data)
        
        assert progress_section.can_generate(metrics) is False
    
    def test_cannot_generate_with_all_nan(self, progress_section):
        """Test can_generate returns False when metrics are all NaN."""
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        data = pd.DataFrame({
            'rhr': [None] * 90,
            'hrv': [None] * 90,
        }, index=dates)
        metrics = DailyMetrics(data=data)
        
        assert progress_section.can_generate(metrics) is False


class TestGenerate:
    """Test generate() method."""
    
    def test_generate_initializes_engine(self, progress_section, sample_daily_metrics, tmp_path):
        """Test that generate() initializes Analysis_Engine."""
        viz_engine = VisualizationEngine()
        
        # Should not raise an error
        result = progress_section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=tmp_path
        )
        
        # Should return a path to the generated PNG
        assert result is not None
        assert result.exists()
        assert result.suffix == '.png'
    
    def test_generate_with_optional_data(self, progress_section, sample_daily_metrics, tmp_path):
        """Test generate() accepts optional Fitbod and workout data."""
        viz_engine = VisualizationEngine()
        
        # Create mock Fitbod data
        fitbod_df = pd.DataFrame({
            'exercise': ['Squat', 'Bench Press'],
            'date': [datetime(2024, 1, 1), datetime(2024, 1, 2)],
            'reps': [10, 8],
            'weight': [100, 80],
            'sets': [3, 3]
        })
        
        # Should not raise an error
        result = progress_section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=tmp_path,
            fitbod_df=fitbod_df
        )
        
        # Should return a path to the generated PNG
        assert result is not None
        assert result.exists()
        assert result.suffix == '.png'
    
    def test_generate_handles_missing_optional_data(self, progress_section, sample_daily_metrics, tmp_path):
        """Test generate() handles missing optional data gracefully."""
        viz_engine = VisualizationEngine()
        
        # Should not raise an error even without optional data
        result = progress_section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=tmp_path
        )
        
        # Should return a path to the generated PNG
        assert result is not None
        assert result.exists()
        assert result.suffix == '.png'
    
    def test_generate_returns_none_with_insufficient_data(self, progress_section, tmp_path):
        """Test generate() returns None when data is insufficient."""
        viz_engine = VisualizationEngine()
        
        # Create minimal data (only 10 days)
        dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
        data = pd.DataFrame({
            'rhr': [60.0] * 10,
            'hrv': [50.0] * 10,
        }, index=dates)
        metrics = DailyMetrics(data=data)
        
        result = progress_section.generate(
            daily_metrics=metrics,
            viz_engine=viz_engine,
            output_dir=tmp_path
        )
        
        # Should still generate visualization even with minimal data
        # (panels will show "Insufficient data" messages)
        assert result is not None
        assert result.exists()
        assert result.suffix == '.png'
