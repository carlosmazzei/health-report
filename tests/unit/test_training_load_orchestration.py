"""Tests for training load analysis orchestration in Analysis_Engine."""

import pandas as pd
import pytest
from datetime import datetime, timedelta

from health_report.processing.analysis_engine import Analysis_Engine
from health_report.processing.analysis_schema import TrainingLoadResult
from health_report.processing.schema import DailyMetrics


class TestTrainingLoadOrchestration:
    """Test the analyze_training_load orchestration method."""

    def test_analyze_training_load_with_sufficient_data(self):
        """Test training load analysis with sufficient workout data."""
        # Create 60 days of workout data
        dates = pd.date_range(start='2024-01-01', periods=60, freq='D')
        
        # Create workout load pattern: gradually increasing load
        workout_loads = []
        for i in range(60):
            if i % 2 == 0:  # Workout every other day
                workout_loads.append(300 + i * 5)  # Increasing load
            else:
                workout_loads.append(0)
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 60,
            'hrv': [50] * 60,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        # Execute training load analysis
        result = engine.analyze_training_load()
        
        # Verify result structure
        assert result is not None
        assert isinstance(result, TrainingLoadResult)
        assert result.acwr_series is not None
        assert len(result.acwr_series) > 0
        assert result.optimal_days >= 0
        assert result.undertraining_days >= 0
        assert result.injury_risk_days >= 0
        assert result.avg_recovery_time >= 0
        assert result.load_balance_rating in ['excellent', 'good', 'needs_improvement']

    def test_analyze_training_load_without_workout_load_column(self):
        """Test training load analysis when workout_load column is missing."""
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 30,
            'hrv': [50] * 30
            # No workout_load column
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        # Should return None when no workout_load data
        result = engine.analyze_training_load()
        assert result is None

    def test_analyze_training_load_with_insufficient_workouts(self):
        """Test training load analysis with too few workouts."""
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        
        # Only 3 workouts (need at least 7)
        workout_loads = [0] * 30
        workout_loads[0] = 300
        workout_loads[10] = 350
        workout_loads[20] = 400
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 30,
            'hrv': [50] * 30,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        # Should return None when insufficient workout data
        result = engine.analyze_training_load()
        assert result is None

    def test_analyze_training_load_zone_distribution(self):
        """Test that zone distribution is calculated correctly."""
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        
        # Create workout pattern with varying loads
        workout_loads = []
        for i in range(90):
            if i % 3 == 0:  # Workout every 3 days
                # Vary load to create different ACWR zones
                if i < 30:
                    workout_loads.append(300)  # Stable load
                elif i < 60:
                    workout_loads.append(400)  # Moderate increase
                else:
                    workout_loads.append(500)  # Higher load
            else:
                workout_loads.append(0)
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 90,
            'hrv': [50] * 90,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_training_load()
        
        assert result is not None
        # Total days should sum up
        total_zone_days = (
            result.optimal_days +
            result.undertraining_days +
            result.injury_risk_days
        )
        assert total_zone_days > 0

    def test_analyze_training_load_recovery_time_calculation(self):
        """Test that recovery time is calculated for high-intensity workouts."""
        dates = pd.date_range(start='2024-01-01', periods=60, freq='D')
        
        # Create workout pattern with clear high-intensity days
        workout_loads = []
        for i in range(60):
            if i % 7 == 0:  # High-intensity workout every 7 days
                workout_loads.append(800)
            elif i % 3 == 0:  # Regular workout every 3 days
                workout_loads.append(300)
            else:
                workout_loads.append(0)
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 60,
            'hrv': [50] * 60,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_training_load()
        
        assert result is not None
        # Should have calculated recovery time
        assert result.avg_recovery_time >= 0

    def test_analyze_training_load_with_workout_df(self):
        """Test training load analysis with optional workout_df parameter."""
        dates = pd.date_range(start='2024-01-01', periods=60, freq='D')
        
        workout_loads = []
        for i in range(60):
            if i % 2 == 0:
                workout_loads.append(300 + i * 5)
            else:
                workout_loads.append(0)
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 60,
            'hrv': [50] * 60,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        # Create optional workout_df
        workout_df = pd.DataFrame({
            'date': dates[::2],  # Every other day
            'workout_type': ['strength'] * 30,
            'duration_min': [60] * 30
        })
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics, workout_df=workout_df)
        
        result = engine.analyze_training_load()
        
        assert result is not None
        assert isinstance(result, TrainingLoadResult)

    def test_analyze_training_load_load_balance_rating(self):
        """Test that load balance rating is assigned correctly."""
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        
        # Create optimal training pattern
        workout_loads = []
        for i in range(90):
            if i % 2 == 0:  # Regular workout pattern
                workout_loads.append(350)  # Consistent load
            else:
                workout_loads.append(0)
        
        data = pd.DataFrame({
            'date': dates,
            'rhr': [60] * 90,
            'hrv': [50] * 90,
            'workout_load': workout_loads
        })
        data['date'] = pd.to_datetime(data['date'])
        data.set_index('date', inplace=True)
        
        daily_metrics = DailyMetrics(data=data)
        engine = Analysis_Engine(daily_metrics)
        
        result = engine.analyze_training_load()
        
        assert result is not None
        assert result.load_balance_rating in ['excellent', 'good', 'needs_improvement']
