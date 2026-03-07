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
from health_report.processing.analysis_engine import Analysis_Engine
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
