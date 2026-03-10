"""Unit tests for Analysis_Engine Phase 1 implementation.

Tests the basic structure and fitness trend analysis functionality.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine, Trend_Analyzer
from health_report.processing.analysis_schema import TrendInfo, FitnessTrendResult


class TestAnalysisEngineInitialization:
    """Test Analysis_Engine initialization."""
    
    def test_init_with_valid_data(self):
        """Test initialization with valid DailyMetrics."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(55, 75, len(dates)),
            'hrv': np.random.uniform(30, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        assert engine.daily_metrics is not None
        assert engine.start_date == dates[0]
        assert engine.end_date == dates[-1]
        assert engine.analysis_period_days == 365
    
    def test_init_with_none_raises_error(self):
        """Test that None daily_metrics raises ValueError."""
        with pytest.raises(ValueError, match="daily_metrics cannot be None"):
            Analysis_Engine(None)
    
    def test_init_with_empty_data_raises_error(self):
        """Test that empty DailyMetrics raises ValueError."""
        empty_data = pd.DataFrame()
        daily_metrics = DailyMetrics(data=empty_data)
        
        with pytest.raises(ValueError, match="daily_metrics cannot be None or empty"):
            Analysis_Engine(daily_metrics)
    
    def test_init_with_optional_data(self):
        """Test initialization with optional Fitbod and workout data."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(55, 75, len(dates)),
            'hrv': np.random.uniform(30, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        fitbod_df = pd.DataFrame({'exercise': ['Squat'], 'weight': [100]})
        workout_df = pd.DataFrame({'type': ['Running'], 'duration': [30]})
        
        engine = Analysis_Engine(daily_metrics, fitbod_df=fitbod_df, workout_df=workout_df)
        
        assert engine.fitbod_df is not None
        assert engine.workout_df is not None


class TestTrendAnalyzer:
    """Test Trend_Analyzer functionality."""
    
    def test_analyze_improving_trend(self):
        """Test detection of improving trend (increasing values)."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Create linearly increasing data
        values = np.linspace(40, 60, len(dates)) + np.random.normal(0, 2, len(dates))
        data = pd.DataFrame({'hrv': values}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('hrv', 'ms per month', lower_is_better=False)
        
        assert trend is not None
        assert trend.metric_name == 'hrv'
        assert trend.direction == 'improving'
        assert trend.rate_of_change > 0
        assert trend.is_significant
    
    def test_analyze_declining_trend(self):
        """Test detection of declining trend (decreasing values)."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Create linearly decreasing data
        values = np.linspace(75, 55, len(dates)) + np.random.normal(0, 2, len(dates))
        data = pd.DataFrame({'rhr': values}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('rhr', 'bpm per month', lower_is_better=True)
        
        assert trend is not None
        assert trend.metric_name == 'rhr'
        assert trend.direction == 'improving'  # Lower RHR is better
        assert trend.rate_of_change < 0
        assert trend.is_significant
    
    def test_analyze_stable_trend(self):
        """Test detection of stable trend (no significant change)."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Create flat data with noise
        values = np.full(len(dates), 60.0) + np.random.normal(0, 5, len(dates))
        data = pd.DataFrame({'rhr': values}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('rhr', 'bpm per month', lower_is_better=True)
        
        assert trend is not None
        assert trend.metric_name == 'rhr'
        assert trend.direction == 'stable'
        assert not trend.is_significant
    
    def test_analyze_missing_metric(self):
        """Test handling of missing metric."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({'rhr': np.random.uniform(55, 75, len(dates))}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('vo2max', 'ml/kg/min per month')
        
        assert trend is None
    
    def test_analyze_insufficient_data(self):
        """Test handling of insufficient data points."""
        dates = pd.date_range('2024-01-01', '2024-01-05', freq='D')  # Only 5 days
        data = pd.DataFrame({'rhr': [60, 62, 58, 61, 59]}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('rhr', 'bpm per month')
        
        assert trend is None
    
    def test_baseline_and_current_calculation(self):
        """Test baseline and current value calculations."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # First 30 days average 60, last 30 days average 50
        values = np.concatenate([
            np.full(30, 60.0),
            np.linspace(60, 50, len(dates) - 60),
            np.full(30, 50.0)
        ])
        data = pd.DataFrame({'rhr': values}, index=dates)
        
        analyzer = Trend_Analyzer(data, dates[0], dates[-1])
        trend = analyzer.analyze_metric('rhr', 'bpm per month', lower_is_better=True)
        
        assert trend is not None
        assert abs(trend.baseline_value - 60.0) < 1.0
        assert abs(trend.current_value - 50.0) < 1.0
        assert abs(trend.percent_change - (-16.67)) < 1.0  # (50-60)/60 * 100


class TestFitnessTrendAnalysis:
    """Test fitness trend analysis functionality."""
    
    def test_analyze_fitness_trends_with_required_metrics(self):
        """Test fitness trend analysis with RHR and HRV."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.linspace(70, 60, len(dates)),
            'hrv': np.linspace(40, 50, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        assert result is not None
        assert isinstance(result, FitnessTrendResult)
        assert result.rhr_trend is not None
        assert result.hrv_trend is not None
        assert result.vo2max_trend is None  # Not provided
        assert result.hr_recovery_trend is None  # Not provided
        assert 0 <= result.composite_score <= 100
    
    def test_analyze_fitness_trends_with_all_metrics(self):
        """Test fitness trend analysis with all optional metrics."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.linspace(70, 60, len(dates)),
            'hrv': np.linspace(40, 50, len(dates)),
            'vo2max': np.linspace(40, 45, len(dates)),
            'hr_recovery': np.linspace(20, 25, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        assert result is not None
        assert result.vo2max_trend is not None
        assert result.hr_recovery_trend is not None
    
    def test_analyze_fitness_trends_missing_required_metrics(self):
        """Test that missing required metrics returns None."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'vo2max': np.linspace(40, 45, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        assert result is None
    
    def test_significant_improvements_detection(self):
        """Test detection of significant improvements (≥5% change)."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.linspace(70, 60, len(dates)),  # ~14% improvement
            'hrv': np.linspace(40, 50, len(dates)),  # 25% improvement
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        assert result is not None
        # Both metrics should show significant improvement
        assert len(result.significant_improvements) >= 1


class TestPlaceholderMethods:
    """Test that placeholder methods don't crash."""
    
    def test_placeholder_methods_return_none(self):
        """Test that unimplemented methods return None gracefully."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(55, 75, len(dates)),
            'hrv': np.random.uniform(30, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        # These should all return None without crashing (unimplemented methods)
        assert engine.analyze_body_composition() is None
        assert engine.analyze_strength_progression() is None
        # analyze_correlations(), generate_progress_summary(), compare_time_periods(), 
        # and validate_data_quality() are now implemented and should return results
        assert engine.analyze_correlations() is not None
        assert engine.analyze_training_load() is None
        assert engine.generate_progress_summary() is not None
        assert engine.compare_time_periods() is not None
    
    def test_validate_data_quality_returns_report(self):
        """Test that data quality validation returns a report."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(55, 75, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        report = engine.validate_data_quality()
        
        assert report is not None
        assert hasattr(report, 'metric_quality')
        assert hasattr(report, 'overall_completeness')
