"""Unit tests for Strength_Analyzer component."""

import pandas as pd
import pytest
from datetime import datetime

from health_report.processing.analysis_engine import Strength_Analyzer


class TestStrengthAnalyzer:
    """Test suite for Strength_Analyzer."""
    
    def test_calculate_training_volume_basic(self):
        """Test basic training volume calculation."""
        # Create sample Fitbod data (each row is a set)
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Barbell Squat', 'Barbell Squat', 'Barbell Squat'],
            'reps': [10, 10, 8],
            'weight': [100, 100, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Expected: (10*100) + (10*100) + (8*100) = 2800 kg
        assert len(volume) == 1
        assert volume.iloc[0] == 2800
        assert volume.index[0] == pd.Timestamp('2024-01-15')
    
    def test_calculate_training_volume_multiple_days(self):
        """Test volume calculation across multiple days."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-16', '2024-01-16']),
            'exercise': ['Bench Press', 'Bench Press', 'Bench Press', 'Bench Press'],
            'reps': [12, 10, 12, 10],
            'weight': [80, 80, 85, 85]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Bench Press')
        
        # Day 1: (12*80) + (10*80) = 1760 kg
        # Day 2: (12*85) + (10*85) = 1870 kg
        assert len(volume) == 2
        assert volume.loc[pd.Timestamp('2024-01-15')] == 1760
        assert volume.loc[pd.Timestamp('2024-01-16')] == 1870
    
    def test_calculate_training_volume_with_sets_column(self):
        """Test volume calculation when 'sets' column is present."""
        # Some data formats might have a 'sets' column
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15']),
            'exercise': ['Deadlift', 'Deadlift'],
            'sets': [3, 2],
            'reps': [8, 10],
            'weight': [120, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Deadlift')
        
        # Expected: (3*8*120) + (2*10*100) = 2880 + 2000 = 4880 kg
        assert len(volume) == 1
        assert volume.iloc[0] == 4880
    
    def test_calculate_training_volume_exercise_not_found(self):
        """Test volume calculation for non-existent exercise."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Barbell Squat'],
            'reps': [10],
            'weight': [100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Bench Press')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_calculate_training_volume_empty_dataframe(self):
        """Test volume calculation with empty DataFrame."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_calculate_training_volume_none_dataframe(self):
        """Test volume calculation with None DataFrame."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_calculate_training_volume_mixed_exercises(self):
        """Test volume calculation filters correctly by exercise."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Barbell Squat', 'Bench Press', 'Barbell Squat'],
            'reps': [10, 12, 8],
            'weight': [100, 80, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        squat_volume = analyzer.calculate_training_volume('Barbell Squat')
        bench_volume = analyzer.calculate_training_volume('Bench Press')
        
        # Squat: (10*100) + (8*100) = 1800 kg
        # Bench: (12*80) = 960 kg
        assert squat_volume.iloc[0] == 1800
        assert bench_volume.iloc[0] == 960
    
    def test_calculate_training_volume_date_index_conversion(self):
        """Test that date index is properly converted to DatetimeIndex."""
        fitbod_df = pd.DataFrame({
            'date': ['2024-01-15', '2024-01-16'],  # String dates
            'exercise': ['Barbell Squat', 'Barbell Squat'],
            'reps': [10, 10],
            'weight': [100, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Should convert to DatetimeIndex
        assert isinstance(volume.index, pd.DatetimeIndex)
        assert len(volume) == 2


class TestEstimate1RM:
    """Test suite for 1RM estimation using Epley formula."""
    
    def test_estimate_1rm_basic(self):
        """Test basic 1RM estimation with Epley formula."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Test: 100kg × 10 reps
        # Expected: 100 × (1 + 10/30) = 100 × 1.333... = 133.33 kg
        result = analyzer.estimate_1rm(weight=100, reps=10)
        assert abs(result - 133.33) < 0.01
    
    def test_estimate_1rm_single_rep(self):
        """Test 1RM estimation with 1 rep (should equal weight)."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Test: 150kg × 1 rep
        # Expected: 150 × (1 + 1/30) = 150 × 1.0333... = 155 kg
        result = analyzer.estimate_1rm(weight=150, reps=1)
        assert abs(result - 155.0) < 0.01
    
    def test_estimate_1rm_high_reps(self):
        """Test 1RM estimation with higher rep range."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Test: 80kg × 15 reps
        # Expected: 80 × (1 + 15/30) = 80 × 1.5 = 120 kg
        result = analyzer.estimate_1rm(weight=80, reps=15)
        assert abs(result - 120.0) < 0.01
    
    def test_estimate_1rm_zero_reps(self):
        """Test 1RM estimation with 0 reps (edge case)."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Test: 100kg × 0 reps
        # Expected: 100 × (1 + 0/30) = 100 kg
        result = analyzer.estimate_1rm(weight=100, reps=0)
        assert abs(result - 100.0) < 0.01
    
    def test_estimate_1rm_different_weights(self):
        """Test 1RM estimation with various weights."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Test multiple scenarios
        test_cases = [
            (50, 5, 50 * (1 + 5/30)),   # 58.33 kg
            (200, 3, 200 * (1 + 3/30)),  # 220 kg
            (60, 12, 60 * (1 + 12/30)),  # 84 kg
        ]
        
        for weight, reps, expected in test_cases:
            result = analyzer.estimate_1rm(weight=weight, reps=reps)
            assert abs(result - expected) < 0.01, f"Failed for {weight}kg × {reps} reps"


class TestProgressiveOverload:
    """Test suite for progressive overload detection."""
    
    def test_detect_progressive_overload_improving_trend(self):
        """Test progressive overload detection with improving trend."""
        # Create data showing clear progressive overload (>10% increase)
        # Need 90 days: first 30 for baseline, last 30 for current, middle 30 for trend
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': [100 + i * 0.5 for i in range(90)]  # Increasing from 100 to 144.5 kg
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should detect progressive overload (>10% increase from baseline to current)
        assert result == True
    
    def test_detect_progressive_overload_stable_trend(self):
        """Test progressive overload detection with stable trend."""
        # Create data with stable volume (no progressive overload)
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Bench Press'] * 90,
            'reps': [10] * 90,
            'weight': [80] * 90  # Constant weight
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Bench Press')
        
        # Should NOT detect progressive overload
        assert result == False
    
    def test_detect_progressive_overload_declining_trend(self):
        """Test progressive overload detection with declining trend."""
        # Create data with declining volume
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Deadlift'] * 90,
            'reps': [10] * 90,
            'weight': [150 - i * 0.3 for i in range(90)]  # Decreasing from 150 to 123 kg
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Deadlift')
        
        # Should NOT detect progressive overload
        assert result == False
    
    def test_detect_progressive_overload_insufficient_data(self):
        """Test progressive overload detection with insufficient data."""
        # Create data with only 5 data points (< 10 required)
        dates = pd.date_range('2024-01-01', periods=5, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 5,
            'reps': [10] * 5,
            'weight': [100, 105, 110, 115, 120]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-05')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should return False due to insufficient data
        assert result is False
    
    def test_detect_progressive_overload_exercise_not_found(self):
        """Test progressive overload detection for non-existent exercise."""
        fitbod_df = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': [100] * 90
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Bench Press')
        
        # Should return False for non-existent exercise
        assert result == False
    
    def test_detect_progressive_overload_small_increase(self):
        """Test progressive overload detection with <10% increase."""
        # Create data with 8% increase (below 10% threshold)
        # Need 90 days for proper baseline/current comparison
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': [100 + i * 0.09 for i in range(90)]  # ~8% increase
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should NOT detect progressive overload (increase < 10%)
        assert result == False
    
    def test_detect_progressive_overload_exactly_10_percent(self):
        """Test progressive overload detection with exactly 10% increase."""
        # Create data with exactly 10% increase
        # Need 90 days for proper baseline/current comparison
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': [100 + i * 0.175 for i in range(90)]  # ~10% increase
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should detect progressive overload (increase >= 10%)
        assert result == True



class TestMuscleGroupAggregation:
    """Test suite for muscle group aggregation methods."""
    
    def test_calculate_muscle_group_volume_basic(self):
        """Test basic muscle group volume calculation."""
        # Create sample Fitbod data with muscle groups
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Barbell Squat', 'Leg Press', 'Leg Extension'],
            'muscle_group': ['Quads', 'Quads', 'Quads'],
            'reps': [10, 12, 15],
            'weight': [100, 200, 50]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Quads')
        
        # Expected: (10*100) + (12*200) + (15*50) = 1000 + 2400 + 750 = 4150 kg
        assert len(volume) == 1
        assert volume.iloc[0] == 4150
        assert volume.index[0] == pd.Timestamp('2024-01-15')
    
    def test_calculate_muscle_group_volume_multiple_days(self):
        """Test muscle group volume across multiple days."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-16', '2024-01-16']),
            'exercise': ['Bench Press', 'Incline Press', 'Bench Press', 'Chest Fly'],
            'muscle_group': ['Chest', 'Chest', 'Chest', 'Chest'],
            'reps': [10, 8, 10, 12],
            'weight': [80, 60, 85, 30]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Chest')
        
        # Day 1: (10*80) + (8*60) = 800 + 480 = 1280 kg
        # Day 2: (10*85) + (12*30) = 850 + 360 = 1210 kg
        assert len(volume) == 2
        assert volume.loc[pd.Timestamp('2024-01-15')] == 1280
        assert volume.loc[pd.Timestamp('2024-01-16')] == 1210
    
    def test_calculate_muscle_group_volume_mixed_groups(self):
        """Test that muscle group volume filters correctly."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Bench Press', 'Barbell Row', 'Overhead Press'],
            'muscle_group': ['Chest', 'Back', 'Shoulders'],
            'reps': [10, 10, 10],
            'weight': [80, 100, 60]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        chest_volume = analyzer.calculate_muscle_group_volume('Chest')
        back_volume = analyzer.calculate_muscle_group_volume('Back')
        shoulder_volume = analyzer.calculate_muscle_group_volume('Shoulders')
        
        # Chest: 10*80 = 800 kg
        # Back: 10*100 = 1000 kg
        # Shoulders: 10*60 = 600 kg
        assert chest_volume.iloc[0] == 800
        assert back_volume.iloc[0] == 1000
        assert shoulder_volume.iloc[0] == 600
    
    def test_calculate_muscle_group_volume_not_found(self):
        """Test muscle group volume for non-existent group."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Bench Press'],
            'muscle_group': ['Chest'],
            'reps': [10],
            'weight': [80]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Legs')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_calculate_muscle_group_volume_no_muscle_group_column(self):
        """Test muscle group volume when muscle_group column is missing."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Bench Press'],
            'reps': [10],
            'weight': [80]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Chest')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_calculate_muscle_group_volume_empty_dataframe(self):
        """Test muscle group volume with empty DataFrame."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Chest')
        
        # Should return empty Series
        assert len(volume) == 0
        assert isinstance(volume, pd.Series)
    
    def test_get_all_muscle_groups_basic(self):
        """Test getting all muscle groups from data."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Bench Press', 'Barbell Row', 'Overhead Press'],
            'muscle_group': ['Chest', 'Back', 'Shoulders'],
            'reps': [10, 10, 10],
            'weight': [80, 100, 60]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        muscle_groups = analyzer.get_all_muscle_groups()
        
        # Should return sorted list of muscle groups
        assert len(muscle_groups) == 3
        assert 'Back' in muscle_groups
        assert 'Chest' in muscle_groups
        assert 'Shoulders' in muscle_groups
        assert muscle_groups == sorted(muscle_groups)
    
    def test_get_all_muscle_groups_excludes_other_and_cardio(self):
        """Test that get_all_muscle_groups excludes 'Other' and 'Cardio'."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15', '2024-01-15', '2024-01-15', '2024-01-15']),
            'exercise': ['Bench Press', 'Treadmill', 'Unknown Exercise', 'Barbell Row'],
            'muscle_group': ['Chest', 'Cardio', 'Other', 'Back'],
            'reps': [10, 0, 10, 10],
            'weight': [80, 0, 50, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        muscle_groups = analyzer.get_all_muscle_groups()
        
        # Should only include Chest and Back
        assert len(muscle_groups) == 2
        assert 'Chest' in muscle_groups
        assert 'Back' in muscle_groups
        assert 'Cardio' not in muscle_groups
        assert 'Other' not in muscle_groups
    
    def test_get_all_muscle_groups_empty_dataframe(self):
        """Test get_all_muscle_groups with empty DataFrame."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        muscle_groups = analyzer.get_all_muscle_groups()
        
        # Should return empty list
        assert muscle_groups == []
    
    def test_get_all_muscle_groups_no_muscle_group_column(self):
        """Test get_all_muscle_groups when muscle_group column is missing."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Bench Press'],
            'reps': [10],
            'weight': [80]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        muscle_groups = analyzer.get_all_muscle_groups()
        
        # Should return empty list
        assert muscle_groups == []
    
    def test_analyze_muscle_group_progression_basic(self):
        """Test basic muscle group progression analysis."""
        # Create data with clear progression for Chest, stable for Back
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        # Chest: improving (weight increases)
        chest_data = pd.DataFrame({
            'date': dates,
            'exercise': ['Bench Press'] * 90,
            'muscle_group': ['Chest'] * 90,
            'reps': [10] * 90,
            'weight': [80 + i * 0.5 for i in range(90)]  # Increasing
        })
        
        # Back: stable (constant weight)
        back_data = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Row'] * 90,
            'muscle_group': ['Back'] * 90,
            'reps': [10] * 90,
            'weight': [100] * 90  # Constant
        })
        
        fitbod_df = pd.concat([chest_data, back_data], ignore_index=True)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.analyze_muscle_group_progression()
        
        # Should have trends for both muscle groups
        assert 'muscle_group_trends' in result
        assert 'Chest' in result['muscle_group_trends']
        assert 'Back' in result['muscle_group_trends']
        
        # Chest should be strongest progression
        assert result['strongest_progression'] == 'Chest'
        
        # Back should need attention (stable)
        assert 'Back' in result['needs_attention']
    
    def test_analyze_muscle_group_progression_declining_trend(self):
        """Test muscle group progression with declining trend."""
        # Create data with declining volume
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Bench Press'] * 90,
            'muscle_group': ['Chest'] * 90,
            'reps': [10] * 90,
            'weight': [100 - i * 0.3 for i in range(90)]  # Decreasing
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.analyze_muscle_group_progression()
        
        # Chest should need attention (declining)
        assert 'Chest' in result['needs_attention']
        
        # No strongest progression (no improving trends)
        assert result['strongest_progression'] is None
    
    def test_analyze_muscle_group_progression_multiple_improving(self):
        """Test muscle group progression with multiple improving groups."""
        # Create data with two improving muscle groups
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        # Chest: 30% improvement
        chest_data = pd.DataFrame({
            'date': dates,
            'exercise': ['Bench Press'] * 90,
            'muscle_group': ['Chest'] * 90,
            'reps': [10] * 90,
            'weight': [80 + i * 0.4 for i in range(90)]
        })
        
        # Back: 20% improvement (less than Chest)
        back_data = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Row'] * 90,
            'muscle_group': ['Back'] * 90,
            'reps': [10] * 90,
            'weight': [100 + i * 0.3 for i in range(90)]
        })
        
        fitbod_df = pd.concat([chest_data, back_data], ignore_index=True)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.analyze_muscle_group_progression()
        
        # Both should have improving trends
        assert result['muscle_group_trends']['Chest'].direction == 'improving'
        assert result['muscle_group_trends']['Back'].direction == 'improving'
        
        # Chest should be strongest (higher percent change)
        assert result['strongest_progression'] == 'Chest'
        
        # Neither should need attention
        assert len(result['needs_attention']) == 0
    
    def test_analyze_muscle_group_progression_insufficient_data(self):
        """Test muscle group progression with insufficient data."""
        # Create data with only 5 data points (< 10 required)
        dates = pd.date_range('2024-01-01', periods=5, freq='D')
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Bench Press'] * 5,
            'muscle_group': ['Chest'] * 5,
            'reps': [10] * 5,
            'weight': [80, 85, 90, 95, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-05')
        )
        
        result = analyzer.analyze_muscle_group_progression()
        
        # Should have no trends due to insufficient data
        assert len(result['muscle_group_trends']) == 0
        assert result['strongest_progression'] is None
        assert len(result['needs_attention']) == 0
    
    def test_analyze_muscle_group_progression_empty_dataframe(self):
        """Test muscle group progression with empty DataFrame."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.analyze_muscle_group_progression()
        
        # Should return empty results
        assert result['muscle_group_trends'] == {}
        assert result['strongest_progression'] is None
        assert result['needs_attention'] == []



class TestTopExercisesSelection:
    """Test suite for top exercises selection by training frequency."""
    
    def test_get_top_exercises_by_frequency_basic(self):
        """Test basic top exercises selection."""
        # Create data with different exercise frequencies
        # Squat: 5 days, Bench: 4 days, Deadlift: 3 days, Row: 2 days, Press: 1 day
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime([
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05',  # Squat
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04',  # Bench
                '2024-01-01', '2024-01-02', '2024-01-03',  # Deadlift
                '2024-01-01', '2024-01-02',  # Row
                '2024-01-01'  # Press
            ]),
            'exercise': [
                'Barbell Squat', 'Barbell Squat', 'Barbell Squat', 'Barbell Squat', 'Barbell Squat',
                'Bench Press', 'Bench Press', 'Bench Press', 'Bench Press',
                'Deadlift', 'Deadlift', 'Deadlift',
                'Barbell Row', 'Barbell Row',
                'Overhead Press'
            ],
            'reps': [10] * 15,
            'weight': [100] * 15
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Should return all 5 exercises in order of frequency
        assert len(top_exercises) == 5
        assert top_exercises[0] == 'Barbell Squat'  # 5 days
        assert top_exercises[1] == 'Bench Press'  # 4 days
        assert top_exercises[2] == 'Deadlift'  # 3 days
        assert top_exercises[3] == 'Barbell Row'  # 2 days
        assert top_exercises[4] == 'Overhead Press'  # 1 day
    
    def test_get_top_exercises_by_frequency_top_3(self):
        """Test selecting top 3 exercises."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime([
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05',  # Squat
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04',  # Bench
                '2024-01-01', '2024-01-02', '2024-01-03',  # Deadlift
                '2024-01-01', '2024-01-02',  # Row
                '2024-01-01'  # Press
            ]),
            'exercise': [
                'Barbell Squat', 'Barbell Squat', 'Barbell Squat', 'Barbell Squat', 'Barbell Squat',
                'Bench Press', 'Bench Press', 'Bench Press', 'Bench Press',
                'Deadlift', 'Deadlift', 'Deadlift',
                'Barbell Row', 'Barbell Row',
                'Overhead Press'
            ],
            'reps': [10] * 15,
            'weight': [100] * 15
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=3)
        
        # Should return only top 3 exercises
        assert len(top_exercises) == 3
        assert top_exercises[0] == 'Barbell Squat'
        assert top_exercises[1] == 'Bench Press'
        assert top_exercises[2] == 'Deadlift'
    
    def test_get_top_exercises_by_frequency_multiple_sets_same_day(self):
        """Test that multiple sets on same day count as one training session."""
        # Squat: 3 sets on 2 days = 2 training sessions
        # Bench: 1 set on 3 days = 3 training sessions
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime([
                '2024-01-01', '2024-01-01', '2024-01-01',  # Squat day 1 (3 sets)
                '2024-01-02', '2024-01-02', '2024-01-02',  # Squat day 2 (3 sets)
                '2024-01-01', '2024-01-02', '2024-01-03'  # Bench (1 set each day)
            ]),
            'exercise': [
                'Barbell Squat', 'Barbell Squat', 'Barbell Squat',
                'Barbell Squat', 'Barbell Squat', 'Barbell Squat',
                'Bench Press', 'Bench Press', 'Bench Press'
            ],
            'reps': [10] * 9,
            'weight': [100] * 9
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=2)
        
        # Bench should be first (3 days) even though Squat has more total sets
        assert len(top_exercises) == 2
        assert top_exercises[0] == 'Bench Press'  # 3 days
        assert top_exercises[1] == 'Barbell Squat'  # 2 days
    
    def test_get_top_exercises_by_frequency_equal_frequency(self):
        """Test behavior when exercises have equal frequency."""
        # All exercises performed on same 3 days
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime([
                '2024-01-01', '2024-01-02', '2024-01-03',  # Squat
                '2024-01-01', '2024-01-02', '2024-01-03',  # Bench
                '2024-01-01', '2024-01-02', '2024-01-03'   # Deadlift
            ]),
            'exercise': [
                'Barbell Squat', 'Barbell Squat', 'Barbell Squat',
                'Bench Press', 'Bench Press', 'Bench Press',
                'Deadlift', 'Deadlift', 'Deadlift'
            ],
            'reps': [10] * 9,
            'weight': [100] * 9
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=3)
        
        # Should return all 3 exercises (order may vary for equal frequencies)
        assert len(top_exercises) == 3
        assert 'Barbell Squat' in top_exercises
        assert 'Bench Press' in top_exercises
        assert 'Deadlift' in top_exercises
    
    def test_get_top_exercises_by_frequency_fewer_than_top_n(self):
        """Test when there are fewer exercises than requested top_n."""
        # Only 2 exercises in data, but requesting top 5
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-01', '2024-01-02', '2024-01-03']),
            'exercise': ['Barbell Squat', 'Barbell Squat', 'Bench Press'],
            'reps': [10, 10, 10],
            'weight': [100, 100, 80]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Should return only 2 exercises (all available)
        assert len(top_exercises) == 2
        assert top_exercises[0] == 'Barbell Squat'  # 2 days
        assert top_exercises[1] == 'Bench Press'  # 1 day
    
    def test_get_top_exercises_by_frequency_empty_dataframe(self):
        """Test top exercises selection with empty DataFrame."""
        fitbod_df = pd.DataFrame()
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Should return empty list
        assert top_exercises == []
        assert isinstance(top_exercises, list)
    
    def test_get_top_exercises_by_frequency_none_dataframe(self):
        """Test top exercises selection with None DataFrame."""
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Should return empty list
        assert top_exercises == []
        assert isinstance(top_exercises, list)
    
    def test_get_top_exercises_by_frequency_no_exercise_column(self):
        """Test top exercises selection when exercise column is missing."""
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-01', '2024-01-02']),
            'reps': [10, 10],
            'weight': [100, 100]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        top_exercises = analyzer.get_top_exercises_by_frequency(top_n=5)
        
        # Should return empty list
        assert top_exercises == []
        assert isinstance(top_exercises, list)
    
    def test_get_top_exercises_by_frequency_default_top_n(self):
        """Test that default top_n is 5."""
        # Create data with 7 exercises
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime([
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05', '2024-01-06', '2024-01-07',
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05', '2024-01-06',
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05',
                '2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04',
                '2024-01-01', '2024-01-02', '2024-01-03',
                '2024-01-01', '2024-01-02',
                '2024-01-01'
            ]),
            'exercise': [
                'Ex1', 'Ex1', 'Ex1', 'Ex1', 'Ex1', 'Ex1', 'Ex1',  # 7 days
                'Ex2', 'Ex2', 'Ex2', 'Ex2', 'Ex2', 'Ex2',  # 6 days
                'Ex3', 'Ex3', 'Ex3', 'Ex3', 'Ex3',  # 5 days
                'Ex4', 'Ex4', 'Ex4', 'Ex4',  # 4 days
                'Ex5', 'Ex5', 'Ex5',  # 3 days
                'Ex6', 'Ex6',  # 2 days
                'Ex7'  # 1 day
            ],
            'reps': [10] * 28,
            'weight': [100] * 28
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Call without specifying top_n (should default to 5)
        top_exercises = analyzer.get_top_exercises_by_frequency()
        
        # Should return exactly 5 exercises
        assert len(top_exercises) == 5
        assert top_exercises == ['Ex1', 'Ex2', 'Ex3', 'Ex4', 'Ex5']
