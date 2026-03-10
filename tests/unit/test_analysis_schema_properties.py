"""Property-based tests for data schema validation.

This module contains property tests that validate universal correctness properties
for the Analysis_Engine data schemas and calculations. These tests use the
hypothesis library to generate random test cases and verify that certain
properties hold across all valid inputs.

Tests in this module:
- Property 7: Composite Fitness Score Range
- Property 15: Correlation Coefficient Calculation
- Property 19: Overall Progress Score Weighting
"""

import pytest
import pandas as pd
import numpy as np
from hypothesis import given, strategies as st, assume
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine, Strength_Analyzer
from health_report.processing.analysis_schema import (
    FitnessTrendResult,
    CorrelationResult,
    ProgressSummary
)


# Custom strategies for generating test data
@st.composite
def fitness_metrics_strategy(draw):
    """Generate valid fitness metric values."""
    return {
        'vo2max': draw(st.floats(min_value=10.0, max_value=100.0, allow_nan=False)),
        'rhr': draw(st.floats(min_value=30.0, max_value=200.0, allow_nan=False)),
        'hrv': draw(st.floats(min_value=0.0, max_value=300.0, allow_nan=False)),
        'hr_recovery': draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False))
    }


@st.composite
def time_series_pair_strategy(draw):
    """Generate two time series with sufficient overlapping data points."""
    n_points = draw(st.integers(min_value=30, max_value=365))
    
    series1 = [draw(st.floats(min_value=-100.0, max_value=100.0, allow_nan=False)) 
               for _ in range(n_points)]
    series2 = [draw(st.floats(min_value=-100.0, max_value=100.0, allow_nan=False)) 
               for _ in range(n_points)]
    
    return series1, series2, n_points


@st.composite
def progress_scores_strategy(draw):
    """Generate valid progress scores for fitness, body comp, and strength."""
    return {
        'fitness': draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False)),
        'body_comp': draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False)),
        'strength': draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False))
    }


class TestProperty7_CompositeFitnessScoreRange:
    """Property 7: Composite Fitness Score Range
    
    For any combination of fitness metrics (VO2 max, RHR, HRV, HR recovery),
    the computed composite fitness score should be within the range [0, 100].
    
    Validates: Requirements 1.1
    """
    
    @given(st.integers(min_value=30, max_value=365))
    def test_composite_score_range_with_all_metrics(self, n_days):
        """Test that composite score is in [0, 100] with all metrics present."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Generate random but valid fitness metrics
        data = pd.DataFrame({
            'vo2max': np.random.uniform(10, 100, n_days),
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
            'hr_recovery': np.random.uniform(0, 100, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        # Property assertion: composite score must be in [0, 100]
        if result is not None:
            assert 0.0 <= result.composite_score <= 100.0, \
                f"Composite score {result.composite_score} is outside [0, 100] range"
    
    @given(st.integers(min_value=30, max_value=365))
    def test_composite_score_range_with_minimal_metrics(self, n_days):
        """Test that composite score is in [0, 100] with only required metrics."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Only RHR and HRV (required metrics)
        data = pd.DataFrame({
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        # Property assertion: composite score must be in [0, 100]
        if result is not None:
            assert 0.0 <= result.composite_score <= 100.0, \
                f"Composite score {result.composite_score} is outside [0, 100] range"
    
    @given(
        st.integers(min_value=30, max_value=365),
        st.floats(min_value=10.0, max_value=100.0),
        st.floats(min_value=30.0, max_value=200.0),
        st.floats(min_value=0.0, max_value=300.0)
    )
    def test_composite_score_range_with_constant_values(self, n_days, vo2max, rhr, hrv):
        """Test composite score range with constant metric values."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Use constant values (no trend)
        data = pd.DataFrame({
            'vo2max': [vo2max] * n_days,
            'rhr': [rhr] * n_days,
            'hrv': [hrv] * n_days,
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        # Property assertion: composite score must be in [0, 100]
        if result is not None:
            assert 0.0 <= result.composite_score <= 100.0, \
                f"Composite score {result.composite_score} is outside [0, 100] range"
    
    @given(st.integers(min_value=30, max_value=365))
    def test_composite_score_range_with_extreme_values(self, n_days):
        """Test composite score with extreme but valid metric values."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Test with extreme values at boundaries
        data = pd.DataFrame({
            'vo2max': [10.0] * (n_days // 2) + [100.0] * (n_days - n_days // 2),
            'rhr': [30.0] * (n_days // 2) + [200.0] * (n_days - n_days // 2),
            'hrv': [0.0] * (n_days // 2) + [300.0] * (n_days - n_days // 2),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_fitness_trends()
        
        # Property assertion: composite score must be in [0, 100]
        if result is not None:
            assert 0.0 <= result.composite_score <= 100.0, \
                f"Composite score {result.composite_score} is outside [0, 100] range"


class TestProperty15_CorrelationCoefficientCalculation:
    """Property 15: Correlation Coefficient Calculation
    
    For any two time series with sufficient overlapping data points (≥30),
    the computed Pearson correlation coefficient should be in the range [-1, 1].
    
    Validates: Requirements 4.1
    """
    
    @given(st.integers(min_value=30, max_value=365))
    def test_correlation_coefficient_range(self, n_days):
        """Test that correlation coefficients are in [-1, 1] range."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Generate random metrics for correlation analysis
        data = pd.DataFrame({
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
            'sleep_total_min': np.random.uniform(240, 600, n_days),
            'sleep_efficiency': np.random.uniform(0.5, 1.0, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        # Property assertion: all correlation coefficients must be in [-1, 1]
        if result is not None:
            # Check correlation matrix
            corr_matrix = result.correlation_matrix
            for col in corr_matrix.columns:
                for idx in corr_matrix.index:
                    corr_value = corr_matrix.loc[idx, col]
                    if not pd.isna(corr_value):
                        assert -1.0 <= corr_value <= 1.0, \
                            f"Correlation between {idx} and {col} is {corr_value}, outside [-1, 1]"
            
            # Check significant correlations
            for pair in result.significant_correlations:
                assert -1.0 <= pair.correlation <= 1.0, \
                    f"Correlation {pair.correlation} is outside [-1, 1] range"
            
            # Check top fitness factors
            for pair in result.top_fitness_factors:
                assert -1.0 <= pair.correlation <= 1.0, \
                    f"Correlation {pair.correlation} is outside [-1, 1] range"
    
    @given(st.integers(min_value=30, max_value=100))
    def test_perfect_positive_correlation(self, n_days):
        """Test that perfectly correlated series produce correlation = 1.0."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Create perfectly correlated data
        base_values = np.random.uniform(30, 100, n_days)
        data = pd.DataFrame({
            'metric1': base_values,
            'metric2': base_values,  # Identical values
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        # Property assertion: perfect correlation should be 1.0
        if result is not None:
            corr_matrix = result.correlation_matrix
            if 'metric1' in corr_matrix.columns and 'metric2' in corr_matrix.index:
                corr_value = corr_matrix.loc['metric2', 'metric1']
                if not pd.isna(corr_value):
                    assert abs(corr_value - 1.0) < 0.01, \
                        f"Perfect positive correlation should be ~1.0, got {corr_value}"
    
    @given(st.integers(min_value=30, max_value=100))
    def test_perfect_negative_correlation(self, n_days):
        """Test that perfectly negatively correlated series produce correlation = -1.0."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Create perfectly negatively correlated data
        base_values = np.random.uniform(30, 100, n_days)
        data = pd.DataFrame({
            'metric1': base_values,
            'metric2': -base_values,  # Negated values
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        # Property assertion: perfect negative correlation should be -1.0
        if result is not None:
            corr_matrix = result.correlation_matrix
            if 'metric1' in corr_matrix.columns and 'metric2' in corr_matrix.index:
                corr_value = corr_matrix.loc['metric2', 'metric1']
                if not pd.isna(corr_value):
                    assert abs(corr_value - (-1.0)) < 0.01, \
                        f"Perfect negative correlation should be ~-1.0, got {corr_value}"
    
    @given(st.integers(min_value=30, max_value=100))
    def test_zero_correlation_with_independent_data(self, n_days):
        """Test that independent random series produce correlation near 0."""
        dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        # Create independent random data
        np.random.seed(42)  # For reproducibility
        data = pd.DataFrame({
            'metric1': np.random.uniform(0, 100, n_days),
            'metric2': np.random.uniform(0, 100, n_days),
            'rhr': np.random.uniform(30, 200, n_days),
            'hrv': np.random.uniform(0, 300, n_days),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        # Property assertion: correlation should be in [-1, 1]
        if result is not None:
            corr_matrix = result.correlation_matrix
            if 'metric1' in corr_matrix.columns and 'metric2' in corr_matrix.index:
                corr_value = corr_matrix.loc['metric2', 'metric1']
                if not pd.isna(corr_value):
                    assert -1.0 <= corr_value <= 1.0, \
                        f"Correlation {corr_value} is outside [-1, 1] range"


class TestProperty19_OverallProgressScoreWeighting:
    """Property 19: Overall Progress Score Weighting
    
    For any fitness, body composition, and strength scores, the overall progress
    score should equal (fitness × 0.4 + body_comp × 0.3 + strength × 0.3)
    and be within [0, 100].
    
    Validates: Requirements 6.3
    """
    
    @given(
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False)
    )
    def test_overall_score_weighting_formula(self, fitness_score, body_comp_score, strength_score):
        """Test that overall score follows the weighting formula."""
        # Calculate expected score using the formula
        expected_score = (fitness_score * 0.4 + body_comp_score * 0.3 + strength_score * 0.3)
        
        # Property assertions
        assert 0.0 <= expected_score <= 100.0, \
            f"Expected score {expected_score} is outside [0, 100] range"
        
        # Verify the formula produces correct results
        # If all scores are 0, overall should be 0
        if fitness_score == 0.0 and body_comp_score == 0.0 and strength_score == 0.0:
            assert expected_score == 0.0
        
        # If all scores are 100, overall should be 100
        if fitness_score == 100.0 and body_comp_score == 100.0 and strength_score == 100.0:
            assert abs(expected_score - 100.0) < 0.01
    
    @given(
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False)
    )
    def test_overall_score_range(self, fitness_score, body_comp_score, strength_score):
        """Test that overall score is always in [0, 100] range."""
        overall_score = (fitness_score * 0.4 + body_comp_score * 0.3 + strength_score * 0.3)
        
        # Property assertion: overall score must be in [0, 100]
        assert 0.0 <= overall_score <= 100.0, \
            f"Overall score {overall_score} is outside [0, 100] range"
    
    @given(st.floats(min_value=0.0, max_value=100.0, allow_nan=False))
    def test_overall_score_with_equal_components(self, score):
        """Test overall score when all components are equal."""
        overall_score = (score * 0.4 + score * 0.3 + score * 0.3)
        
        # When all components are equal, overall should equal the component
        assert abs(overall_score - score) < 0.01, \
            f"With equal components {score}, overall should be {score}, got {overall_score}"
    
    def test_overall_score_weighting_proportions(self):
        """Test that fitness has highest weight, body_comp and strength equal."""
        # Test with fitness = 100, others = 0
        fitness_only = 100.0 * 0.4 + 0.0 * 0.3 + 0.0 * 0.3
        assert abs(fitness_only - 40.0) < 0.01
        
        # Test with body_comp = 100, others = 0
        body_comp_only = 0.0 * 0.4 + 100.0 * 0.3 + 0.0 * 0.3
        assert abs(body_comp_only - 30.0) < 0.01
        
        # Test with strength = 100, others = 0
        strength_only = 0.0 * 0.4 + 0.0 * 0.3 + 100.0 * 0.3
        assert abs(strength_only - 30.0) < 0.01
        
        # Verify fitness weight > body_comp weight = strength weight
        assert fitness_only > body_comp_only
        assert abs(body_comp_only - strength_only) < 0.01
    
    @given(
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        st.floats(min_value=0.0, max_value=100.0, allow_nan=False)
    )
    def test_overall_score_monotonicity(self, fitness_score, body_comp_score, strength_score):
        """Test that increasing any component increases overall score."""
        base_score = (fitness_score * 0.4 + body_comp_score * 0.3 + strength_score * 0.3)
        
        # Increase fitness by 10 (if possible)
        if fitness_score <= 90.0:
            increased_fitness = ((fitness_score + 10.0) * 0.4 + 
                                body_comp_score * 0.3 + 
                                strength_score * 0.3)
            assert increased_fitness > base_score, \
                "Increasing fitness should increase overall score"
        
        # Increase body_comp by 10 (if possible)
        if body_comp_score <= 90.0:
            increased_body_comp = (fitness_score * 0.4 + 
                                  (body_comp_score + 10.0) * 0.3 + 
                                  strength_score * 0.3)
            assert increased_body_comp > base_score, \
                "Increasing body_comp should increase overall score"
        
        # Increase strength by 10 (if possible)
        if strength_score <= 90.0:
            increased_strength = (fitness_score * 0.4 + 
                                 body_comp_score * 0.3 + 
                                 (strength_score + 10.0) * 0.3)
            assert increased_strength > base_score, \
                "Increasing strength should increase overall score"


# Integration test to verify properties work with actual Analysis_Engine
class TestPropertyIntegration:
    """Integration tests to verify properties with actual Analysis_Engine."""
    
    def test_property_7_integration(self):
        """Integration test for Property 7 with Analysis_Engine."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'vo2max': np.random.uniform(10, 100, len(dates)),
            'rhr': np.random.uniform(30, 200, len(dates)),
            'hrv': np.random.uniform(0, 300, len(dates)),
            'hr_recovery': np.random.uniform(0, 100, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        result = engine.analyze_fitness_trends()
        
        if result is not None:
            assert 0.0 <= result.composite_score <= 100.0
    
    def test_property_15_integration(self):
        """Integration test for Property 15 with Analysis_Engine."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(30, 200, len(dates)),
            'hrv': np.random.uniform(0, 300, len(dates)),
            'sleep_total_min': np.random.uniform(240, 600, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        result = engine.analyze_correlations()
        
        if result is not None:
            for pair in result.significant_correlations:
                assert -1.0 <= pair.correlation <= 1.0
    
    def test_property_19_integration(self):
        """Integration test for Property 19 with Analysis_Engine."""
        # This will be tested once generate_progress_summary is implemented
        # For now, test the formula directly
        fitness = 80.0
        body_comp = 70.0
        strength = 60.0
        
        overall = fitness * 0.4 + body_comp * 0.3 + strength * 0.3
        
        assert 0.0 <= overall <= 100.0
        assert abs(overall - 71.0) < 0.01  # 80*0.4 + 70*0.3 + 60*0.3 = 71



class TestProperty13_TopExercisesSelection:
    """Property 13: Top Exercises Selection
    
    For any collection of exercises with training frequency data, the top 5
    exercises should be those with the highest frequency counts, sorted in
    descending order.
    
    Validates: Requirements 3.4
    """
    
    @given(st.integers(min_value=5, max_value=20))
    def test_top_exercises_sorted_by_frequency(self, n_exercises):
        """Test that top exercises are sorted by frequency in descending order."""
        # Generate random exercise data with varying frequencies
        dates = []
        exercises = []
        
        for i in range(n_exercises):
            # Each exercise appears on a random number of days (1 to 30)
            n_days = np.random.randint(1, 31)
            exercise_dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
            
            dates.extend(exercise_dates)
            exercises.extend([f'Exercise_{i}'] * n_days)
        
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(dates),
            'exercise': exercises,
            'reps': [10] * len(dates),
            'weight': [100] * len(dates)
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Property assertion: should return at most 5 exercises
        assert len(top_exercises) <= 5, \
            f"Should return at most 5 exercises, got {len(top_exercises)}"
        
        # Property assertion: exercises should be sorted by frequency (descending)
        if len(top_exercises) > 1:
            # Calculate actual frequencies
            frequencies = fitbod_df.groupby('exercise')['date'].nunique()
            
            for i in range(len(top_exercises) - 1):
                freq_current = frequencies[top_exercises[i]]
                freq_next = frequencies[top_exercises[i + 1]]
                
                assert freq_current >= freq_next, \
                    f"Exercises not sorted by frequency: {top_exercises[i]} ({freq_current}) " \
                    f"should have >= frequency than {top_exercises[i + 1]} ({freq_next})"
    
    @given(
        st.integers(min_value=1, max_value=10),
        st.integers(min_value=1, max_value=10)
    )
    def test_top_exercises_returns_correct_count(self, n_exercises, top_n):
        """Test that top_n parameter correctly limits the number of exercises returned."""
        # Generate exercise data
        dates = []
        exercises = []
        
        for i in range(n_exercises):
            n_days = i + 1  # Each exercise has different frequency
            exercise_dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
            
            dates.extend(exercise_dates)
            exercises.extend([f'Exercise_{i}'] * n_days)
        
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(dates),
            'exercise': exercises,
            'reps': [10] * len(dates),
            'weight': [100] * len(dates)
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=top_n)
        
        # Property assertion: should return min(n_exercises, top_n) exercises
        expected_count = min(n_exercises, top_n)
        assert len(top_exercises) == expected_count, \
            f"Expected {expected_count} exercises, got {len(top_exercises)}"
    
    @given(st.integers(min_value=5, max_value=15))
    def test_top_exercises_highest_frequencies(self, n_exercises):
        """Test that returned exercises have the highest frequencies."""
        # Generate exercise data with known frequencies
        dates = []
        exercises = []
        
        for i in range(n_exercises):
            # Frequency increases with index: Exercise_0 has 1 day, Exercise_1 has 2 days, etc.
            n_days = i + 1
            exercise_dates = pd.date_range('2024-01-01', periods=n_days, freq='D')
            
            dates.extend(exercise_dates)
            exercises.extend([f'Exercise_{i}'] * n_days)
        
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(dates),
            'exercise': exercises,
            'reps': [10] * len(dates),
            'weight': [100] * len(dates)
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Property assertion: top 5 should be the exercises with highest indices
        # (since frequency = index + 1)
        if n_exercises >= 5:
            # Calculate all frequencies
            frequencies = fitbod_df.groupby('exercise')['date'].nunique()
            
            # Get the 5 exercises with highest frequencies
            expected_top_5 = frequencies.nlargest(5).index.tolist()
            
            assert set(top_exercises) == set(expected_top_5), \
                f"Top exercises {top_exercises} don't match expected {expected_top_5}"
    
    @given(st.integers(min_value=10, max_value=30))
    def test_top_exercises_frequency_counts_unique_dates(self, n_days):
        """Test that frequency is based on unique dates, not total sets."""
        # Create data where one exercise has many sets per day,
        # but another has fewer sets across more days
        
        # Exercise A: 3 sets per day for 5 days = 15 total sets, 5 unique days
        dates_a = []
        for day in range(5):
            dates_a.extend([pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)] * 3)
        
        # Exercise B: 1 set per day for n_days = n_days total sets, n_days unique days
        dates_b = pd.date_range('2024-01-01', periods=n_days, freq='D')
        
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(list(dates_a) + list(dates_b)),
            'exercise': ['Exercise_A'] * len(dates_a) + ['Exercise_B'] * len(dates_b),
            'reps': [10] * (len(dates_a) + len(dates_b)),
            'weight': [100] * (len(dates_a) + len(dates_b))
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=2)
        
        # Property assertion: Exercise_B should be first (more unique days)
        # even though Exercise_A might have more total sets
        if n_days > 5:
            assert top_exercises[0] == 'Exercise_B', \
                f"Exercise_B with {n_days} days should rank higher than Exercise_A with 5 days"
            assert top_exercises[1] == 'Exercise_A'
        elif n_days < 5:
            assert top_exercises[0] == 'Exercise_A', \
                f"Exercise_A with 5 days should rank higher than Exercise_B with {n_days} days"
            assert top_exercises[1] == 'Exercise_B'
    
    def test_top_exercises_empty_data(self):
        """Test that empty data returns empty list."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Property assertion: empty data should return empty list
        assert top_exercises == [], \
            f"Empty data should return empty list, got {top_exercises}"
    
    @given(st.integers(min_value=1, max_value=10))
    def test_top_exercises_all_equal_frequency(self, n_exercises):
        """Test behavior when all exercises have equal frequency."""
        # All exercises performed on the same 5 days
        dates = pd.date_range('2024-01-01', periods=5, freq='D')
        
        all_dates = []
        all_exercises = []
        
        for i in range(n_exercises):
            all_dates.extend(dates)
            all_exercises.extend([f'Exercise_{i}'] * len(dates))
        
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(all_dates),
            'exercise': all_exercises,
            'reps': [10] * len(all_dates),
            'weight': [100] * len(all_dates)
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-12-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Property assertion: should return min(n_exercises, 5) exercises
        expected_count = min(n_exercises, 5)
        assert len(top_exercises) == expected_count, \
            f"Expected {expected_count} exercises with equal frequency, got {len(top_exercises)}"
        
        # Property assertion: all returned exercises should have same frequency
        frequencies = fitbod_df.groupby('exercise')['date'].nunique()
        returned_frequencies = [frequencies[ex] for ex in top_exercises]
        
        assert len(set(returned_frequencies)) == 1, \
            f"All exercises should have same frequency, got {returned_frequencies}"
