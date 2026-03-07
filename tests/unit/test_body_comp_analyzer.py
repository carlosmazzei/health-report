"""Unit tests for Body_Comp_Analyzer component.

Tests body composition analysis including lean mass calculation,
body recomposition detection, and segmental muscle analysis.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine, Body_Comp_Analyzer
from health_report.processing.analysis_schema import BodyCompResult, TrendInfo


class TestBodyCompAnalyzerLeanMass:
    """Test lean mass calculation."""
    
    def test_calculate_lean_mass_basic(self):
        """Test basic lean mass calculation."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame({
            'weight_kg': [80.0] * len(dates),
            'body_fat_pct': [0.20] * len(dates),  # 20% body fat
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        lean_mass = analyzer.calculate_lean_mass()
        
        assert not lean_mass.empty
        # Expected: 80 * (1 - 0.20) = 64 kg
        assert abs(lean_mass.mean() - 64.0) < 0.1
    
    def test_calculate_lean_mass_with_variation(self):
        """Test lean mass calculation with varying weight and body fat."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        # Simulate weight gain with decreasing body fat (recomposition)
        weights = np.linspace(80, 85, len(dates))
        body_fats = np.linspace(0.20, 0.18, len(dates))
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        lean_mass = analyzer.calculate_lean_mass()
        
        assert not lean_mass.empty
        # Lean mass should increase (weight up, body fat down)
        assert lean_mass.iloc[-1] > lean_mass.iloc[0]
    
    def test_calculate_lean_mass_missing_weight(self):
        """Test lean mass calculation with missing weight data."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame({
            'body_fat_pct': [0.20] * len(dates),
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        lean_mass = analyzer.calculate_lean_mass()
        
        assert lean_mass.empty
    
    def test_calculate_lean_mass_missing_body_fat(self):
        """Test lean mass calculation with missing body fat data."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame({
            'weight_kg': [80.0] * len(dates),
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        lean_mass = analyzer.calculate_lean_mass()
        
        assert lean_mass.empty
    
    def test_calculate_lean_mass_applies_smoothing(self):
        """Test that 7-day rolling average is applied."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        # Create noisy data
        np.random.seed(42)
        weights = 80 + np.random.normal(0, 2, len(dates))
        body_fats = 0.20 + np.random.normal(0, 0.02, len(dates))
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        lean_mass = analyzer.calculate_lean_mass()
        
        # Calculate raw lean mass without smoothing
        raw_lean = weights * (1 - body_fats)
        
        # Smoothed should have lower variance
        assert lean_mass.std() < pd.Series(raw_lean).std()


class TestBodyCompAnalyzerRecomposition:
    """Test body recomposition detection."""
    
    def test_detect_recomposition_positive(self):
        """Test detection of optimal recomposition pattern."""
        # Create mock trends
        # Note: For body_fat_pct with lower_is_better=True, 'improving' means decreasing
        lean_trend = TrendInfo(
            metric_name='lean_mass_kg',
            direction='improving',
            rate_of_change=0.5,
            rate_of_change_unit='kg per month',
            percent_change=5.0,
            r_squared=0.8,
            p_value=0.01,
            is_significant=True,
            baseline_value=64.0,
            current_value=67.2
        )
        
        body_fat_trend = TrendInfo(
            metric_name='body_fat_pct',
            direction='improving',  # 'improving' for body fat means decreasing
            rate_of_change=-0.005,
            rate_of_change_unit='% per month',
            percent_change=-2.5,
            r_squared=0.7,
            p_value=0.02,
            is_significant=True,
            baseline_value=0.20,
            current_value=0.195
        )
        
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame(index=dates)
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        
        is_recomp = analyzer.detect_recomposition(lean_trend, body_fat_trend)
        assert is_recomp is True
    
    def test_detect_recomposition_with_stable_body_fat(self):
        """Test recomposition detection with stable body fat."""
        lean_trend = TrendInfo(
            metric_name='lean_mass_kg',
            direction='improving',
            rate_of_change=0.5,
            rate_of_change_unit='kg per month',
            percent_change=5.0,
            r_squared=0.8,
            p_value=0.01,
            is_significant=True,
            baseline_value=64.0,
            current_value=67.2
        )
        
        body_fat_trend = TrendInfo(
            metric_name='body_fat_pct',
            direction='stable',
            rate_of_change=0.0,
            rate_of_change_unit='% per month',
            percent_change=0.0,
            r_squared=0.1,
            p_value=0.5,
            is_significant=False,
            baseline_value=0.20,
            current_value=0.20
        )
        
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame(index=dates)
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        
        is_recomp = analyzer.detect_recomposition(lean_trend, body_fat_trend)
        assert is_recomp is True
    
    def test_detect_recomposition_negative_lean_declining(self):
        """Test no recomposition when lean mass is declining."""
        lean_trend = TrendInfo(
            metric_name='lean_mass_kg',
            direction='declining',
            rate_of_change=-0.5,
            rate_of_change_unit='kg per month',
            percent_change=-5.0,
            r_squared=0.8,
            p_value=0.01,
            is_significant=True,
            baseline_value=64.0,
            current_value=60.8
        )
        
        body_fat_trend = TrendInfo(
            metric_name='body_fat_pct',
            direction='improving',  # Body fat decreasing (good)
            rate_of_change=-0.005,
            rate_of_change_unit='% per month',
            percent_change=-2.5,
            r_squared=0.7,
            p_value=0.02,
            is_significant=True,
            baseline_value=0.20,
            current_value=0.195
        )
        
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame(index=dates)
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        
        is_recomp = analyzer.detect_recomposition(lean_trend, body_fat_trend)
        assert is_recomp is False
    
    def test_detect_recomposition_negative_body_fat_improving(self):
        """Test no recomposition when body fat is increasing (declining direction)."""
        lean_trend = TrendInfo(
            metric_name='lean_mass_kg',
            direction='improving',
            rate_of_change=0.5,
            rate_of_change_unit='kg per month',
            percent_change=5.0,
            r_squared=0.8,
            p_value=0.01,
            is_significant=True,
            baseline_value=64.0,
            current_value=67.2
        )
        
        body_fat_trend = TrendInfo(
            metric_name='body_fat_pct',
            direction='declining',  # For body fat with lower_is_better, 'declining' means increasing (bad)
            rate_of_change=0.005,
            rate_of_change_unit='% per month',
            percent_change=2.5,
            r_squared=0.7,
            p_value=0.02,
            is_significant=True,
            baseline_value=0.20,
            current_value=0.205
        )
        
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame(index=dates)
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        
        is_recomp = analyzer.detect_recomposition(lean_trend, body_fat_trend)
        assert is_recomp is False


class TestBodyCompAnalyzerLeanMassRatio:
    """Test lean mass ratio calculation."""
    
    def test_calculate_lean_mass_ratio_positive_weight_gain(self):
        """Test lean mass ratio with weight gain."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Simulate weight gain from 80 to 85 kg
        weights = np.linspace(80, 85, len(dates))
        # Body fat stays constant at 20%
        body_fats = np.full(len(dates), 0.20)
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        ratio = analyzer.calculate_lean_mass_ratio()
        
        # Weight gain: 5 kg, lean mass gain: 5 * 0.8 = 4 kg
        # Ratio should be 4/5 = 0.8
        assert abs(ratio - 0.8) < 0.1
    
    def test_calculate_lean_mass_ratio_recomposition(self):
        """Test lean mass ratio during recomposition."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Weight gain from 80 to 82 kg
        weights = np.linspace(80, 82, len(dates))
        # Body fat decreases from 20% to 18%
        body_fats = np.linspace(0.20, 0.18, len(dates))
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        ratio = analyzer.calculate_lean_mass_ratio()
        
        # Lean mass start: 80 * 0.8 = 64 kg
        # Lean mass end: 82 * 0.82 = 67.24 kg
        # Lean gain: 3.24 kg, weight gain: 2 kg
        # Ratio should be > 1.0 (gaining more lean than total weight)
        assert ratio > 1.0
    
    def test_calculate_lean_mass_ratio_zero_weight_change(self):
        """Test lean mass ratio with zero weight change."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Weight stays constant
        weights = np.full(len(dates), 80.0)
        body_fats = np.full(len(dates), 0.20)
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        ratio = analyzer.calculate_lean_mass_ratio()
        
        # Should return 0.0 for zero weight change
        assert ratio == 0.0
    
    def test_calculate_lean_mass_ratio_missing_data(self):
        """Test lean mass ratio with missing data."""
        dates = pd.date_range('2024-01-01', '2024-03-31', freq='D')
        data = pd.DataFrame(index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        ratio = analyzer.calculate_lean_mass_ratio()
        
        assert ratio == 0.0


class TestBodyCompAnalyzerSegmental:
    """Test segmental muscle analysis."""
    
    def test_analyze_segmental_muscle_all_segments(self):
        """Test segmental analysis with all body segments."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Create increasing trends for all segments
        data = pd.DataFrame({
            'seg_muscle_l_arm': np.linspace(3.0, 3.5, len(dates)),
            'seg_muscle_r_arm': np.linspace(3.0, 3.5, len(dates)),
            'seg_muscle_trunk': np.linspace(25.0, 26.0, len(dates)),
            'seg_muscle_l_leg': np.linspace(10.0, 10.5, len(dates)),
            'seg_muscle_r_leg': np.linspace(10.0, 10.5, len(dates)),
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        segmental_trends = analyzer.analyze_segmental_muscle()
        
        assert segmental_trends is not None
        assert len(segmental_trends) == 5
        assert 'l_arm' in segmental_trends
        assert 'r_arm' in segmental_trends
        assert 'trunk' in segmental_trends
        assert 'l_leg' in segmental_trends
        assert 'r_leg' in segmental_trends
        
        # All should show improving trends
        for segment, trend in segmental_trends.items():
            assert trend.direction == 'improving'
    
    def test_analyze_segmental_muscle_partial_segments(self):
        """Test segmental analysis with only some segments."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'seg_muscle_l_arm': np.linspace(3.0, 3.5, len(dates)),
            'seg_muscle_r_arm': np.linspace(3.0, 3.5, len(dates)),
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        segmental_trends = analyzer.analyze_segmental_muscle()
        
        assert segmental_trends is not None
        assert len(segmental_trends) == 2
        assert 'l_arm' in segmental_trends
        assert 'r_arm' in segmental_trends
    
    def test_analyze_segmental_muscle_no_data(self):
        """Test segmental analysis with no segmental data."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'weight_kg': [80.0] * len(dates),
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        segmental_trends = analyzer.analyze_segmental_muscle()
        
        assert segmental_trends is None
    
    def test_analyze_segmental_muscle_insufficient_data(self):
        """Test segmental analysis with insufficient data points."""
        dates = pd.date_range('2024-01-01', '2024-01-05', freq='D')  # Only 5 days
        data = pd.DataFrame({
            'seg_muscle_l_arm': [3.0, 3.1, 3.2, 3.3, 3.4],
        }, index=dates)
        
        analyzer = Body_Comp_Analyzer(data, dates[0], dates[-1])
        segmental_trends = analyzer.analyze_segmental_muscle()
        
        # Should return None or empty dict since < 10 data points
        assert segmental_trends is None or len(segmental_trends) == 0


class TestAnalysisEngineBodyComposition:
    """Test Analysis_Engine body composition integration."""
    
    def test_analyze_body_composition_complete(self):
        """Test complete body composition analysis."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        # Simulate recomposition: weight up, body fat down
        weights = np.linspace(80, 85, len(dates))
        body_fats = np.linspace(0.20, 0.18, len(dates))
        
        data = pd.DataFrame({
            'weight_kg': weights,
            'body_fat_pct': body_fats,
            'rhr': np.random.uniform(55, 65, len(dates)),
            'hrv': np.random.uniform(40, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_body_composition()
        
        assert result is not None
        assert isinstance(result, BodyCompResult)
        assert result.lean_mass_trend is not None
        assert result.weight_trend is not None
        assert result.body_fat_pct_trend is not None
        assert result.is_recomposition is True
        assert result.lean_mass_ratio > 1.0  # More lean gain than weight gain
    
    def test_analyze_body_composition_with_muscle_mass(self):
        """Test body composition analysis with muscle mass data."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'weight_kg': np.linspace(80, 85, len(dates)),
            'body_fat_pct': np.linspace(0.20, 0.18, len(dates)),
            'muscle_mass_kg': np.linspace(60, 64, len(dates)),
            'rhr': np.random.uniform(55, 65, len(dates)),
            'hrv': np.random.uniform(40, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_body_composition()
        
        assert result is not None
        assert result.muscle_mass_trend is not None
        assert result.muscle_mass_trend.direction == 'improving'
    
    def test_analyze_body_composition_with_segmental(self):
        """Test body composition analysis with segmental data."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'weight_kg': np.linspace(80, 85, len(dates)),
            'body_fat_pct': np.linspace(0.20, 0.18, len(dates)),
            'seg_muscle_l_arm': np.linspace(3.0, 3.5, len(dates)),
            'seg_muscle_r_arm': np.linspace(3.0, 3.5, len(dates)),
            'rhr': np.random.uniform(55, 65, len(dates)),
            'hrv': np.random.uniform(40, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_body_composition()
        
        assert result is not None
        assert result.segmental_trends is not None
        assert len(result.segmental_trends) == 2
    
    def test_analyze_body_composition_missing_data(self):
        """Test body composition analysis with missing required data."""
        dates = pd.date_range('2024-01-01', '2024-12-31', freq='D')
        data = pd.DataFrame({
            'rhr': np.random.uniform(55, 65, len(dates)),
            'hrv': np.random.uniform(40, 60, len(dates)),
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_body_composition()
        
        assert result is None
    
    def test_analyze_body_composition_insufficient_data(self):
        """Test body composition analysis with insufficient data points."""
        dates = pd.date_range('2024-01-01', '2024-01-05', freq='D')  # Only 5 days
        data = pd.DataFrame({
            'weight_kg': [80, 81, 82, 83, 84],
            'body_fat_pct': [0.20, 0.19, 0.19, 0.18, 0.18],
            'rhr': [60, 61, 62, 63, 64],
            'hrv': [50, 51, 52, 53, 54],
        }, index=dates)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_body_composition()
        
        # Should return None due to insufficient data for trend analysis
        assert result is None
