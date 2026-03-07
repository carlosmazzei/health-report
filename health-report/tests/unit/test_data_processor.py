"""Comprehensive unit tests for DataProcessor.

Tests cover:
- Daily dataframe creation with various date ranges
- Record aggregation with sum and mean metrics
- Sleep aggregation with efficiency calculations
- Workout aggregation and load calculations
- Derived metric calculations (lean mass, ACWR, running form score)
- Rolling average calculations
- Edge cases and error handling
"""

from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import pytest

from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.processing.processor import DataProcessor
from health_report.processing.schema import DailyMetrics


class TestDailyDataframeCreation:
    """Tests for _build_daily_dataframe method."""
    
    def test_single_day_range(self):
        """Test dataframe creation for a single day."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        assert len(df) == 1
        assert df.index[0] == pd.Timestamp('2024-01-01')
    
    def test_week_range(self):
        """Test dataframe creation for a week."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        assert len(df) == 7
        assert df.index[0] == pd.Timestamp('2024-01-01')
        assert df.index[-1] == pd.Timestamp('2024-01-07')
    
    def test_month_range(self):
        """Test dataframe creation for a month."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        assert len(df) == 31
        assert df.index[0] == pd.Timestamp('2024-01-01')
        assert df.index[-1] == pd.Timestamp('2024-01-31')
    
    def test_leap_year_february(self):
        """Test dataframe creation for February in a leap year."""
        start = datetime(2024, 2, 1)
        end = datetime(2024, 2, 29)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        assert len(df) == 29
        assert df.index[-1] == pd.Timestamp('2024-02-29')
    
    def test_year_range(self):
        """Test dataframe creation for a full year."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 12, 31)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        assert len(df) == 366  # 2024 is a leap year


class TestRecordAggregation:
    """Tests for _aggregate_records method."""
    
    def test_sum_metrics_single_day(self):
        """Test sum aggregation for steps on a single day."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name='steps',
                value=3000,
                unit='count'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 12, 0),
                metric_name='steps',
                value=5000,
                unit='count'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 18, 0),
                metric_name='steps',
                value=2000,
                unit='count'
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, records)
        
        assert 'steps' in df.columns
        assert df.loc['2024-01-01', 'steps'] == 10000
    
    def test_sum_metrics_multiple_days(self):
        """Test sum aggregation across multiple days."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='active_cal',
                value=300,
                unit='kcal'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 2, 10, 0),
                metric_name='active_cal',
                value=450,
                unit='kcal'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 3, 10, 0),
                metric_name='active_cal',
                value=200,
                unit='kcal'
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, records)
        
        assert df.loc['2024-01-01', 'active_cal'] == 300
        assert df.loc['2024-01-02', 'active_cal'] == 450
        assert df.loc['2024-01-03', 'active_cal'] == 200
    
    def test_mean_metrics_single_day(self):
        """Test mean aggregation for heart rate on a single day."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name='rhr',
                value=58,
                unit='bpm'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 12, 0),
                metric_name='rhr',
                value=60,
                unit='bpm'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 18, 0),
                metric_name='rhr',
                value=62,
                unit='bpm'
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, records)
        
        assert 'rhr' in df.columns
        assert df.loc['2024-01-01', 'rhr'] == 60.0
    
    def test_mean_metrics_hrv(self):
        """Test mean aggregation for HRV."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name='hrv',
                value=45,
                unit='ms'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 9, 0),
                metric_name='hrv',
                value=55,
                unit='ms'
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, records)
        
        assert df.loc['2024-01-01', 'hrv'] == 50.0
    
    def test_multiple_metrics_same_day(self):
        """Test aggregation of multiple different metrics on the same day."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name='steps',
                value=5000,
                unit='count'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name='rhr',
                value=60,
                unit='bpm'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 12, 0),
                metric_name='steps',
                value=3000,
                unit='count'
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 12, 0),
                metric_name='rhr',
                value=62,
                unit='bpm'
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, records)
        
        assert df.loc['2024-01-01', 'steps'] == 8000  # sum
        assert df.loc['2024-01-01', 'rhr'] == 61.0  # mean
    
    def test_empty_records(self):
        """Test aggregation with no records."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_records(df, [])
        
        assert len(df) == 1
        assert len(df.columns) == 0


class TestSleepAggregation:
    """Tests for _aggregate_sleep method."""
    
    def test_sleep_assigned_to_wake_date(self):
        """Test that sleep is assigned to the wake-up date (morning after)."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        
        sleep = [
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='deep',
                duration_min=90
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_sleep(df, sleep)
        
        # Sleep should be on Jan 2 (wake-up date), not Jan 1
        assert pd.isna(df.loc['2024-01-01', 'sleep_deep_min'])
        assert df.loc['2024-01-02', 'sleep_deep_min'] == 90
    
    def test_multiple_sleep_stages(self):
        """Test aggregation of multiple sleep stages."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        
        sleep = [
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='deep',
                duration_min=90
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='rem',
                duration_min=120
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='core',
                duration_min=180
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='awake',
                duration_min=30
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='inbed',
                duration_min=480
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_sleep(df, sleep)
        
        assert df.loc['2024-01-02', 'sleep_deep_min'] == 90
        assert df.loc['2024-01-02', 'sleep_rem_min'] == 120
        assert df.loc['2024-01-02', 'sleep_core_min'] == 180
        assert df.loc['2024-01-02', 'sleep_awake_min'] == 30
        assert df.loc['2024-01-02', 'sleep_inbed_min'] == 480
    
    def test_sleep_total_calculation(self):
        """Test that total sleep time is calculated correctly."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        
        sleep = [
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='deep',
                duration_min=90
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='rem',
                duration_min=100
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='core',
                duration_min=200
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_sleep(df, sleep)
        
        # Total should be sum of deep + rem + core
        assert df.loc['2024-01-02', 'sleep_total_min'] == 390
    
    def test_sleep_efficiency_calculation(self):
        """Test that sleep efficiency is calculated correctly."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        
        sleep = [
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='deep',
                duration_min=90
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='rem',
                duration_min=90
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='core',
                duration_min=180
            ),
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='inbed',
                duration_min=400
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_sleep(df, sleep)
        
        # Efficiency = (total sleep / time in bed) * 100
        # Total = 90 + 90 + 180 = 360
        # In bed = 400
        # Efficiency = 360 / 400 * 100 = 90%
        assert df.loc['2024-01-02', 'sleep_efficiency'] == 90.0
    
    def test_empty_sleep_records(self):
        """Test aggregation with no sleep records."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_sleep(df, [])
        
        assert len(df) == 1
        assert 'sleep_deep_min' not in df.columns


class TestWorkoutAggregation:
    """Tests for _aggregate_workouts method."""
    
    def test_single_workout(self):
        """Test aggregation of a single workout."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        workouts = [
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 8, 0),
                workout_type='Running',
                duration_min=30,
                calories=300
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_workouts(df, workouts)
        
        assert df.loc['2024-01-01', 'workout_load'] == 300
    
    def test_multiple_workouts_same_day(self):
        """Test aggregation of multiple workouts on the same day."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        workouts = [
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 8, 0),
                workout_type='Running',
                duration_min=30,
                calories=300
            ),
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 18, 0),
                workout_type='Strength',
                duration_min=45,
                calories=250
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_workouts(df, workouts)
        
        assert df.loc['2024-01-01', 'workout_load'] == 550
    
    def test_workouts_multiple_days(self):
        """Test aggregation of workouts across multiple days."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        workouts = [
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 8, 0),
                workout_type='Running',
                duration_min=30,
                calories=300
            ),
            ParsedWorkout(
                start_time=datetime(2024, 1, 2, 8, 0),
                workout_type='Cycling',
                duration_min=60,
                calories=500
            ),
            ParsedWorkout(
                start_time=datetime(2024, 1, 3, 8, 0),
                workout_type='Strength',
                duration_min=45,
                calories=200
            ),
        ]
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_workouts(df, workouts)
        
        assert df.loc['2024-01-01', 'workout_load'] == 300
        assert df.loc['2024-01-02', 'workout_load'] == 500
        assert df.loc['2024-01-03', 'workout_load'] == 200
    
    def test_empty_workouts(self):
        """Test aggregation with no workouts."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df = processor._aggregate_workouts(df, [])
        
        assert len(df) == 1
        assert 'workout_load' not in df.columns


class TestDerivedMetrics:
    """Tests for _compute_derived_metrics method."""
    
    def test_lean_mass_calculation(self):
        """Test lean mass calculation from weight and body fat percentage."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['weight_kg'] = [80.0, 82.0, 81.0]
        df['body_fat_pct'] = [0.15, 0.16, 0.14]
        
        df = processor._compute_derived_metrics(df)
        
        assert 'lean_mass_kg' in df.columns
        assert df.loc['2024-01-01', 'lean_mass_kg'] == 68.0  # 80 * (1 - 0.15)
        assert df.loc['2024-01-02', 'lean_mass_kg'] == 68.88  # 82 * (1 - 0.16)
        assert df.loc['2024-01-03', 'lean_mass_kg'] == 69.66  # 81 * (1 - 0.14)
    
    def test_lean_mass_missing_weight(self):
        """Test that lean mass is not calculated when weight is missing."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['body_fat_pct'] = [0.15]
        
        df = processor._compute_derived_metrics(df)
        
        assert 'lean_mass_kg' not in df.columns
    
    def test_acwr_calculation(self):
        """Test ACWR (Acute:Chronic Workload Ratio) calculation."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 30)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        # Create workout load data: steady 300 cal/day for 28 days, then 450 for 2 days
        workout_loads = [300] * 28 + [450, 450]
        df['workout_load'] = workout_loads
        
        df = processor._compute_derived_metrics(df)
        
        assert 'acwr_acute' in df.columns
        assert 'acwr_chronic' in df.columns
        assert 'acwr' in df.columns
        
        # On day 30: acute (last 7 days) = (300*5 + 450*2)/7 = 342.86
        # chronic (last 28 days) = (300*26 + 450*2)/28 = 310.71
        # ACWR = 342.86 / 310.71 = 1.103
        acwr_day_30 = df.loc['2024-01-30', 'acwr']
        assert 1.10 < acwr_day_30 < 1.11
    
    def test_acwr_with_zero_chronic(self):
        """Test ACWR handles division by zero gracefully."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['workout_load'] = [0, 0, 0, 0, 0, 0, 300]
        
        df = processor._compute_derived_metrics(df)
        
        # Should not crash, ACWR should be NaN where chronic is 0
        assert 'acwr' in df.columns
        # Last day has some acute load but very low chronic, should be finite
        assert not np.isinf(df.loc['2024-01-07', 'acwr'])
    
    def test_running_form_score_calculation(self):
        """Test running form score calculation from running metrics."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        
        # Optimal values: cadence=180, vert_osc=6, gct=200
        df['run_power_w'] = [250, 250, 250]
        df['run_cadence_spm'] = [180, 175, 185]  # Optimal, -5, +5
        df['run_vert_osc_cm'] = [6, 8, 10]  # Optimal, +2, +4
        df['run_gct_ms'] = [200, 220, 250]  # Optimal, +20, +50
        
        df = processor._compute_derived_metrics(df)
        
        assert 'run_form_score' in df.columns
        
        # Day 1 should have highest score (all optimal)
        score_day_1 = df.loc['2024-01-01', 'run_form_score']
        score_day_2 = df.loc['2024-01-02', 'run_form_score']
        score_day_3 = df.loc['2024-01-03', 'run_form_score']
        
        assert score_day_1 > score_day_2
        assert score_day_2 > score_day_3
        assert 0 <= score_day_1 <= 100
        assert 0 <= score_day_3 <= 100
    
    def test_running_form_score_missing_metrics(self):
        """Test that running form score is not calculated when metrics are missing."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 1)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['run_cadence_spm'] = [180]  # Only one metric
        
        df = processor._compute_derived_metrics(df)
        
        assert 'run_form_score' not in df.columns


class TestRollingAverages:
    """Tests for _compute_rolling_averages method."""
    
    def test_rolling_average_7_days(self):
        """Test 7-day rolling average calculation."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 10)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['rhr'] = [60, 61, 62, 63, 64, 65, 66, 67, 68, 69]
        
        df = processor._compute_rolling_averages(df)
        
        assert 'rhr_7d' in df.columns
        
        # Day 1: only 1 value, average = 60
        assert df.loc['2024-01-01', 'rhr_7d'] == 60.0
        
        # Day 7: average of first 7 days = (60+61+62+63+64+65+66)/7 = 63
        assert df.loc['2024-01-07', 'rhr_7d'] == 63.0
        
        # Day 10: average of days 4-10 = (63+64+65+66+67+68+69)/7 = 66
        assert df.loc['2024-01-10', 'rhr_7d'] == 66.0
    
    def test_rolling_average_with_missing_values(self):
        """Test rolling average handles missing values correctly."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['hrv'] = [50, np.nan, 52, 53, np.nan, 55, 56]
        
        df = processor._compute_rolling_averages(df)
        
        assert 'hrv_7d' in df.columns
        # Rolling average should skip NaN values
        assert not pd.isna(df.loc['2024-01-07', 'hrv_7d'])
    
    def test_rolling_average_multiple_metrics(self):
        """Test rolling averages for multiple metrics."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        df['rhr'] = [60, 61, 62, 63, 64, 65, 66]
        df['steps'] = [8000, 9000, 10000, 11000, 12000, 13000, 14000]
        df['weight_kg'] = [80, 80.1, 80.2, 80.1, 80.0, 79.9, 79.8]
        
        df = processor._compute_rolling_averages(df)
        
        assert 'rhr_7d' in df.columns
        assert 'steps_7d' in df.columns
        assert 'weight_kg_7d' in df.columns
        
        # Verify calculations
        assert df.loc['2024-01-07', 'rhr_7d'] == 63.0
        assert df.loc['2024-01-07', 'steps_7d'] == 11000.0
    
    def test_rolling_average_not_computed_for_missing_metric(self):
        """Test that rolling average is not computed for metrics not in dataframe."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        processor = DataProcessor(start, end)
        df = processor._build_daily_dataframe()
        # Don't add any metrics
        
        df = processor._compute_rolling_averages(df)
        
        # No rolling average columns should be added
        assert 'rhr_7d' not in df.columns
        assert 'steps_7d' not in df.columns


class TestFullProcessingPipeline:
    """Integration tests for the full process() method."""
    
    def test_process_with_all_data_types(self):
        """Test full processing pipeline with records, sleep, and workouts."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        parsed_data = {
            'records': [
                ParsedRecord(
                    timestamp=datetime(2024, 1, i, 10, 0),
                    metric_name='steps',
                    value=10000 + i * 1000,
                    unit='count'
                )
                for i in range(1, 8)
            ] + [
                ParsedRecord(
                    timestamp=datetime(2024, 1, i, 10, 0),
                    metric_name='rhr',
                    value=60 + i,
                    unit='bpm'
                )
                for i in range(1, 8)
            ],
            'sleep': [
                ParsedSleepRecord(
                    start_time=datetime(2024, 1, i, 22, 0),
                    end_time=datetime(2024, 1, i+1, 6, 0),
                    stage='deep',
                    duration_min=90
                )
                for i in range(1, 7)
            ],
            'workouts': [
                ParsedWorkout(
                    start_time=datetime(2024, 1, i, 8, 0),
                    workout_type='Running',
                    duration_min=30,
                    calories=300
                )
                for i in range(1, 8)
            ],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        # Verify result type
        assert isinstance(result, DailyMetrics)
        assert isinstance(result.data, pd.DataFrame)
        assert len(result.data) == 7
        
        # Verify all metric types are present
        assert 'steps' in result.data.columns
        assert 'rhr' in result.data.columns
        assert 'sleep_deep_min' in result.data.columns
        assert 'workout_load' in result.data.columns
        
        # Verify rolling averages were computed
        assert 'steps_7d' in result.data.columns
        assert 'rhr_7d' in result.data.columns
        
        # Verify specific values
        assert result.data.loc['2024-01-01', 'steps'] == 11000
        assert result.data.loc['2024-01-01', 'rhr'] == 61
        assert result.data.loc['2024-01-01', 'workout_load'] == 300
    
    def test_process_with_empty_data(self):
        """Test processing with empty data."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 7)
        
        parsed_data = {
            'records': [],
            'sleep': [],
            'workouts': [],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        assert isinstance(result, DailyMetrics)
        assert len(result.data) == 7
        # Should have empty dataframe with date index
        assert len(result.data.columns) == 0
    
    def test_process_with_partial_data(self):
        """Test processing with only some data types."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        parsed_data = {
            'records': [
                ParsedRecord(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    metric_name='steps',
                    value=10000,
                    unit='count'
                ),
            ],
            'sleep': [],
            'workouts': [],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        assert 'steps' in result.data.columns
        assert 'sleep_deep_min' not in result.data.columns
        assert 'workout_load' not in result.data.columns
    
    def test_process_computes_derived_metrics(self):
        """Test that process() computes derived metrics."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        parsed_data = {
            'records': [
                ParsedRecord(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    metric_name='weight_kg',
                    value=80.0,
                    unit='kg'
                ),
                ParsedRecord(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    metric_name='body_fat_pct',
                    value=0.15,
                    unit='fraction'
                ),
            ],
            'sleep': [],
            'workouts': [],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        # Verify derived metric was computed
        assert 'lean_mass_kg' in result.data.columns
        assert result.data.loc['2024-01-01', 'lean_mass_kg'] == 68.0
    
    def test_daily_metrics_to_csv(self):
        """Test DailyMetrics to_csv method."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        parsed_data = {
            'records': [
                ParsedRecord(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    metric_name='steps',
                    value=10000,
                    unit='count'
                ),
            ],
            'sleep': [],
            'workouts': [],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        # Test to_csv doesn't crash (we won't actually write to disk in unit test)
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
            temp_path = f.name
        
        try:
            result.to_csv(temp_path)
            assert os.path.exists(temp_path)
            
            # Read back and verify
            df_read = pd.read_csv(temp_path, index_col=0, parse_dates=True)
            assert 'steps' in df_read.columns
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_daily_metrics_get_metric(self):
        """Test DailyMetrics get_metric method."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 3)
        
        parsed_data = {
            'records': [
                ParsedRecord(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    metric_name='steps',
                    value=10000,
                    unit='count'
                ),
                ParsedRecord(
                    timestamp=datetime(2024, 1, 2, 10, 0),
                    metric_name='steps',
                    value=12000,
                    unit='count'
                ),
            ],
            'sleep': [],
            'workouts': [],
        }
        
        processor = DataProcessor(start, end)
        result = processor.process(parsed_data)
        
        # Get existing metric
        steps_series = result.get_metric('steps')
        assert isinstance(steps_series, pd.Series)
        assert steps_series.loc['2024-01-01'] == 10000
        assert steps_series.loc['2024-01-02'] == 12000
        
        # Get non-existent metric
        missing_series = result.get_metric('nonexistent')
        assert isinstance(missing_series, pd.Series)
        assert len(missing_series) == 0
