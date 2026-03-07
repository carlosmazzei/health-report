"""Comprehensive unit tests for DataProcessor.

Tests cover:
- Daily dataframe creation
- Record aggregation (sum and mean metrics)
- Sleep aggregation
- Workout aggregation
- Derived metric calculations (lean mass, ACWR, running form score)
- Rolling average calculations
- Full processing pipeline integration
"""

from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import pytest

from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.processing.processor import DataProcessor


def test_build_daily_dataframe():
    """Test that daily dataframe is created with correct date range."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 7)
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    
    assert len(df) == 7
    assert df.index[0] == pd.Timestamp('2024-01-01')
    assert df.index[-1] == pd.Timestamp('2024-01-07')


def test_aggregate_records_sum():
    """Test aggregation of sum metrics (steps, calories)."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    records = [
        ParsedRecord(
            timestamp=datetime(2024, 1, 1, 10, 0),
            metric_name='steps',
            value=5000,
            unit='count'
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 1, 15, 0),
            metric_name='steps',
            value=3000,
            unit='count'
        ),
    ]
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df = processor._aggregate_records(df, records)
    
    assert 'steps' in df.columns
    assert df.loc['2024-01-01', 'steps'] == 8000


def test_aggregate_records_mean():
    """Test aggregation of mean metrics (heart rate, HRV)."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    records = [
        ParsedRecord(
            timestamp=datetime(2024, 1, 1, 10, 0),
            metric_name='rhr',
            value=60,
            unit='bpm'
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 1, 15, 0),
            metric_name='rhr',
            value=62,
            unit='bpm'
        ),
    ]
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df = processor._aggregate_records(df, records)
    
    assert 'rhr' in df.columns
    assert df.loc['2024-01-01', 'rhr'] == 61


def test_aggregate_sleep():
    """Test sleep aggregation assigned to wake-up date."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    sleep = [
        ParsedSleepRecord(
            start_time=datetime(2024, 1, 1, 22, 0),
            end_time=datetime(2024, 1, 2, 6, 0),
            stage='deep',
            duration_min=120
        ),
        ParsedSleepRecord(
            start_time=datetime(2024, 1, 1, 22, 0),
            end_time=datetime(2024, 1, 2, 6, 0),
            stage='rem',
            duration_min=90
        ),
    ]
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df = processor._aggregate_sleep(df, sleep)
    
    # Sleep should be assigned to wake-up date (Jan 2)
    assert 'sleep_deep_min' in df.columns
    assert 'sleep_rem_min' in df.columns
    assert df.loc['2024-01-02', 'sleep_deep_min'] == 120
    assert df.loc['2024-01-02', 'sleep_rem_min'] == 90


def test_aggregate_workouts():
    """Test workout aggregation by day."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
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
            calories=200
        ),
    ]
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df = processor._aggregate_workouts(df, workouts)
    
    assert 'workout_load' in df.columns
    assert df.loc['2024-01-01', 'workout_load'] == 500


def test_compute_derived_metrics_lean_mass():
    """Test lean mass calculation."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df['weight_kg'] = [80.0, 80.0]
    df['body_fat_pct'] = [0.15, 0.15]
    
    df = processor._compute_derived_metrics(df)
    
    assert 'lean_mass_kg' in df.columns
    assert df.loc['2024-01-01', 'lean_mass_kg'] == 68.0


def test_compute_rolling_averages():
    """Test 7-day rolling average calculation."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 7)
    
    processor = DataProcessor(start, end)
    df = processor._build_daily_dataframe()
    df['rhr'] = [60, 61, 62, 63, 64, 65, 66]
    
    df = processor._compute_rolling_averages(df)
    
    assert 'rhr_7d' in df.columns
    # First value should be 60 (1-day average)
    assert df.loc['2024-01-01', 'rhr_7d'] == 60
    # Last value should be average of all 7 days
    assert df.loc['2024-01-07', 'rhr_7d'] == 63.0


def test_process_integration():
    """Test full processing pipeline."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    parsed_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='steps',
                value=10000,
                unit='count'
            ),
        ],
        'sleep': [
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 1, 22, 0),
                end_time=datetime(2024, 1, 2, 6, 0),
                stage='deep',
                duration_min=120
            ),
        ],
        'workouts': [
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 8, 0),
                workout_type='Running',
                duration_min=30,
                calories=300
            ),
        ],
    }
    
    processor = DataProcessor(start, end)
    result = processor.process(parsed_data)
    
    # Verify result is DailyMetrics
    assert result.data is not None
    assert isinstance(result.data, pd.DataFrame)
    
    # Verify metrics are present
    assert 'steps' in result.data.columns
    assert 'sleep_deep_min' in result.data.columns
    assert 'workout_load' in result.data.columns
    
    # Verify rolling averages were computed
    assert 'steps_7d' in result.data.columns



def test_process_multi_source_basic():
    """Test basic multi-source processing with no conflicts."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    # Source 1 provides steps
    source1_data = {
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
    
    # Source 2 provides heart rate
    source2_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='rhr',
                value=60,
                unit='bpm'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    sources = [
        {'name': 'source1', 'priority': 1, 'data': source1_data},
        {'name': 'source2', 'priority': 2, 'data': source2_data},
    ]
    
    processor = DataProcessor(start, end)
    result = processor.process_multi_source(sources)
    
    # Both metrics should be present
    assert 'steps' in result.data.columns
    assert 'rhr' in result.data.columns
    assert result.data.loc['2024-01-01', 'steps'] == 10000
    assert result.data.loc['2024-01-01', 'rhr'] == 60


def test_process_multi_source_conflict_resolution():
    """Test that higher priority source wins in conflicts."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    # Source 1 (high priority) provides steps = 10000
    source1_data = {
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
    
    # Source 2 (low priority) provides steps = 5000
    source2_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='steps',
                value=5000,
                unit='count'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    sources = [
        {'name': 'high_priority', 'priority': 1, 'data': source1_data},
        {'name': 'low_priority', 'priority': 10, 'data': source2_data},
    ]
    
    processor = DataProcessor(start, end)
    result = processor.process_multi_source(sources)
    
    # High priority source should win
    assert result.data.loc['2024-01-01', 'steps'] == 10000


def test_process_multi_source_priority_ordering():
    """Test that sources are processed in priority order."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    
    # Three sources with different priorities providing same metric
    source1_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='rhr',
                value=60,
                unit='bpm'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    source2_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='rhr',
                value=65,
                unit='bpm'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    source3_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='rhr',
                value=70,
                unit='bpm'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    sources = [
        {'name': 'medium', 'priority': 5, 'data': source2_data},
        {'name': 'low', 'priority': 10, 'data': source3_data},
        {'name': 'high', 'priority': 1, 'data': source1_data},
    ]
    
    processor = DataProcessor(start, end)
    result = processor.process_multi_source(sources)
    
    # Highest priority (priority=1) should win
    assert result.data.loc['2024-01-01', 'rhr'] == 60


def test_process_multi_source_partial_overlap():
    """Test multi-source with partial date overlap."""
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 3)
    
    # Source 1 provides data for Jan 1
    source1_data = {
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
    
    # Source 2 provides data for Jan 2
    source2_data = {
        'records': [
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
    
    sources = [
        {'name': 'source1', 'priority': 1, 'data': source1_data},
        {'name': 'source2', 'priority': 2, 'data': source2_data},
    ]
    
    processor = DataProcessor(start, end)
    result = processor.process_multi_source(sources)
    
    # Both dates should have data
    assert result.data.loc['2024-01-01', 'steps'] == 10000
    assert result.data.loc['2024-01-02', 'steps'] == 12000
    # Jan 3 should be NaN
    assert pd.isna(result.data.loc['2024-01-03', 'steps'])
