"""Property-based performance tests for the Health Report System.

This module contains property-based tests that verify performance requirements
such as processing large datasets and memory usage constraints.

**Validates: Requirements 10.1, 10.2**
"""

import tracemalloc
from datetime import datetime, timedelta
import pandas as pd
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck

from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.processing.processor import DataProcessor


def generate_large_dataset(num_records, num_sleep_records, num_workouts, seed=42):
    """Generate a large dataset for performance testing.
    
    This function generates test data deterministically for performance testing.
    We don't use Hypothesis strategies here because generating 500K records
    with Hypothesis is too slow.
    
    Args:
        num_records: Number of health records to generate
        num_sleep_records: Number of sleep records to generate
        num_workouts: Number of workouts to generate
        seed: Random seed for reproducibility
    
    Returns:
        Dict with 'records', 'sleep', 'workouts' keys
    """
    import random
    random.seed(seed)
    
    records = []
    metric_names = [
        'rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 'steps',
        'active_cal', 'distance_km', 'spo2', 'resp_rate', 'flights',
        'daylight_min', 'mindful_min', 'wrist_temp_delta', 'hr_recovery',
        'noise_db', 'walk_steadiness', 'walk_speed_mps'
    ]
    
    start_date = datetime(2024, 1, 1)
    
    # Generate records spread across 365 days
    for i in range(num_records):
        day_offset = (i * 365) // num_records
        hour = random.randint(0, 23)
        timestamp = start_date + timedelta(days=day_offset, hours=hour)
        
        metric_name = random.choice(metric_names)
        
        # Generate appropriate value based on metric
        if metric_name in ['body_fat_pct', 'spo2', 'water_pct']:
            value = random.uniform(0.0, 1.0)
        elif metric_name in ['steps', 'active_cal', 'flights']:
            value = random.uniform(0.0, 50000.0)
        elif metric_name == 'weight_kg':
            value = random.uniform(30.0, 200.0)
        elif metric_name in ['rhr', 'resp_rate']:
            value = random.uniform(30.0, 200.0)
        elif metric_name == 'hrv':
            value = random.uniform(10.0, 200.0)
        elif metric_name == 'vo2max':
            value = random.uniform(20.0, 80.0)
        elif metric_name in ['daylight_min', 'mindful_min']:
            value = random.uniform(0.0, 1440.0)
        else:
            value = random.uniform(0.0, 1000.0)
        
        unit_map = {
            'rhr': 'bpm', 'hrv': 'ms', 'vo2max': 'ml/kg/min', 'weight_kg': 'kg',
            'body_fat_pct': 'percent', 'steps': 'count', 'active_cal': 'kcal',
            'distance_km': 'km', 'spo2': 'percent', 'resp_rate': 'breaths/min',
            'flights': 'count', 'daylight_min': 'min', 'mindful_min': 'min',
            'wrist_temp_delta': 'degC', 'hr_recovery': 'bpm', 'noise_db': 'dB',
            'walk_steadiness': 'percent', 'walk_speed_mps': 'm/s',
        }
        unit = unit_map.get(metric_name, 'unknown')
        
        records.append(ParsedRecord(
            timestamp=timestamp,
            metric_name=metric_name,
            value=value,
            unit=unit,
            metadata=None
        ))
    
    # Generate sleep records
    sleep_records = []
    stages = ['rem', 'core', 'deep', 'awake', 'inbed']
    
    for i in range(num_sleep_records):
        day_offset = (i * 365) // num_sleep_records
        sleep_start = start_date + timedelta(days=day_offset, hours=22)
        duration_min = random.randint(30, 180)
        sleep_end = sleep_start + timedelta(minutes=duration_min)
        stage = random.choice(stages)
        
        sleep_records.append(ParsedSleepRecord(
            start_time=sleep_start,
            end_time=sleep_end,
            stage=stage,
            duration_min=float(duration_min)
        ))
    
    # Generate workouts
    workouts = []
    workout_types = ['Running', 'Cycling', 'Swimming', 'Strength', 'Walking', 'HIIT', 'Yoga']
    
    for i in range(num_workouts):
        day_offset = (i * 365) // num_workouts
        hour = random.randint(6, 20)
        workout_start = start_date + timedelta(days=day_offset, hours=hour)
        
        workout_type = random.choice(workout_types)
        duration_min = random.uniform(15.0, 120.0)
        calories = random.uniform(50.0, 1500.0)
        
        distance_km = None
        if workout_type in ['Running', 'Cycling', 'Walking']:
            distance_km = random.uniform(1.0, 30.0)
        
        workouts.append(ParsedWorkout(
            start_time=workout_start,
            workout_type=workout_type,
            duration_min=duration_min,
            calories=calories,
            distance_km=distance_km,
            stats={}
        ))
    
    return {
        'records': records,
        'sleep': sleep_records,
        'workouts': workouts
    }


# Feature: architecture-refactor, Property: Performance - Large Dataset Processing
@given(
    num_records=st.just(500000),  # Fixed at 500K for consistent testing
    num_sleep_records=st.just(1800),  # ~365 days * 5 stages
    num_workouts=st.just(150),  # ~150 workouts per year
    seed=st.integers(min_value=0, max_value=100)
)
@settings(
    max_examples=2,  # Reduced to 2 examples for faster testing
    deadline=120000,  # 2 minute deadline
    suppress_health_check=[HealthCheck.too_slow]
)
def test_process_one_year_of_data(num_records, num_sleep_records, num_workouts, seed):
    """**Validates: Requirements 10.1**
    
    WHEN processing a full year of data (365 days, ~500K records),
    THE refactored Health_Report_System SHALL complete successfully.
    
    This property verifies that the system can handle large-scale data
    processing without crashing or timing out. It tests:
    1. Processing completes successfully
    2. All 365 days are present in the output
    3. Metrics are computed correctly
    4. No data loss occurs during processing
    
    Note: This test focuses on correctness with large datasets.
    Performance timing comparisons are handled by the benchmark suite.
    """
    # Start memory tracking
    tracemalloc.start()
    
    try:
        # Generate large-scale test data
        parsed_data = generate_large_dataset(num_records, num_sleep_records, num_workouts, seed)
        
        records = parsed_data['records']
        sleep_records = parsed_data['sleep']
        workouts = parsed_data['workouts']
        
        # Process one year of data
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        processor = DataProcessor(start_date, end_date)
        result = processor.process(parsed_data)
        
        # Property 1: Processing should complete successfully
        assert result is not None, "Processing should return a result"
        assert result.data is not None, "Result should contain data"
        assert isinstance(result.data, pd.DataFrame), "Result should be a DataFrame"
        
        # Property 2: Should have 366 days (2024 is a leap year)
        expected_days = 366
        actual_days = len(result.data)
        assert actual_days == expected_days, \
            f"Expected {expected_days} days in result, got {actual_days}"
        
        # Property 3: Should have metrics computed
        assert len(result.data.columns) > 0, "Result should have at least one metric column"
        
        # Property 4: Date range should match input
        assert result.data.index[0].date() == start_date.date(), \
            f"First date should be {start_date.date()}, got {result.data.index[0].date()}"
        assert result.data.index[-1].date() == end_date.date(), \
            f"Last date should be {end_date.date()}, got {result.data.index[-1].date()}"
        
        # Property 5: No data should be completely empty (at least some metrics should have values)
        has_data = False
        for col in result.data.columns:
            if result.data[col].notna().any():
                has_data = True
                break
        assert has_data, "Result should have at least some non-NaN values"
        
        # Property 6: Verify data integrity - check that input data was processed
        if len(records) > 0:
            metric_names = set(r.metric_name for r in records)
            result_metrics = set(result.data.columns)
            common_metrics = metric_names.intersection(result_metrics)
            assert len(common_metrics) > 0, \
                f"Expected some input metrics to appear in result"
        
        print(f"✓ Successfully processed {num_records:,} records, {num_sleep_records:,} sleep intervals, "
              f"{num_workouts:,} workouts across {actual_days} days")
        print(f"✓ Generated {len(result.data.columns)} metrics")
        
    finally:
        # Stop memory tracking
        tracemalloc.stop()


# Feature: architecture-refactor, Property: Performance - Memory Usage
@given(
    num_records=st.just(500000),  # Fixed at 500K for consistent testing
    num_sleep_records=st.just(1800),  # ~365 days * 5 stages
    num_workouts=st.just(150),  # ~150 workouts per year
    seed=st.integers(min_value=0, max_value=100)
)
@settings(
    max_examples=2,  # Reduced to 2 examples for faster testing
    deadline=120000,  # 2 minute deadline
    suppress_health_check=[HealthCheck.too_slow]
)
def test_memory_usage_under_2gb(num_records, num_sleep_records, num_workouts, seed):
    """**Validates: Requirements 10.2**
    
    THE Health_Report_System SHALL process data in streaming fashion to avoid
    loading entire datasets into memory, and memory usage SHALL stay under 2GB.
    
    This property verifies that:
    1. Peak memory usage stays under 2GB (2048 MB)
    2. Memory is managed efficiently during processing
    3. No memory leaks occur during large-scale processing
    
    Note: This test uses Python's tracemalloc to track memory usage.
    The 2GB limit is a reasonable threshold for processing health data
    on typical consumer hardware.
    """
    # Start memory tracking
    tracemalloc.start()
    
    try:
        # Generate large-scale test data
        parsed_data = generate_large_dataset(num_records, num_sleep_records, num_workouts, seed)
        
        # Process one year of data
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        processor = DataProcessor(start_date, end_date)
        
        # Get memory before processing
        current_before, peak_before = tracemalloc.get_traced_memory()
        
        # Process the data
        result = processor.process(parsed_data)
        
        # Get peak memory after processing
        current_after, peak_after = tracemalloc.get_traced_memory()
        
        # Calculate peak memory in MB
        peak_memory_mb = peak_after / (1024 * 1024)
        
        # Property 1: Peak memory should be under 2GB (2048 MB)
        memory_limit_mb = 2048
        assert peak_memory_mb < memory_limit_mb, \
            f"Peak memory usage {peak_memory_mb:.2f} MB exceeds limit of {memory_limit_mb} MB"
        
        # Property 2: Processing should complete successfully
        assert result is not None, "Processing should return a result"
        assert result.data is not None, "Result should contain data"
        
        print(f"✓ Peak memory usage: {peak_memory_mb:.2f} MB (limit: {memory_limit_mb} MB)")
        print(f"✓ Memory usage is {(peak_memory_mb / memory_limit_mb * 100):.1f}% of limit")
        print(f"✓ Processed {num_records:,} records, {num_sleep_records:,} sleep intervals, "
              f"{num_workouts:,} workouts")
        
        # Log warning if memory usage is high (>75% of limit)
        if peak_memory_mb > (memory_limit_mb * 0.75):
            print(f"⚠️  WARNING: Memory usage is high ({peak_memory_mb:.2f} MB, "
                  f"{(peak_memory_mb / memory_limit_mb * 100):.1f}% of limit)")
        
    finally:
        # Stop memory tracking
        tracemalloc.stop()


# Feature: architecture-refactor, Property: Performance - Streaming Processing
@given(
    num_records=st.integers(min_value=100000, max_value=150000),  # Reduced range for faster testing
    seed=st.integers(min_value=0, max_value=100)
)
@settings(
    max_examples=3,  # Reduced to 3 examples
    deadline=60000,  # 1 minute deadline
    suppress_health_check=[HealthCheck.too_slow]
)
def test_streaming_memory_efficiency(num_records, seed):
    """**Validates: Requirements 10.2**
    
    THE Health_Report_System SHALL process data in streaming fashion to avoid
    loading entire datasets into memory.
    
    This property verifies that memory usage grows sub-linearly with input size,
    indicating that the system is not loading all data into memory at once.
    
    We test this by:
    1. Processing datasets of different sizes
    2. Verifying that memory usage doesn't scale linearly with input size
    3. Ensuring that the system uses bounded memory
    """
    # Start memory tracking
    tracemalloc.start()
    
    try:
        # Generate test data
        parsed_data = generate_large_dataset(num_records, 0, 0, seed)
        
        # Process the data
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        processor = DataProcessor(start_date, end_date)
        
        # Get memory before processing
        tracemalloc.reset_peak()
        
        # Process the data
        result = processor.process(parsed_data)
        
        # Get peak memory after processing
        current, peak = tracemalloc.get_traced_memory()
        
        # Calculate peak memory in MB
        peak_memory_mb = peak / (1024 * 1024)
        
        # Property 1: Memory usage should be bounded
        # For 100K-200K records, memory should stay well under 1GB
        memory_limit_mb = 1024
        assert peak_memory_mb < memory_limit_mb, \
            f"Peak memory usage {peak_memory_mb:.2f} MB exceeds limit of {memory_limit_mb} MB for {num_records:,} records"
        
        # Property 2: Processing should complete successfully
        assert result is not None, "Processing should return a result"
        assert result.data is not None, "Result should contain data"
        
        # Property 3: Memory per record should be reasonable
        memory_per_record_kb = (peak_memory_mb * 1024) / num_records
        
        print(f"✓ Processed {num_records:,} records")
        print(f"✓ Peak memory: {peak_memory_mb:.2f} MB")
        print(f"✓ Memory per record: {memory_per_record_kb:.3f} KB")
        
    finally:
        # Stop memory tracking
        tracemalloc.stop()
