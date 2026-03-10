"""Unit tests for Analysis_Engine.analyze_strength_progression orchestration."""

import pandas as pd
import pytest
from datetime import datetime

from health_report.processing.analysis_engine import Analysis_Engine
from health_report.processing.analysis_schema import StrengthResult, ExerciseProgression
from health_report.processing.schema import DailyMetrics


class TestStrengthProgressionOrchestration:
    """Test suite for analyze_strength_progression orchestration method."""
    
    def test_analyze_strength_progression_no_fitbod_data(self):
        """Test that method returns None when no Fitbod data available."""
        # Create minimal daily metrics
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=60, freq='D'),
            'rhr': [60] * 60,
            'hrv': [50] * 60
        })
        daily_data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Initialize without Fitbod data
        engine = Analysis_Engine(daily_metrics=daily_metrics)
        
        result = engine.analyze_strength_progression()
        
        assert result is None
    
    def test_analyze_strength_progression_empty_fitbod_data(self):
        """Test that method returns None when Fitbod data is empty."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=60, freq='D'),
            'rhr': [60] * 60,
            'hrv': [50] * 60
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Initialize with empty Fitbod DataFrame
        empty_fitbod = pd.DataFrame()
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=empty_fitbod)
        
        result = engine.analyze_strength_progression()
        
        assert result is None
    
    def test_analyze_strength_progression_missing_required_columns(self):
        """Test that method returns None when required columns are missing."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=60, freq='D'),
            'rhr': [60] * 60,
            'hrv': [50] * 60
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Fitbod data missing 'weight' column
        incomplete_fitbod = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=30, freq='D'),
            'exercise': ['Squat'] * 30,
            'reps': [10] * 30
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=incomplete_fitbod)
        
        result = engine.analyze_strength_progression()
        
        assert result is None
    
    def test_analyze_strength_progression_basic_success(self):
        """Test successful strength progression analysis with basic data."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'rhr': [60] * 90,
            'hrv': [50] * 90
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Create Fitbod data with progressive overload pattern
        dates = []
        exercises = []
        reps = []
        weights = []
        
        # Generate 90 days of data for 3 exercises
        for day in range(90):
            date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)
            
            # Train each exercise 3 times per week (every 2-3 days)
            if day % 3 == 0:  # Squat
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Barbell Squat')
                    reps.append(10)
                    # Progressive weight increase
                    weights.append(100 + day * 0.5)
            
            if day % 3 == 1:  # Bench Press
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Bench Press')
                    reps.append(10)
                    weights.append(80 + day * 0.3)
            
            if day % 3 == 2:  # Deadlift
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Deadlift')
                    reps.append(8)
                    weights.append(120 + day * 0.6)
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': exercises,
            'reps': reps,
            'weight': weights
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=fitbod_df)
        
        result = engine.analyze_strength_progression()
        
        # Verify result structure
        assert result is not None
        assert isinstance(result, StrengthResult)
        assert len(result.top_exercises) > 0
        assert len(result.top_exercises) <= 5
        
        # Verify each exercise has required fields
        for exercise in result.top_exercises:
            assert isinstance(exercise, ExerciseProgression)
            assert exercise.exercise_name in ['Barbell Squat', 'Bench Press', 'Deadlift']
            assert exercise.volume_trend is not None
            assert exercise.estimated_1rm_start >= 0
            assert exercise.estimated_1rm_current >= 0
            assert exercise.has_progressive_overload in [True, False]  # Handle numpy bool
            assert isinstance(exercise.volume_increase_pct, (int, float))
    
    def test_analyze_strength_progression_with_muscle_groups(self):
        """Test strength progression analysis with muscle group data."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'rhr': [60] * 90,
            'hrv': [50] * 90
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Create Fitbod data with muscle group information
        dates = []
        exercises = []
        muscle_groups = []
        reps = []
        weights = []
        
        for day in range(90):
            date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)
            
            if day % 2 == 0:  # Chest day
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Bench Press')
                    muscle_groups.append('Chest')
                    reps.append(10)
                    weights.append(80 + day * 0.3)
            else:  # Back day
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Barbell Row')
                    muscle_groups.append('Back')
                    reps.append(10)
                    weights.append(70 + day * 0.2)
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': exercises,
            'muscle_group': muscle_groups,
            'reps': reps,
            'weight': weights
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=fitbod_df)
        
        result = engine.analyze_strength_progression()
        
        # Verify muscle group analysis
        assert result is not None
        assert isinstance(result.muscle_group_volumes, dict)
        assert len(result.muscle_group_volumes) > 0
        
        # Verify strongest progression is identified
        assert result.strongest_progression is not None
        assert isinstance(result.strongest_progression, str)
        
        # Verify needs_attention is a list
        assert isinstance(result.needs_attention, list)
    
    def test_analyze_strength_progression_progressive_overload_detection(self):
        """Test that progressive overload is correctly detected."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'rhr': [60] * 90,
            'hrv': [50] * 90
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Create data with clear progressive overload (>10% increase)
        dates = []
        exercises = []
        reps = []
        weights = []
        
        for day in range(90):
            if day % 3 == 0:  # Train every 3 days
                date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)
                for set_num in range(3):
                    dates.append(date)
                    exercises.append('Squat')
                    reps.append(10)
                    # 20% weight increase over 90 days
                    weights.append(100 + day * 0.22)
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': exercises,
            'reps': reps,
            'weight': weights
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=fitbod_df)
        
        result = engine.analyze_strength_progression()
        
        assert result is not None
        assert len(result.top_exercises) > 0
        
        # Find the Squat exercise
        squat_exercise = next(
            (ex for ex in result.top_exercises if ex.exercise_name == 'Squat'),
            None
        )
        
        assert squat_exercise is not None
        # Should detect progressive overload due to >10% volume increase
        assert squat_exercise.has_progressive_overload == True  # Use == instead of is
        assert squat_exercise.volume_increase_pct > 10.0
    
    def test_analyze_strength_progression_1rm_estimation(self):
        """Test that 1RM estimates are calculated correctly."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'rhr': [60] * 90,
            'hrv': [50] * 90
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Create data with known weights and reps for 1RM calculation
        dates = []
        exercises = []
        reps = []
        weights = []
        
        # First 30 days: 100kg x 10 reps
        for day in range(30):
            if day % 3 == 0:
                date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)
                dates.append(date)
                exercises.append('Bench Press')
                reps.append(10)
                weights.append(100)
        
        # Last 30 days: 110kg x 10 reps
        for day in range(60, 90):
            if day % 3 == 0:
                date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day)
                dates.append(date)
                exercises.append('Bench Press')
                reps.append(10)
                weights.append(110)
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': exercises,
            'reps': reps,
            'weight': weights
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=fitbod_df)
        
        result = engine.analyze_strength_progression()
        
        assert result is not None
        assert len(result.top_exercises) > 0
        
        bench_exercise = result.top_exercises[0]
        
        # Expected 1RM using Epley formula: weight * (1 + reps/30)
        # Start: 100 * (1 + 10/30) = 100 * 1.333 = 133.3
        # Current: 110 * (1 + 10/30) = 110 * 1.333 = 146.7
        assert bench_exercise.estimated_1rm_start > 0
        assert bench_exercise.estimated_1rm_current > 0
        assert bench_exercise.estimated_1rm_current > bench_exercise.estimated_1rm_start
    
    def test_analyze_strength_progression_insufficient_exercise_data(self):
        """Test handling when exercises have insufficient data points."""
        daily_data = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=90, freq='D'),
            'rhr': [60] * 90,
            'hrv': [50] * 90
        })
        daily_data.set_index('date', inplace=True)
        
        
        daily_metrics = DailyMetrics(data=daily_data)
        
        # Create data with only 5 data points (less than minimum 10)
        fitbod_df = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=5, freq='D'),
            'exercise': ['Squat'] * 5,
            'reps': [10] * 5,
            'weight': [100] * 5
        })
        
        engine = Analysis_Engine(daily_metrics=daily_metrics, fitbod_df=fitbod_df)
        
        result = engine.analyze_strength_progression()
        
        # Should return None because no exercises have sufficient data
        assert result is None
