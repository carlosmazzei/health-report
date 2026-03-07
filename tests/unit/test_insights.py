"""Unit tests for insights generation.

Tests cover:
- Trend calculation with various data patterns
- First/last value extraction
- Body composition insights
- Sleep insights
- Vitals and recovery insights
- Strength training insights
- Training load insights
- Complete insights generation
- Edge cases and missing data handling
"""

from datetime import datetime
import pandas as pd
import numpy as np
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.insights import (
    calculate_trend,
    format_first_last_change,
    format_average,
    generate_body_composition_insights,
    generate_sleep_insights,
    generate_vitals_insights,
    generate_strength_insights,
    generate_training_load_insights,
    generate_insights,
)


class TestTrendCalculation:
    """Tests for calculate_trend function."""
    
    def test_insufficient_data(self):
        """Test trend calculation with insufficient data points."""
        series = pd.Series([1.0, 2.0, 3.0])
        slope, intercept, r_squared, p_value = calculate_trend(series)
        
        assert slope is None
        assert intercept is None
        assert r_squared is None
        assert p_value is None
    
    def test_linear_increasing_trend(self):
        """Test trend calculation with perfect linear increase."""
        series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        slope, intercept, r_squared, p_value = calculate_trend(series)
        
        assert slope is not None
        assert slope > 0
        assert r_squared is not None
        assert r_squared > 0.99  # Nearly perfect fit
    
    def test_linear_decreasing_trend(self):
        """Test trend calculation with linear decrease."""
        series = pd.Series([5.0, 4.0, 3.0, 2.0, 1.0])
        slope, intercept, r_squared, p_value = calculate_trend(series)
        
        assert slope is not None
        assert slope < 0
        assert r_squared is not None
        assert r_squared > 0.99
    
    def test_flat_trend(self):
        """Test trend calculation with flat data."""
        series = pd.Series([5.0, 5.0, 5.0, 5.0, 5.0])
        slope, intercept, r_squared, p_value = calculate_trend(series)
        
        assert slope is not None
        assert abs(slope) < 0.001  # Nearly zero slope
    
    def test_with_missing_values(self):
        """Test trend calculation with NaN values."""
        series = pd.Series([1.0, np.nan, 3.0, np.nan, 5.0, 6.0])
        slope, intercept, r_squared, p_value = calculate_trend(series)
        
        # Should work with 4 non-NaN values
        assert slope is not None
        assert slope > 0


class TestFirstLastChange:
    """Tests for format_first_last_change function."""
    
    def test_sufficient_data(self):
        """Test with sufficient data points."""
        series = pd.Series([10.0, 15.0, 20.0])
        first, last = format_first_last_change(series)
        
        assert first == 10.0
        assert last == 20.0
    
    def test_with_scaling(self):
        """Test with scaling factor."""
        series = pd.Series([0.5, 0.6, 0.7])
        first, last = format_first_last_change(series, scale=100)
        
        assert first == 50.0
        assert last == 70.0
    
    def test_insufficient_data(self):
        """Test with insufficient data points."""
        series = pd.Series([10.0])
        first, last = format_first_last_change(series)
        
        assert first is None
        assert last is None
    
    def test_with_missing_values(self):
        """Test with NaN values."""
        series = pd.Series([10.0, np.nan, np.nan, 20.0])
        first, last = format_first_last_change(series)
        
        assert first == 10.0
        assert last == 20.0


class TestFormatAverage:
    """Tests for format_average function."""
    
    def test_with_data(self):
        """Test average calculation with data."""
        series = pd.Series([10.0, 20.0, 30.0])
        result = format_average(series)
        
        assert result == "20.0"
    
    def test_with_scaling(self):
        """Test average calculation with scaling."""
        series = pd.Series([0.5, 0.6, 0.7])
        result = format_average(series, scale=100)
        
        assert result == "60.0"
    
    def test_empty_series(self):
        """Test with empty series."""
        series = pd.Series(dtype=float)
        result = format_average(series)
        
        assert result == "N/A"
    
    def test_with_missing_values(self):
        """Test with NaN values."""
        series = pd.Series([10.0, np.nan, 30.0])
        result = format_average(series)
        
        assert result == "20.0"


class TestBodyCompositionInsights:
    """Tests for generate_body_composition_insights function."""
    
    def test_with_weight_data(self):
        """Test body composition insights with weight data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'weight_kg': np.linspace(80, 78, 30),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_body_composition_insights(daily_metrics)
        
        assert len(insights) > 1
        assert "📊  BODY COMPOSITION" in insights[0]
        assert any("Body Weight" in line for line in insights)
    
    def test_with_multiple_metrics(self):
        """Test with multiple body composition metrics."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'weight_kg': np.linspace(80, 78, 30),
            'body_fat_pct': np.linspace(0.20, 0.18, 30),
            'lean_mass_kg': np.linspace(64, 65, 30),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_body_composition_insights(daily_metrics)
        
        assert any("Body Weight" in line for line in insights)
        assert any("Body Fat" in line for line in insights)
        assert any("Lean Mass" in line for line in insights)
    
    def test_with_no_data(self):
        """Test with no body composition data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_body_composition_insights(daily_metrics)
        
        # Should only have header
        assert len(insights) == 1
        assert "📊  BODY COMPOSITION" in insights[0]


class TestSleepInsights:
    """Tests for generate_sleep_insights function."""
    
    def test_with_sleep_data(self):
        """Test sleep insights with complete sleep data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'sleep_total_min': np.random.normal(420, 30, 30),
            'sleep_rem_min': np.random.normal(90, 15, 30),
            'sleep_deep_min': np.random.normal(60, 10, 30),
            'sleep_efficiency': np.random.normal(85, 5, 30),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_sleep_insights(daily_metrics)
        
        assert len(insights) > 1
        assert "🌙  SLEEP" in insights[0]
        assert any("Total Sleep" in line for line in insights)
        assert any("REM" in line for line in insights)
    
    def test_with_insufficient_data(self):
        """Test with insufficient sleep data."""
        dates = pd.date_range('2024-01-01', periods=1, freq='D')
        data = pd.DataFrame({
            'sleep_total_min': [420],
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_sleep_insights(daily_metrics)
        
        # Should only have header
        assert len(insights) == 1
        assert "🌙  SLEEP" in insights[0]
    
    def test_with_no_data(self):
        """Test with no sleep data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_sleep_insights(daily_metrics)
        
        assert len(insights) == 1
        assert "🌙  SLEEP" in insights[0]


class TestVitalsInsights:
    """Tests for generate_vitals_insights function."""
    
    def test_with_vitals_data(self):
        """Test vitals insights with complete data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'hrv': np.linspace(50, 60, 30),  # Improving
            'rhr': np.linspace(60, 55, 30),  # Improving (lower is better)
            'vo2max': np.linspace(40, 42, 30),  # Improving
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_vitals_insights(daily_metrics)
        
        assert len(insights) > 1
        assert "💗  VITALS & RECOVERY" in insights[0]
        assert any("HRV" in line for line in insights)
        assert any("Resting HR" in line for line in insights)
        assert any("VO2 Max" in line for line in insights)
    
    def test_trend_direction_improving(self):
        """Test that improving trends are correctly identified."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'hrv': np.linspace(50, 60, 30),  # Increasing HRV is good
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_vitals_insights(daily_metrics)
        
        hrv_line = [line for line in insights if "HRV" in line][0]
        assert "▲ improving" in hrv_line
    
    def test_trend_direction_declining(self):
        """Test that declining trends are correctly identified."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'hrv': np.linspace(60, 50, 30),  # Decreasing HRV is bad
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_vitals_insights(daily_metrics)
        
        hrv_line = [line for line in insights if "HRV" in line][0]
        assert "▼ declining" in hrv_line
    
    def test_with_insufficient_data(self):
        """Test with insufficient vitals data."""
        dates = pd.date_range('2024-01-01', periods=2, freq='D')
        data = pd.DataFrame({
            'hrv': [50, 55],
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_vitals_insights(daily_metrics)
        
        # Should only have header (need at least 3 points)
        assert len(insights) == 1


class TestStrengthInsights:
    """Tests for generate_strength_insights function."""
    
    def test_with_fitbod_data(self):
        """Test strength insights with Fitbod data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        fitbod_df = pd.DataFrame({
            'exercise': ['Squat', 'Bench Press', 'Deadlift', 'Squat', 'Bench Press'],
            'volume_kg': [1000, 800, 1200, 1100, 850],
            'e1rm': [120, 100, 150, 125, 105],
            'day': ['2024-01-01', '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-03'],
        })
        
        insights = generate_strength_insights(daily_metrics, fitbod_df)
        
        assert len(insights) > 1
        assert "💪  STRENGTH" in insights[0]
        assert any("Sets logged" in line for line in insights)
        assert any("Total volume" in line for line in insights)
        assert any("PR" in line for line in insights)
    
    def test_without_fitbod_data(self):
        """Test strength insights without Fitbod data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        insights = generate_strength_insights(daily_metrics, None)
        
        assert len(insights) == 2
        assert "💪  STRENGTH" in insights[0]
        assert "No Fitbod data provided" in insights[1]
    
    def test_with_empty_fitbod_data(self):
        """Test strength insights with empty Fitbod dataframe."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        fitbod_df = pd.DataFrame()
        insights = generate_strength_insights(daily_metrics, fitbod_df)
        
        assert "No Fitbod data provided" in insights[1]


class TestTrainingLoadInsights:
    """Tests for generate_training_load_insights function."""
    
    def test_with_acwr_data(self):
        """Test training load insights with ACWR data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        acwr_values = np.random.uniform(0.7, 1.4, 30)
        data = pd.DataFrame({
            'acwr': acwr_values,
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        insights = generate_training_load_insights(daily_metrics, None, 30)
        
        assert len(insights) > 1
        assert "⚡  TRAINING LOAD" in insights[0]
        assert any("Avg ACWR" in line for line in insights)
        assert any("optimal zone" in line for line in insights)
    
    def test_with_workout_data(self):
        """Test training load insights with workout data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        workout_df = pd.DataFrame({
            'duration_min': [45, 60, 30, 50, 40],
        })
        
        insights = generate_training_load_insights(daily_metrics, workout_df, 30)
        
        assert any("Total sessions" in line for line in insights)
        assert any("Total time" in line for line in insights)
        assert any("Frequency" in line for line in insights)
    
    def test_without_data(self):
        """Test training load insights without data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        insights = generate_training_load_insights(daily_metrics, None, 30)
        
        # Should only have header
        assert len(insights) == 1
        assert "⚡  TRAINING LOAD" in insights[0]


class TestCompleteInsightsGeneration:
    """Tests for complete generate_insights function."""
    
    def test_complete_insights(self):
        """Test complete insights generation with all data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'weight_kg': np.linspace(80, 78, 30),
            'hrv': np.linspace(50, 60, 30),
            'sleep_total_min': np.random.normal(420, 30, 30),
            'acwr': np.random.uniform(0.8, 1.2, 30),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        
        fitbod_df = pd.DataFrame({
            'exercise': ['Squat', 'Bench Press'],
            'volume_kg': [1000, 800],
            'e1rm': [120, 100],
            'day': ['2024-01-01', '2024-01-01'],
        })
        
        workout_df = pd.DataFrame({
            'duration_min': [45, 60, 30],
        })
        
        start_date = pd.Timestamp('2024-01-01')
        end_date = pd.Timestamp('2024-01-30')
        
        insights = generate_insights(
            daily_metrics,
            start_date,
            end_date,
            fitbod_df,
            workout_df
        )
        
        # Check structure
        assert "═" * 68 in insights
        assert "INSIGHTS REPORT v4" in insights
        assert "Period: 2024-01-01 → 2024-01-30" in insights
        
        # Check all sections present
        assert "📊  BODY COMPOSITION" in insights
        assert "🌙  SLEEP" in insights
        assert "💗  VITALS & RECOVERY" in insights
        assert "💪  STRENGTH" in insights
        assert "⚡  TRAINING LOAD" in insights
    
    def test_minimal_insights(self):
        """Test insights generation with minimal data."""
        dates = pd.date_range('2024-01-01', periods=7, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        start_date = pd.Timestamp('2024-01-01')
        end_date = pd.Timestamp('2024-01-07')
        
        insights = generate_insights(
            daily_metrics,
            start_date,
            end_date,
            None,
            None
        )
        
        # Should still have structure
        assert "INSIGHTS REPORT v4" in insights
        assert "Period: 2024-01-01 → 2024-01-07  (7 days)" in insights
        assert "No Fitbod data provided" in insights
    
    def test_date_range_calculation(self):
        """Test that date range is correctly calculated."""
        dates = pd.date_range('2024-01-01', periods=366, freq='D')
        data = pd.DataFrame(index=dates)
        daily_metrics = DailyMetrics(data=data)
        
        start_date = pd.Timestamp('2024-01-01')
        end_date = pd.Timestamp('2024-12-31')
        
        insights = generate_insights(
            daily_metrics,
            start_date,
            end_date,
            None,
            None
        )
        
        # 2024 is a leap year
        assert "(366 days)" in insights
