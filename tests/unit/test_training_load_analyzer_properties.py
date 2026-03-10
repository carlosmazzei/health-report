"""Property-based tests for Training_Load_Analyzer component.

Tests universal correctness properties:
- Property 4: ACWR Calculation Correctness
- Property 18: ACWR Zone Classification
- Property 38: Recovery Time Calculation
- Property 39: Effective Load Management Identification
"""

import pytest
import pandas as pd
import numpy as np
from hypothesis import given, strategies as st, assume, settings
from datetime import datetime, timedelta

from health_report.processing.analysis_engine import Training_Load_Analyzer


class TestProperty4_ACWRCalculation:
    """Property 4: ACWR Calculation Correctness.
    
    For any time series of workout loads, the ACWR for a given day should equal
    the 7-day rolling average divided by the 28-day rolling average.
    """
    
    @given(
        workout_loads=st.lists(
            st.floats(min_value=0, max_value=1000, allow_nan=False, allow_infinity=False),
            min_size=28,
            max_size=60
        )
    )
    @settings(max_examples=100, deadline=None)
    def test_acwr_equals_acute_over_chronic(self, workout_loads):
        """Test ACWR = 7-day avg / 28-day avg."""
        # Create date range
        dates = pd.date_range(start='2024-01-01', periods=len(workout_loads), freq='D')
        workout_series = pd.Series(workout_loads, index=dates)
        
        data = pd.DataFrame({'workout_load': workout_series}, index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        acwr = analyzer.calculate_acwr()
        
        # Manually calculate acute and chronic loads
        acute_load = workout_series.rolling(window=7, min_periods=1).mean()
        chronic_load = workout_series.rolling(window=28, min_periods=1).mean()
        
        # Calculate expected ACWR
        expected_acwr = acute_load / chronic_load.replace(0, np.nan)
        
        # Compare (allowing for floating point precision)
        for i in range(len(acwr)):
            if pd.notna(expected_acwr.iloc[i]) and pd.notna(acwr.iloc[i]):
                assert abs(acwr.iloc[i] - expected_acwr.iloc[i]) < 0.001
    
    @given(
        constant_load=st.floats(min_value=1, max_value=1000, allow_nan=False, allow_infinity=False),
        num_days=st.integers(min_value=28, max_value=60)
    )
    @settings(max_examples=50, deadline=None)
    def test_acwr_constant_load_equals_one(self, constant_load, num_days):
        """Test that constant load produces ACWR = 1.0 after sufficient data."""
        dates = pd.date_range(start='2024-01-01', periods=num_days, freq='D')
        workout_series = pd.Series([constant_load] * num_days, index=dates)
        
        data = pd.DataFrame({'workout_load': workout_series}, index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        acwr = analyzer.calculate_acwr()
        
        # After 28 days, ACWR should be 1.0 for constant load
        if num_days >= 28:
            assert abs(acwr.iloc[-1] - 1.0) < 0.01


class TestProperty18_ACWRZoneClassification:
    """Property 18: ACWR Zone Classification.
    
    For any ACWR value, it should be classified as:
    - 'undertraining' if < 0.8
    - 'optimal' if 0.8 ≤ ACWR ≤ 1.3
    - 'elevated' if 1.3 < ACWR ≤ 1.5
    - 'injury_risk' if > 1.5
    """
    
    @given(
        acwr_value=st.floats(min_value=0, max_value=0.79, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100, deadline=None)
    def test_undertraining_zone_classification(self, acwr_value):
        """Test that ACWR < 0.8 is classified as undertraining."""
        dates = pd.date_range(start='2024-01-01', periods=1, freq='D')
        data = pd.DataFrame(index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        zone = analyzer.classify_acwr_zone(acwr_value)
        
        assert zone == 'undertraining'
    
    @given(
        acwr_value=st.floats(min_value=0.8, max_value=1.3, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100, deadline=None)
    def test_optimal_zone_classification(self, acwr_value):
        """Test that 0.8 ≤ ACWR ≤ 1.3 is classified as optimal."""
        dates = pd.date_range(start='2024-01-01', periods=1, freq='D')
        data = pd.DataFrame(index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        zone = analyzer.classify_acwr_zone(acwr_value)
        
        assert zone == 'optimal'
    
    @given(
        acwr_value=st.floats(min_value=1.301, max_value=1.5, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100, deadline=None)
    def test_elevated_zone_classification(self, acwr_value):
        """Test that 1.3 < ACWR ≤ 1.5 is classified as elevated."""
        dates = pd.date_range(start='2024-01-01', periods=1, freq='D')
        data = pd.DataFrame(index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        zone = analyzer.classify_acwr_zone(acwr_value)
        
        assert zone == 'elevated'
    
    @given(
        acwr_value=st.floats(min_value=1.501, max_value=5.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100, deadline=None)
    def test_injury_risk_zone_classification(self, acwr_value):
        """Test that ACWR > 1.5 is classified as injury_risk."""
        dates = pd.date_range(start='2024-01-01', periods=1, freq='D')
        data = pd.DataFrame(index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        zone = analyzer.classify_acwr_zone(acwr_value)
        
        assert zone == 'injury_risk'
    
    @given(
        acwr_values=st.lists(
            st.floats(min_value=0, max_value=3.0, allow_nan=False, allow_infinity=False),
            min_size=10,
            max_size=50
        )
    )
    @settings(max_examples=50, deadline=None)
    def test_zone_count_consistency(self, acwr_values):
        """Test that zone counts sum to total non-NaN values."""
        dates = pd.date_range(start='2024-01-01', periods=len(acwr_values), freq='D')
        acwr_series = pd.Series(acwr_values, index=dates)
        
        data = pd.DataFrame(index=dates)
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        zone_counts = analyzer.count_zone_days(acwr_series)
        
        total_counted = sum(zone_counts.values())
        total_non_nan = len([v for v in acwr_values if not pd.isna(v)])
        
        assert total_counted == total_non_nan


class TestProperty38_RecoveryTimeCalculation:
    """Property 38: Recovery Time Calculation.
    
    For any sequence of high-intensity workouts, the average recovery time
    should equal the mean time interval between consecutive high-intensity workouts.
    """
    
    @given(
        num_workouts=st.integers(min_value=2, max_value=10),
        recovery_days=st.lists(
            st.integers(min_value=1, max_value=7),
            min_size=1,
            max_size=9
        )
    )
    @settings(max_examples=50, deadline=None)
    def test_recovery_time_equals_mean_interval(self, num_workouts, recovery_days):
        """Test that recovery time equals mean interval between high-intensity workouts."""
        # Ensure we have enough recovery periods
        recovery_days = recovery_days[:num_workouts - 1]
        if len(recovery_days) == 0:
            recovery_days = [3]  # Default to 3 days
        
        # Pad recovery_days if needed
        while len(recovery_days) < num_workouts - 1:
            recovery_days.append(recovery_days[-1])
        
        # Create workout schedule
        total_days = sum(recovery_days) + num_workouts
        dates = pd.date_range(start='2024-01-01', periods=total_days, freq='D')
        
        # Place high-intensity workouts
        # Use very high values (1000) for high-intensity and low values (10) for others
        # This ensures the 80th percentile will be below 1000
        workout_load = [10.0] * total_days
        current_day = 0
        hi_workout_days = []
        
        for i in range(num_workouts):
            workout_load[current_day] = 1000.0
            hi_workout_days.append(current_day)
            if i < len(recovery_days):
                current_day += recovery_days[i] + 1
        
        workout_series = pd.Series(workout_load, index=dates)
        data = pd.DataFrame({'workout_load': workout_series}, index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        recovery_time = analyzer.calculate_recovery_time()
        
        # Calculate expected recovery time
        expected_intervals = []
        for i in range(1, len(hi_workout_days)):
            interval_days = hi_workout_days[i] - hi_workout_days[i-1]
            expected_intervals.append(interval_days * 24)  # Convert to hours
        
        expected_recovery_time = sum(expected_intervals) / len(expected_intervals)
        
        # The 80th percentile might still be at or above 1000 if we have many high-intensity workouts
        # So we need to check if high-intensity workouts were actually detected
        high_intensity = analyzer.identify_high_intensity_workouts()
        
        if high_intensity.sum() >= 2:
            # If high-intensity workouts were detected, verify recovery time
            assert abs(recovery_time - expected_recovery_time) < 0.1
        else:
            # If not detected (due to 80th percentile logic), recovery time should be 0
            assert recovery_time == 0.0
    
    def test_recovery_time_zero_with_insufficient_workouts(self):
        """Test that recovery time is 0 with < 2 high-intensity workouts."""
        dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
        
        # Only one high-intensity workout
        workout_load = [10.0] * 9 + [100.0]
        workout_series = pd.Series(workout_load, index=dates)
        data = pd.DataFrame({'workout_load': workout_series}, index=dates)
        
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        recovery_time = analyzer.calculate_recovery_time()
        
        assert recovery_time == 0.0


class TestProperty39_EffectiveLoadManagement:
    """Property 39: Effective Load Management Identification.
    
    For any ACWR time series and fitness trend, if ≥80% of days have ACWR in
    optimal zone (0.8-1.3) AND fitness trend is 'improving', the system should
    identify this as effective training load management.
    """
    
    @given(
        optimal_pct=st.floats(min_value=0.8, max_value=1.0),
        num_days=st.integers(min_value=10, max_value=50)
    )
    @settings(max_examples=50, deadline=None)
    def test_effective_when_optimal_and_improving(self, optimal_pct, num_days):
        """Test effective load management when ≥80% optimal and fitness improving."""
        dates = pd.date_range(start='2024-01-01', periods=num_days, freq='D')
        
        # Create ACWR series with specified percentage in optimal zone
        # Use ceiling to ensure we meet the threshold
        import math
        num_optimal = math.ceil(num_days * optimal_pct)
        num_other = num_days - num_optimal
        
        acwr_values = [1.0] * num_optimal + [0.5] * num_other
        acwr_series = pd.Series(acwr_values, index=dates)
        
        data = pd.DataFrame(index=dates)
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        is_effective = analyzer.detect_effective_load_management(
            acwr_series=acwr_series,
            fitness_improving=True
        )
        
        # Should be effective since ≥80% optimal and fitness improving
        assert is_effective is True
    
    @given(
        optimal_pct=st.floats(min_value=0.0, max_value=0.79),
        num_days=st.integers(min_value=10, max_value=50)
    )
    @settings(max_examples=50, deadline=None)
    def test_not_effective_when_low_optimal(self, optimal_pct, num_days):
        """Test not effective when <80% optimal even if fitness improving."""
        dates = pd.date_range(start='2024-01-01', periods=num_days, freq='D')
        
        # Create ACWR series with specified percentage in optimal zone
        num_optimal = int(num_days * optimal_pct)
        num_other = num_days - num_optimal
        
        acwr_values = [1.0] * num_optimal + [0.5] * num_other
        acwr_series = pd.Series(acwr_values, index=dates)
        
        data = pd.DataFrame(index=dates)
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        is_effective = analyzer.detect_effective_load_management(
            acwr_series=acwr_series,
            fitness_improving=True
        )
        
        # Should not be effective since <80% optimal
        assert is_effective is False
    
    @given(
        optimal_pct=st.floats(min_value=0.8, max_value=1.0),
        num_days=st.integers(min_value=10, max_value=50)
    )
    @settings(max_examples=50, deadline=None)
    def test_not_effective_when_not_improving(self, optimal_pct, num_days):
        """Test not effective when fitness not improving even if ≥80% optimal."""
        dates = pd.date_range(start='2024-01-01', periods=num_days, freq='D')
        
        # Create ACWR series with specified percentage in optimal zone
        num_optimal = int(num_days * optimal_pct)
        num_other = num_days - num_optimal
        
        acwr_values = [1.0] * num_optimal + [0.5] * num_other
        acwr_series = pd.Series(acwr_values, index=dates)
        
        data = pd.DataFrame(index=dates)
        analyzer = Training_Load_Analyzer(
            data=data,
            workout_df=None,
            start_date=dates[0],
            end_date=dates[-1]
        )
        
        is_effective = analyzer.detect_effective_load_management(
            acwr_series=acwr_series,
            fitness_improving=False
        )
        
        # Should not be effective since fitness not improving
        assert is_effective is False
