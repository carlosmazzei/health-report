"""Tests for correlation insight generation.

Tests the enhanced insight generation functionality for task 6.2:
- Top 3 factors correlated with fitness level (Requirement 4.4)
- Actionable insights from correlation patterns (Requirement 4.5)
- Sleep-recovery correlation detection (Requirement 4.6)
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine


class TestCorrelationInsights:
    """Test correlation insight generation (Task 6.2)."""
    
    def test_analyze_correlations_basic(self):
        """Test basic correlation analysis with sufficient data."""
        # Create 60 days of data with clear correlations
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        # Create correlated data: HRV increases with sleep duration
        sleep_hours = np.random.normal(7.5, 1.0, 60)
        hrv = 50 + sleep_hours * 5 + np.random.normal(0, 2, 60)  # Strong positive correlation
        rhr = 65 - sleep_hours * 2 + np.random.normal(0, 1, 60)  # Negative correlation
        
        data = pd.DataFrame({
            'sleep_total_min': sleep_hours * 60,
            'hrv': hrv,
            'rhr': rhr
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        assert not result.correlation_matrix.empty
        assert len(result.significant_correlations) > 0
        assert len(result.insights) > 0
    
    def test_top_fitness_factors_identification(self):
        """Test identification of top 3 factors correlated with fitness (Requirement 4.4)."""
        # Create data with multiple factors correlated with VO2 max
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        # Create factors with different correlation strengths to VO2 max
        sleep_hours = np.random.normal(7.5, 1.0, 60)
        workout_load = np.random.normal(500, 100, 60)
        steps = np.random.normal(10000, 2000, 60)
        
        # VO2 max strongly correlated with sleep and workout load
        vo2max = 40 + sleep_hours * 2 + workout_load * 0.01 + np.random.normal(0, 1, 60)
        
        data = pd.DataFrame({
            'vo2max': vo2max,
            'sleep_total_min': sleep_hours * 60,
            'workout_load': workout_load,
            'steps': steps,
            'rhr': np.random.normal(60, 5, 60)  # Uncorrelated noise
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        # Should identify top factors correlated with fitness indicators
        assert len(result.top_fitness_factors) <= 3
        
        # Top factors should be significant correlations
        for factor in result.top_fitness_factors:
            assert factor.is_significant
            assert 'vo2max' in [factor.metric1, factor.metric2]
    
    def test_sleep_recovery_insight_generation(self):
        """Test sleep-recovery correlation insight generation (Requirement 4.6)."""
        # Create data with strong sleep-HRV correlation
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        sleep_hours = np.random.normal(7.5, 1.0, 60)
        # HRV strongly correlated with sleep
        hrv = 50 + sleep_hours * 8 + np.random.normal(0, 2, 60)
        
        data = pd.DataFrame({
            'sleep_total_min': sleep_hours * 60,
            'hrv': hrv,
            'rhr': np.random.normal(60, 5, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        assert len(result.insights) > 0
        
        # Should have insight about sleep-recovery relationship
        sleep_insights = [i for i in result.insights if 'sleep' in i.lower() and 'hrv' in i.lower()]
        assert len(sleep_insights) > 0
    
    def test_sleep_efficiency_correlation_insight(self):
        """Test sleep efficiency correlation insight (Requirement 4.6)."""
        # Create data with sleep efficiency correlated with recovery
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        sleep_efficiency = np.random.normal(85, 5, 60)
        # HRV correlated with sleep efficiency
        hrv = 30 + sleep_efficiency * 0.5 + np.random.normal(0, 2, 60)
        
        data = pd.DataFrame({
            'sleep_efficiency': sleep_efficiency,
            'hrv': hrv,
            'rhr': np.random.normal(60, 5, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        
        # Should have insight about sleep efficiency and next-day performance
        efficiency_insights = [i for i in result.insights if 'sleep' in i.lower() and 'efficiency' in i.lower()]
        assert len(efficiency_insights) > 0
        # Should mention next-day performance or recovery
        assert any('next-day' in i.lower() or 'recovery' in i.lower() for i in efficiency_insights)
    
    def test_actionable_insights_with_specific_values(self):
        """Test that insights include specific values (Requirement 4.5)."""
        # Create data with low sleep duration
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        sleep_hours = np.random.normal(6.0, 0.5, 60)  # Below 7 hours
        hrv = 40 + sleep_hours * 6 + np.random.normal(0, 2, 60)
        
        data = pd.DataFrame({
            'sleep_total_min': sleep_hours * 60,
            'hrv': hrv,
            'rhr': np.random.normal(60, 5, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        assert len(result.insights) > 0
        
        # Insights should include specific recommendations (e.g., "7-9 hours")
        sleep_insights = [i for i in result.insights if 'sleep' in i.lower()]
        assert len(sleep_insights) > 0
        # Should mention specific hour recommendations
        assert any('7' in i for i in sleep_insights)
    
    def test_training_fitness_correlation_insight(self):
        """Test training volume and fitness correlation insight."""
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        workout_load = np.random.normal(500, 100, 60)
        # VO2 max correlated with training volume
        vo2max = 35 + workout_load * 0.015 + np.random.normal(0, 1, 60)
        
        data = pd.DataFrame({
            'workout_load': workout_load,
            'vo2max': vo2max,
            'rhr': np.random.normal(60, 5, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        
        # Should have insight about training and fitness
        training_insights = [i for i in result.insights if 'training' in i.lower() or 'volume' in i.lower()]
        assert len(training_insights) > 0
    
    def test_body_composition_training_insight(self):
        """Test body composition and training correlation insight."""
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        workout_load = np.random.normal(500, 100, 60)
        # Lean mass correlated with training
        lean_mass = 60 + workout_load * 0.01 + np.random.normal(0, 0.5, 60)
        
        data = pd.DataFrame({
            'workout_load': workout_load,
            'lean_mass_kg': lean_mass,
            'rhr': np.random.normal(60, 5, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is not None
        
        # Should have insight about muscle growth
        body_comp_insights = [i for i in result.insights if 'lean mass' in i.lower() or 'muscle' in i.lower()]
        assert len(body_comp_insights) > 0
    
    def test_insufficient_data_returns_none(self):
        """Test that insufficient data returns None."""
        # Create only 20 days of data (need 30 for correlation analysis)
        dates = pd.date_range('2024-01-01', periods=20, freq='D')
        
        data = pd.DataFrame({
            'hrv': np.random.normal(60, 10, 20),
            'rhr': np.random.normal(60, 5, 20)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        assert result is None
    
    def test_no_significant_correlations_fallback(self):
        """Test fallback insight when no specific patterns found."""
        # Create data with weak/no correlations
        dates = pd.date_range('2024-01-01', periods=60, freq='D')
        
        data = pd.DataFrame({
            'hrv': np.random.normal(60, 10, 60),
            'rhr': np.random.normal(60, 5, 60),
            'vo2max': np.random.normal(45, 3, 60)
        }, index=dates)
        
        daily_metrics = DailyMetrics(data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_correlations()
        
        # Should still return a result, possibly with generic insight
        assert result is not None
        assert result.correlation_matrix is not None
