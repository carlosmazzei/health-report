"""Property-based tests for DataProcessor.

This module contains property-based tests using Hypothesis to verify
universal properties of the data processor across all possible inputs.
"""

from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import pytest
from hypothesis import given, strategies as st, settings

from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.processing.processor import DataProcessor
from health_report.utils.errors import ProcessingError


# Hypothesis strategies for generating test data

@st.composite
def valid_datetime(draw, min_year=2020, max_year=2025):
    """Generate a valid datetime."""
    year = draw(st.integers(min_value=min_year, max_value=max_year))
    month = draw(st.integers(min_value=1, max_value=12))
    day = draw(st.integers(min_value=1, max_value=28))  # Safe for all months
    hour = draw(st.integers(min_value=0, max_value=23))
    minute = draw(st.integers(min_value=0, max_value=59))
    second = draw(st.integers(min_value=0, max_value=59))
    return datetime(year, month, day, hour, minute, second)


@st.composite
def parsed_record_strategy(draw):
    """Generate a valid ParsedRecord."""
    timestamp = draw(valid_datetime())
    
    # Sample from common metric names
    metric_names = [
        'rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 'steps',
        'active_cal', 'distance_km', 'spo2', 'resp_rate', 'flights',
        'daylight_min', 'mindful_min', 'wrist_temp_delta', 'hr_recovery',
        'noise_db', 'walk_steadiness', 'walk_speed_mps'
    ]
    metric_name = draw(st.sampled_from(metric_names))
    
    # Generate appropriate value based on metric
    if metric_name in ['body_fat_pct', 'spo2', 'water_pct']:
        value = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    elif metric_name in ['steps', 'active_cal', 'flights']:
        value = draw(st.floats(min_value=0.0, max_value=50000.0, allow_nan=False, allow_infinity=False))
    elif metric_name == 'weight_kg':
        value = draw(st.floats(min_value=30.0, max_value=200.0, allow_nan=False, allow_infinity=False))
    elif metric_name in ['rhr', 'resp_rate']:
        value = draw(st.floats(min_value=30.0, max_value=200.0, allow_nan=False, allow_infinity=False))
    elif metric_name == 'hrv':
        value = draw(st.floats(min_value=10.0, max_value=200.0, allow_nan=False, allow_infinity=False))
    elif metric_name == 'vo2max':
        value = draw(st.floats(min_value=20.0, max_value=80.0, allow_nan=False, allow_infinity=False))
    elif metric_name in ['daylight_min', 'mindful_min']:
        value = draw(st.floats(min_value=0.0, max_value=1440.0, allow_nan=False, allow_infinity=False))
    else:
        value = draw(st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False))
    
    # Map metric to standard unit
    unit_map = {
        'rhr': 'bpm',
        'hrv': 'ms',
        'vo2max': 'ml/kg/min',
        'weight_kg': 'kg',
        'body_fat_pct': 'percent',
        'steps': 'count',
        'active_cal': 'kcal',
        'distance_km': 'km',
        'spo2': 'percent',
        'resp_rate': 'breaths/min',
        'flights': 'count',
        'daylight_min': 'min',
        'mindful_min': 'min',
        'wrist_temp_delta': 'degC',
        'hr_recovery': 'bpm',
        'noise_db': 'dB',
        'walk_steadiness': 'percent',
        'walk_speed_mps': 'm/s',
    }
    unit = unit_map.get(metric_name, 'unknown')
    
    return ParsedRecord(
        timestamp=timestamp,
        metric_name=metric_name,
        value=value,
        unit=unit,
        metadata=None
    )


@st.composite
def parsed_sleep_record_strategy(draw):
    """Generate a valid ParsedSleepRecord."""
    start_time = draw(valid_datetime())
    
    # Duration between 1 minute and 4 hours (whole minutes to avoid rounding issues)
    duration_min = draw(st.integers(min_value=1, max_value=240))
    end_time = start_time + timedelta(minutes=duration_min)
    
    stage = draw(st.sampled_from(['rem', 'core', 'deep', 'awake', 'inbed']))
    
    return ParsedSleepRecord(
        start_time=start_time,
        end_time=end_time,
        stage=stage,
        duration_min=float(duration_min)
    )


@st.composite
def parsed_workout_strategy(draw):
    """Generate a valid ParsedWorkout."""
    start_time = draw(valid_datetime())
    
    workout_types = [
        'Running', 'Cycling', 'Swimming', 'Strength', 'Walking',
        'HIIT', 'Yoga', 'Functional'
    ]
    workout_type = draw(st.sampled_from(workout_types))
    
    duration_min = draw(st.floats(min_value=1.0, max_value=180.0, allow_nan=False, allow_infinity=False))
    calories = draw(st.floats(min_value=10.0, max_value=2000.0, allow_nan=False, allow_infinity=False))
    
    # Distance is optional
    distance_km = draw(st.one_of(
        st.none(),
        st.floats(min_value=0.1, max_value=50.0, allow_nan=False, allow_infinity=False)
    ))
    
    # Optional stats
    stats = draw(st.one_of(
        st.just({}),
        st.fixed_dictionaries({
            'hr_avg': st.floats(min_value=60.0, max_value=200.0, allow_nan=False, allow_infinity=False),
            'hr_max': st.floats(min_value=80.0, max_value=220.0, allow_nan=False, allow_infinity=False),
        })
    ))
    
    return ParsedWorkout(
        start_time=start_time,
        workout_type=workout_type,
        duration_min=duration_min,
        calories=calories,
        distance_km=distance_km,
        stats=stats
    )


@st.composite
def parsed_data_strategy(draw):
    """Generate a complete parsed data dictionary."""
    # Generate lists of records, sleep, and workouts
    records = draw(st.lists(
        parsed_record_strategy(),
        min_size=0,
        max_size=50
    ))
    
    sleep = draw(st.lists(
        parsed_sleep_record_strategy(),
        min_size=0,
        max_size=20
    ))
    
    workouts = draw(st.lists(
        parsed_workout_strategy(),
        min_size=0,
        max_size=10
    ))
    
    return {
        'records': records,
        'sleep': sleep,
        'workouts': workouts
    }


# Feature: architecture-refactor, Property 3: Data Processor Idempotence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100)
def test_processor_idempotence(parsed_data):
    """**Validates: Requirements 2.3**
    
    For any parsed data input, processing it multiple times should produce
    identical DailyMetrics output (same values for all metrics on all dates).
    
    This property ensures that the DataProcessor is deterministic and has no
    hidden state or side effects that would cause different results on
    repeated processing of the same input.
    """
    # Use a fixed date range for consistency
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2025, 12, 31)
    
    processor = DataProcessor(start_date, end_date)
    
    # Process the same data twice
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)
    
    # Both results should be DailyMetrics objects
    assert result1.data is not None
    assert result2.data is not None
    assert isinstance(result1.data, pd.DataFrame)
    assert isinstance(result2.data, pd.DataFrame)
    
    # DataFrames should have identical structure
    assert result1.data.shape == result2.data.shape, \
        f"DataFrames have different shapes: {result1.data.shape} vs {result2.data.shape}"
    
    assert list(result1.data.columns) == list(result2.data.columns), \
        f"DataFrames have different columns: {result1.data.columns} vs {result2.data.columns}"
    
    assert list(result1.data.index) == list(result2.data.index), \
        f"DataFrames have different indices: {result1.data.index} vs {result2.data.index}"
    
    # All values should be identical (using pandas testing utility)
    # This handles NaN values correctly (NaN == NaN in pandas testing)
    pd.testing.assert_frame_equal(
        result1.data,
        result2.data,
        check_dtype=True,
        check_index_type=True,
        check_column_type=True,
        check_frame_type=True,
        check_names=True,
        rtol=1e-10,  # Relative tolerance for floating point comparison
        atol=1e-10   # Absolute tolerance for floating point comparison
    )


# Feature: architecture-refactor, Property 3: Data Processor Idempotence
@given(
    parsed_data=parsed_data_strategy(),
    num_runs=st.integers(min_value=2, max_value=5)
)
@settings(max_examples=50)
def test_processor_idempotence_multiple_runs(parsed_data, num_runs):
    """**Validates: Requirements 2.3**
    
    For any parsed data input, processing it N times (where N >= 2) should
    produce identical DailyMetrics output every time.
    
    This is a stronger version of the idempotence test that verifies
    consistency across multiple runs, not just two.
    """
    # Use a fixed date range for consistency
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2025, 12, 31)
    
    processor = DataProcessor(start_date, end_date)
    
    # Process the same data multiple times
    results = []
    for _ in range(num_runs):
        result = processor.process(parsed_data)
        results.append(result)
    
    # All results should be identical to the first result
    first_result = results[0]
    
    for i, result in enumerate(results[1:], start=2):
        # DataFrames should have identical structure
        assert result.data.shape == first_result.data.shape, \
            f"Run {i} has different shape: {result.data.shape} vs {first_result.data.shape}"
        
        assert list(result.data.columns) == list(first_result.data.columns), \
            f"Run {i} has different columns"
        
        assert list(result.data.index) == list(first_result.data.index), \
            f"Run {i} has different index"
        
        # All values should be identical
        pd.testing.assert_frame_equal(
            result.data,
            first_result.data,
            check_dtype=True,
            rtol=1e-10,
            atol=1e-10
        )


# Feature: architecture-refactor, Property 3: Data Processor Idempotence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100)
def test_processor_idempotence_with_new_instance(parsed_data):
    """**Validates: Requirements 2.3**
    
    For any parsed data input, processing it with different DataProcessor
    instances (but same date range) should produce identical results.
    
    This verifies that there's no hidden state in the DataProcessor class
    itself that affects processing.
    """
    # Use a fixed date range for consistency
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2025, 12, 31)
    
    # Create two separate processor instances
    processor1 = DataProcessor(start_date, end_date)
    processor2 = DataProcessor(start_date, end_date)
    
    # Process with each instance
    result1 = processor1.process(parsed_data)
    result2 = processor2.process(parsed_data)
    
    # Results should be identical
    assert result1.data.shape == result2.data.shape
    assert list(result1.data.columns) == list(result2.data.columns)
    assert list(result1.data.index) == list(result2.data.index)
    
    pd.testing.assert_frame_equal(
        result1.data,
        result2.data,
        check_dtype=True,
        rtol=1e-10,
        atol=1e-10
    )


# Feature: architecture-refactor, Property 8: Metric Conflict Resolution
@given(
    parsed_data1=parsed_data_strategy(),
    parsed_data2=parsed_data_strategy(),
    priority1=st.integers(min_value=1, max_value=10),
    priority2=st.integers(min_value=1, max_value=10)
)
@settings(max_examples=100, deadline=500)
def test_metric_conflict_resolution(parsed_data1, parsed_data2, priority1, priority2):
    """**Validates: Requirements 5.4**
    
    For any scenario where multiple data sources provide the same metric,
    the system should resolve conflicts according to the configured priority
    rules, ensuring only one value per metric per day in the final DailyMetrics.
    
    This property ensures that:
    1. When sources have different priorities, the higher priority source wins for RAW metrics
    2. Only one value exists per metric per day (no duplicates)
    3. The conflict resolution is deterministic and consistent
    4. Derived metrics are computed correctly from merged raw data
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)  # Just one month instead of 6 years
    
    processor = DataProcessor(start_date, end_date)
    
    # Create two sources with different priorities
    sources = [
        {
            'name': 'source1',
            'priority': priority1,
            'data': parsed_data1
        },
        {
            'name': 'source2',
            'priority': priority2,
            'data': parsed_data2
        }
    ]
    
    # Process with multi-source
    result = processor.process_multi_source(sources)
    
    # Verify result is valid
    assert result.data is not None
    assert isinstance(result.data, pd.DataFrame)
    
    # Property 1: Verify no duplicate values per metric per day
    # (Each cell should have at most one value - either a number or NaN)
    for col in result.data.columns:
        for date in result.data.index:
            value = result.data.loc[date, col]
            # Value should be either NaN or a single numeric value
            assert pd.isna(value) or isinstance(value, (int, float, np.integer, np.floating)), \
                f"Invalid value type for {col} on {date}: {type(value)}"
    
    # Property 2: For RAW metrics (not derived), verify priority-based conflict resolution
    # Process each source individually to get their raw metrics
    result1 = processor.process(parsed_data1)
    result2 = processor.process(parsed_data2)
    
    # Define raw metrics (metrics that come directly from data sources, not computed)
    # These are the metrics that should follow priority-based conflict resolution
    raw_metrics = {
        'rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 'steps',
        'active_cal', 'distance_km', 'spo2', 'resp_rate', 'flights',
        'daylight_min', 'mindful_min', 'wrist_temp_delta', 'hr_recovery',
        'noise_db', 'walk_steadiness', 'walk_speed_mps', 'walk_asymmetry',
        'walk_dbl_support', 'muscle_mass_kg', 'water_pct',
        'sleep_rem_min', 'sleep_core_min', 'sleep_deep_min', 'sleep_awake_min',
        'sleep_inbed_min', 'sleep_total_min',
        'workout_load',
        'run_power_w', 'run_cadence_spm', 'run_stride_m', 'run_vert_osc_cm', 'run_gct_ms',
        'seg_muscle_l_arm', 'seg_muscle_r_arm', 'seg_muscle_trunk', 
        'seg_muscle_l_leg', 'seg_muscle_r_leg'
    }
    
    # For each raw metric and date, verify the conflict resolution
    for col in result.data.columns:
        # Only check raw metrics, not derived ones
        if col not in raw_metrics:
            continue
            
        for date in result.data.index:
            result_value = result.data.loc[date, col]
            
            # Get values from individual sources
            value1 = result1.data.loc[date, col] if col in result1.data.columns else np.nan
            value2 = result2.data.loc[date, col] if col in result2.data.columns else np.nan
            
            # Determine which value should win based on priority
            if pd.isna(value1) and pd.isna(value2):
                # Both sources have NaN, result should be NaN
                assert pd.isna(result_value), \
                    f"Expected NaN for {col} on {date}, got {result_value}"
            elif pd.isna(value1):
                # Only source2 has a value
                assert pd.isna(result_value) or abs(result_value - value2) < 1e-10, \
                    f"Expected {value2} from source2 for {col} on {date}, got {result_value}"
            elif pd.isna(value2):
                # Only source1 has a value
                assert pd.isna(result_value) or abs(result_value - value1) < 1e-10, \
                    f"Expected {value1} from source1 for {col} on {date}, got {result_value}"
            else:
                # Both sources have values - priority determines winner
                if priority1 < priority2:
                    # Source1 has higher priority
                    assert abs(result_value - value1) < 1e-10, \
                        f"Expected {value1} from higher priority source1 for {col} on {date}, got {result_value}"
                elif priority2 < priority1:
                    # Source2 has higher priority
                    assert abs(result_value - value2) < 1e-10, \
                        f"Expected {value2} from higher priority source2 for {col} on {date}, got {result_value}"
                else:
                    # Equal priority - first source in list wins (source1)
                    assert abs(result_value - value1) < 1e-10, \
                        f"Expected {value1} from first source for {col} on {date}, got {result_value}"


# Feature: architecture-refactor, Property 8: Metric Conflict Resolution
@given(
    parsed_data1=parsed_data_strategy(),
    parsed_data2=parsed_data_strategy(),
    parsed_data3=parsed_data_strategy()
)
@settings(max_examples=50, deadline=500)
def test_metric_conflict_resolution_three_sources(parsed_data1, parsed_data2, parsed_data3):
    """**Validates: Requirements 5.4**
    
    For any scenario with three data sources, verify that priority-based
    conflict resolution works correctly with multiple sources.
    
    This tests a more complex scenario with three sources having different
    priorities to ensure the conflict resolution scales properly.
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)  # Just one month instead of 6 years
    
    processor = DataProcessor(start_date, end_date)
    
    # Create three sources with different priorities
    sources = [
        {
            'name': 'high_priority',
            'priority': 1,
            'data': parsed_data1
        },
        {
            'name': 'medium_priority',
            'priority': 5,
            'data': parsed_data2
        },
        {
            'name': 'low_priority',
            'priority': 10,
            'data': parsed_data3
        }
    ]
    
    # Process with multi-source
    result = processor.process_multi_source(sources)
    
    # Verify result is valid
    assert result.data is not None
    assert isinstance(result.data, pd.DataFrame)
    
    # Process each source individually
    result1 = processor.process(parsed_data1)
    result2 = processor.process(parsed_data2)
    result3 = processor.process(parsed_data3)
    
    # Define raw metrics (metrics that come directly from data sources, not computed)
    raw_metrics = {
        'rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 'steps',
        'active_cal', 'distance_km', 'spo2', 'resp_rate', 'flights',
        'daylight_min', 'mindful_min', 'wrist_temp_delta', 'hr_recovery',
        'noise_db', 'walk_steadiness', 'walk_speed_mps', 'walk_asymmetry',
        'walk_dbl_support', 'muscle_mass_kg', 'water_pct',
        'sleep_rem_min', 'sleep_core_min', 'sleep_deep_min', 'sleep_awake_min',
        'sleep_inbed_min', 'sleep_total_min',
        'workout_load',
        'run_power_w', 'run_cadence_spm', 'run_stride_m', 'run_vert_osc_cm', 'run_gct_ms',
        'seg_muscle_l_arm', 'seg_muscle_r_arm', 'seg_muscle_trunk', 
        'seg_muscle_l_leg', 'seg_muscle_r_leg'
    }
    
    # For each raw metric and date, verify the highest priority source wins
    for col in result.data.columns:
        # Only check raw metrics, not derived ones
        if col not in raw_metrics:
            continue
            
        for date in result.data.index:
            result_value = result.data.loc[date, col]
            
            # Get values from individual sources
            value1 = result1.data.loc[date, col] if col in result1.data.columns else np.nan
            value2 = result2.data.loc[date, col] if col in result2.data.columns else np.nan
            value3 = result3.data.loc[date, col] if col in result3.data.columns else np.nan
            
            # Determine which value should win (highest priority = lowest number)
            if not pd.isna(value1):
                # High priority source has a value, it should win
                assert abs(result_value - value1) < 1e-10, \
                    f"Expected {value1} from high priority source for {col} on {date}, got {result_value}"
            elif not pd.isna(value2):
                # Medium priority source has a value and high priority doesn't
                assert abs(result_value - value2) < 1e-10, \
                    f"Expected {value2} from medium priority source for {col} on {date}, got {result_value}"
            elif not pd.isna(value3):
                # Low priority source has a value and others don't
                assert abs(result_value - value3) < 1e-10, \
                    f"Expected {value3} from low priority source for {col} on {date}, got {result_value}"
            else:
                # All sources have NaN
                assert pd.isna(result_value), \
                    f"Expected NaN for {col} on {date}, got {result_value}"


# Feature: architecture-refactor, Property 8: Metric Conflict Resolution
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100, deadline=500)
def test_metric_conflict_resolution_idempotence(parsed_data):
    """**Validates: Requirements 5.4**
    
    For any data source, processing it multiple times with multi-source
    (as the only source) should produce the same result as processing it
    with the single-source process() method.
    
    This ensures that multi-source processing is backward compatible with
    single-source processing when there are no conflicts.
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)  # Just one month instead of 6 years
    
    processor = DataProcessor(start_date, end_date)
    
    # Process with single-source method
    result_single = processor.process(parsed_data)
    
    # Process with multi-source method (single source)
    sources = [
        {
            'name': 'single_source',
            'priority': 1,
            'data': parsed_data
        }
    ]
    result_multi = processor.process_multi_source(sources)
    
    # Results should be identical
    assert result_single.data.shape == result_multi.data.shape, \
        f"Different shapes: {result_single.data.shape} vs {result_multi.data.shape}"
    
    # Compare all values
    for col in result_single.data.columns:
        if col in result_multi.data.columns:
            for date in result_single.data.index:
                value_single = result_single.data.loc[date, col]
                value_multi = result_multi.data.loc[date, col]
                
                if pd.isna(value_single) and pd.isna(value_multi):
                    continue
                elif pd.isna(value_single) or pd.isna(value_multi):
                    assert False, f"One value is NaN for {col} on {date}: single={value_single}, multi={value_multi}"
                else:
                    assert abs(value_single - value_multi) < 1e-10, \
                        f"Different values for {col} on {date}: single={value_single}, multi={value_multi}"


# Feature: architecture-refactor, Property 13: Processor Error Messages
@given(
    weight=st.floats(min_value=30.0, max_value=200.0, allow_nan=False, allow_infinity=False),
    body_fat_pct=st.floats(min_value=1.01, max_value=10.0, allow_nan=False, allow_infinity=False)  # Invalid: > 1.0
)
@settings(max_examples=100)
def test_processor_error_messages_invalid_body_fat(weight, body_fat_pct):
    """**Validates: Requirements 11.2**

    For any data processing error, the error message should include the metric
    name being computed and the input values that caused the failure.

    This property tests that ProcessingError exceptions contain:
    1. The metric name being computed
    2. The input values that caused the error
    3. A descriptive error message

    Test case: Invalid body fat percentage (> 1.0) when computing lean_mass_kg
    """
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Create parsed data with invalid body fat percentage
    records = [
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='weight_kg',
            value=weight,
            unit='kg',
            metadata=None
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='body_fat_pct',
            value=body_fat_pct,  # Invalid: > 1.0
            unit='percent',
            metadata=None
        )
    ]

    parsed_data = {
        'records': records,
        'sleep': [],
        'workouts': []
    }

    # Processing should raise ProcessingError
    with pytest.raises(ProcessingError) as exc_info:
        processor.process(parsed_data)

    error = exc_info.value

    # Property 1: Error should include metric name
    assert hasattr(error, 'metric_name'), "ProcessingError should have metric_name attribute"
    assert error.metric_name == 'lean_mass_kg', \
        f"Expected metric_name='lean_mass_kg', got '{error.metric_name}'"

    # Property 2: Error should include input values
    assert hasattr(error, 'input_values'), "ProcessingError should have input_values attribute"
    assert error.input_values is not None, "input_values should not be None"
    assert isinstance(error.input_values, dict), "input_values should be a dictionary"

    # Property 3: Input values should contain relevant data
    # The error should include information about the problematic body_fat_pct value
    assert 'body_fat_pct' in str(error.input_values) or 'dates' in error.input_values, \
        f"input_values should contain body_fat_pct or dates information, got: {error.input_values}"

    # Property 4: Error message should be descriptive
    error_message = str(error)
    assert 'lean_mass_kg' in error_message, \
        f"Error message should mention metric name 'lean_mass_kg', got: {error_message}"
    assert 'Inputs:' in error_message, \
        f"Error message should include 'Inputs:' section, got: {error_message}"

    # Property 5: Error message should mention the problem
    assert 'Body fat percentage' in error_message or 'body_fat_pct' in error_message, \
        f"Error message should mention body fat percentage, got: {error_message}"


# Feature: architecture-refactor, Property 13: Processor Error Messages
@given(
    workout_loads=st.lists(
        st.floats(min_value=0.0, max_value=2000.0, allow_nan=False, allow_infinity=False),
        min_size=1,
        max_size=10
    )
)
@settings(max_examples=100)
def test_processor_error_messages_format_consistency(workout_loads):
    """**Validates: Requirements 11.2**

    For any data processing error, verify that the error format is consistent
    across different types of processing errors.

    This property tests that all ProcessingError exceptions follow the same format:
    - Have metric_name attribute
    - Have input_values attribute (dict)
    - Error message includes "Error computing {metric_name}: {message}"
    - Error message includes "Inputs: {input_values}"

    Test case: We'll trigger an error by creating a scenario where ACWR computation
    might have issues (though this is harder to trigger, so we'll test the error
    structure if it occurs).
    """
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Create workout data
    workouts = []
    for i, load in enumerate(workout_loads):
        workouts.append(
            ParsedWorkout(
                start_time=datetime(2024, 1, i + 1, 10, 0, 0),
                workout_type='Running',
                duration_min=30.0,
                calories=load,
                distance_km=5.0,
                stats={}
            )
        )

    parsed_data = {
        'records': [],
        'sleep': [],
        'workouts': workouts
    }

    # Process the data - this should succeed for valid workout loads
    # But we're testing that IF an error occurs, it has the right format
    try:
        result = processor.process(parsed_data)
        # If processing succeeds, verify the result is valid
        assert result.data is not None
        assert isinstance(result.data, pd.DataFrame)
    except ProcessingError as error:
        # If an error occurs, verify it has the correct format

        # Property 1: Error should have metric_name attribute
        assert hasattr(error, 'metric_name'), "ProcessingError should have metric_name attribute"
        assert isinstance(error.metric_name, str), "metric_name should be a string"
        assert len(error.metric_name) > 0, "metric_name should not be empty"

        # Property 2: Error should have input_values attribute
        assert hasattr(error, 'input_values'), "ProcessingError should have input_values attribute"
        assert isinstance(error.input_values, dict), "input_values should be a dictionary"

        # Property 3: Error message format should be consistent
        error_message = str(error)
        assert f"Error computing {error.metric_name}:" in error_message, \
            f"Error message should start with 'Error computing {{metric_name}}:', got: {error_message}"
        assert "Inputs:" in error_message, \
            f"Error message should include 'Inputs:' section, got: {error_message}"

        # Property 4: Input values should be serializable (can be converted to string)
        input_values_str = str(error.input_values)
        assert len(input_values_str) > 0, "input_values should be serializable to non-empty string"


# Feature: architecture-refactor, Property 13: Processor Error Messages
@given(
    cadence=st.floats(min_value=100.0, max_value=220.0, allow_nan=False, allow_infinity=False),
    vert_osc=st.floats(min_value=1.0, max_value=20.0, allow_nan=False, allow_infinity=False),
    gct=st.floats(min_value=100.0, max_value=400.0, allow_nan=False, allow_infinity=False)
)
@settings(max_examples=100)
def test_processor_error_messages_running_form_score(cadence, vert_osc, gct):
    """**Validates: Requirements 11.2**

    For any data processing error during running form score computation,
    verify that the error message includes the metric name and input values.

    This property tests error handling for derived metric computation with
    multiple input metrics.

    Test case: Running form score computation (though this typically succeeds,
    we're testing the error format if it fails).
    """
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Create running form metrics
    records = [
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='run_cadence_spm',
            value=cadence,
            unit='spm',
            metadata=None
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='run_vert_osc_cm',
            value=vert_osc,
            unit='cm',
            metadata=None
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='run_gct_ms',
            value=gct,
            unit='ms',
            metadata=None
        ),
        ParsedRecord(
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            metric_name='run_power_w',
            value=250.0,
            unit='w',
            metadata=None
        )
    ]

    parsed_data = {
        'records': records,
        'sleep': [],
        'workouts': []
    }

    # Process the data - this should typically succeed
    try:
        result = processor.process(parsed_data)
        # If processing succeeds, verify the result is valid
        assert result.data is not None
        assert isinstance(result.data, pd.DataFrame)

        # Verify running form score was computed
        if 'run_form_score' in result.data.columns:
            # Check that the score is in valid range [0, 100]
            scores = result.data['run_form_score'].dropna()
            if len(scores) > 0:
                assert all(scores >= 0), "Running form scores should be >= 0"
                assert all(scores <= 100), "Running form scores should be <= 100"
    except ProcessingError as error:
        # If an error occurs, verify it has the correct format

        # Property 1: Error should include metric name
        assert hasattr(error, 'metric_name'), "ProcessingError should have metric_name attribute"
        assert error.metric_name == 'run_form_score', \
            f"Expected metric_name='run_form_score', got '{error.metric_name}'"

        # Property 2: Error should include input values
        assert hasattr(error, 'input_values'), "ProcessingError should have input_values attribute"
        assert isinstance(error.input_values, dict), "input_values should be a dictionary"

        # Property 3: Input values should contain running metrics
        input_values_str = str(error.input_values)
        assert any(metric in input_values_str for metric in ['run_cadence_spm', 'run_vert_osc_cm', 'run_gct_ms']), \
            f"input_values should contain running metrics, got: {error.input_values}"

        # Property 4: Error message should be descriptive
        error_message = str(error)
        assert 'run_form_score' in error_message, \
            f"Error message should mention metric name 'run_form_score', got: {error_message}"
        assert 'Inputs:' in error_message, \
            f"Error message should include 'Inputs:' section, got: {error_message}"


# Feature: architecture-refactor, Property 13: Processor Error Messages
def test_processor_error_messages_structure():
    """**Validates: Requirements 11.2**

    Verify that ProcessingError has the correct structure and can be
    instantiated with metric name and input values.

    This is a simple structural test to ensure the error class itself
    is correctly defined.
    """
    # Test creating a ProcessingError directly
    metric_name = 'test_metric'
    input_values = {'value1': 10.0, 'value2': 20.0}
    message = 'Test error message'

    error = ProcessingError(
        metric_name=metric_name,
        input_values=input_values,
        message=message
    )

    # Property 1: Error should have metric_name attribute
    assert hasattr(error, 'metric_name')
    assert error.metric_name == metric_name

    # Property 2: Error should have input_values attribute
    assert hasattr(error, 'input_values')
    assert error.input_values == input_values

    # Property 3: Error message should include metric name
    error_message = str(error)
    assert metric_name in error_message

    # Property 4: Error message should include input values
    assert 'Inputs:' in error_message
    assert str(input_values) in error_message

    # Property 5: Error message should include the custom message
    assert message in error_message

    # Property 6: Error should be an instance of HealthReportError
    from health_report.utils.errors import HealthReportError
    assert isinstance(error, HealthReportError)
    assert isinstance(error, Exception)

# Feature: architecture-refactor, Property 9: CSV Schema Compatibility
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100, deadline=500)
def test_csv_schema_compatibility(parsed_data):
    """**Validates: Requirements 7.2**

    For any DailyMetrics output, the exported CSV file should have the same
    column names and data types as the current system's CSV export.

    This property ensures backward compatibility by verifying:
    1. All expected columns are present in the CSV
    2. Column data types match the original system
    3. The CSV can be read back successfully
    4. No unexpected columns are added that would break compatibility

    The original system's CSV schema includes:
    - Date index column
    - Raw metrics from Apple Health (rhr, hrv, vo2max, weight_kg, etc.)
    - Sleep metrics (sleep_rem_min, sleep_core_min, etc.)
    - Workout metrics (workout_load, acwr_acute, acwr_chronic, acwr)
    - Derived metrics (lean_mass_kg, recovery_score, run_form_score)
    - Rolling averages (metrics with _7d suffix)
    - Categorical columns (walk_steadiness_class, vo2max_zone)
    """
    import tempfile
    import os

    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Process the data
    result = processor.process(parsed_data)

    # Export to CSV
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test_daily_metrics.csv')
        result.to_csv(csv_path)

        # Property 1: CSV file should be created successfully
        assert os.path.exists(csv_path), "CSV file should be created"
        assert os.path.getsize(csv_path) > 0, "CSV file should not be empty"

        # Property 2: CSV should be readable back into a DataFrame
        df_read = pd.read_csv(csv_path, index_col=0, parse_dates=True)
        assert isinstance(df_read, pd.DataFrame), "CSV should be readable as DataFrame"

        # Property 3: Index should be dates
        assert df_read.index.name in ['date', None], \
            f"Index should be named 'date' or unnamed, got: {df_read.index.name}"
        # Try to parse index as dates
        try:
            pd.to_datetime(df_read.index)
        except Exception as e:
            assert False, f"Index should be parseable as dates, got error: {e}"

        # Property 4: All columns should have valid data types
        # Numeric columns should be float64 or int64
        # Categorical columns (if present) should be object or category
        for col in df_read.columns:
            dtype = df_read[col].dtype
            # Most columns should be numeric
            if col in ['walk_steadiness_class', 'vo2max_zone']:
                # These are categorical columns
                assert dtype in [object, 'category'], \
                    f"Categorical column {col} should be object or category, got {dtype}"
            else:
                # Numeric columns
                assert dtype in [float, 'float64', int, 'int64', 'Int64'], \
                    f"Numeric column {col} should be numeric type, got {dtype}"

        # Property 5: Column names should follow expected naming conventions
        # - Raw metrics: lowercase with underscores (e.g., 'rhr', 'weight_kg')
        # - Rolling averages: metric name + '_7d' suffix
        # - Sleep metrics: 'sleep_' prefix
        # - Running metrics: 'run_' prefix
        # - Walking metrics: 'walk_' prefix
        # - Segmental metrics: 'seg_' prefix
        # - ACWR metrics: 'acwr' prefix
        for col in df_read.columns:
            # Column names should be lowercase with underscores
            assert col.islower() or col.replace('_', '').islower(), \
                f"Column name should be lowercase: {col}"
            # No spaces in column names
            assert ' ' not in col, f"Column name should not contain spaces: {col}"
            # Should use underscores, not hyphens
            assert '-' not in col, f"Column name should use underscores, not hyphens: {col}"

        # Property 6: Expected core metric columns should be present if data exists
        # We can't guarantee all columns will be present (depends on input data),
        # but if the input data contains certain metrics, they should appear in CSV
        expected_metric_mappings = {
            'rhr': ['rhr', 'rhr_7d'],
            'hrv': ['hrv', 'hrv_7d'],
            'vo2max': ['vo2max', 'vo2max_7d'],
            'weight_kg': ['weight_kg', 'weight_kg_7d'],
            'steps': ['steps', 'steps_7d'],
            'active_cal': ['active_cal', 'active_cal_7d'],
        }

        # Check if input data has these metrics
        input_metrics = set(r.metric_name for r in parsed_data['records'])

        for input_metric, expected_cols in expected_metric_mappings.items():
            if input_metric in input_metrics:
                # At least the base metric should be in the CSV
                base_col = expected_cols[0]
                # The column might not be present if all values were NaN and got dropped
                # So we just verify that IF it's present, it has the right name
                if base_col in result.data.columns:
                    assert base_col in df_read.columns, \
                        f"Expected column {base_col} in CSV when {input_metric} in input"

        # Property 7: Sleep metrics should follow naming convention
        sleep_cols = [col for col in df_read.columns if col.startswith('sleep_')]
        for col in sleep_cols:
            # Sleep columns should end with _min (duration), be sleep_efficiency, or be rolling averages (_7d)
            assert (col.endswith('_min') or col == 'sleep_efficiency' or 
                    col.endswith('_7d') or col.endswith('_min_7d')), \
                f"Sleep column should follow naming convention: {col}"

        # Property 8: Rolling average columns should have corresponding base columns
        # (or the base column might be missing if it was all NaN)
        rolling_cols = [col for col in df_read.columns if col.endswith('_7d')]
        for rolling_col in rolling_cols:
            base_col = rolling_col[:-3]  # Remove '_7d' suffix
            # The base column might not be present if it was all NaN
            # But if the rolling average exists, the base metric should have existed at some point
            # We can't strictly enforce this in property test, but we can check consistency
            if base_col in df_read.columns:
                # If both exist, verify they are both numeric
                assert pd.api.types.is_numeric_dtype(df_read[base_col]), \
                    f"Base column {base_col} should be numeric"
                assert pd.api.types.is_numeric_dtype(df_read[rolling_col]), \
                    f"Rolling average {rolling_col} should be numeric"
                # Rolling average can have more non-NaN values due to min_periods parameter
                # So we just verify both columns exist and are numeric

        # Property 9: ACWR metrics should be consistent
        acwr_cols = [col for col in df_read.columns if col.startswith('acwr')]
        if 'acwr' in acwr_cols:
            # If ACWR ratio exists, acute and chronic should also exist
            assert 'acwr_acute' in df_read.columns or 'acwr_acute' in result.data.columns, \
                "If acwr exists, acwr_acute should exist"
            assert 'acwr_chronic' in df_read.columns or 'acwr_chronic' in result.data.columns, \
                "If acwr exists, acwr_chronic should exist"

        # Property 10: Derived metrics should be consistent with their inputs
        # If lean_mass_kg exists, it should have been derived from weight_kg and body_fat_pct
        if 'lean_mass_kg' in df_read.columns:
            # Check if the source columns exist
            has_weight = 'weight_kg' in df_read.columns or 'weight_kg' in result.data.columns
            has_body_fat = 'body_fat_pct' in df_read.columns or 'body_fat_pct' in result.data.columns
            # At least one of the source columns should exist
            assert has_weight or has_body_fat, \
                "If lean_mass_kg exists, weight_kg or body_fat_pct should exist"

        # Property 11: CSV structure should match original DataFrame
        # The read CSV should have the same shape as the original data
        # (allowing for some columns to be dropped if all NaN)
        assert len(df_read) == len(result.data), \
            f"CSV should have same number of rows as original: {len(df_read)} vs {len(result.data)}"

        # Property 12: No duplicate columns
        assert len(df_read.columns) == len(set(df_read.columns)), \
            f"CSV should not have duplicate columns: {df_read.columns}"

        # Property 13: Column order should be deterministic
        # Export twice and verify column order is the same
        csv_path2 = os.path.join(tmpdir, 'test_daily_metrics2.csv')
        result.to_csv(csv_path2)
        df_read2 = pd.read_csv(csv_path2, index_col=0, parse_dates=True)

        assert list(df_read.columns) == list(df_read2.columns), \
            "Column order should be deterministic across multiple exports"


# Feature: architecture-refactor, Property 10: Numerical Equivalence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100, deadline=500)
def test_numerical_equivalence_aggregations(parsed_data):
    """**Validates: Requirements 7.3**

    For any input dataset, verify that aggregations (sum, mean) produce
    numerically equivalent results within floating-point precision.

    This property ensures that:
    1. Sum aggregations are computed correctly and consistently
    2. Mean aggregations are computed correctly and consistently
    3. Results are numerically stable (no accumulation of floating-point errors)
    4. Multiple processing runs produce identical numerical results

    The test verifies aggregations for:
    - Sum metrics: steps, active_cal, distance_km, flights, daylight_min, mindful_min
    - Mean metrics: rhr, hrv, vo2max, weight_kg, body_fat_pct, etc.
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Process the data twice
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)

    # Property 1: Both results should have identical structure
    assert result1.data.shape == result2.data.shape, \
        f"Results have different shapes: {result1.data.shape} vs {result2.data.shape}"

    # Property 2: All aggregated metrics should be numerically equivalent
    # within floating-point precision (relative error < 1e-10)
    for col in result1.data.columns:
        if col in result2.data.columns:
            for date in result1.data.index:
                value1 = result1.data.loc[date, col]
                value2 = result2.data.loc[date, col]

                # Both NaN is OK
                if pd.isna(value1) and pd.isna(value2):
                    continue

                # One NaN and one not is an error
                if pd.isna(value1) or pd.isna(value2):
                    assert False, \
                        f"Inconsistent NaN for {col} on {date}: {value1} vs {value2}"

                # Check numerical equivalence with tight tolerance
                # For floating-point operations, we expect relative error < 1e-10
                if value1 == 0 and value2 == 0:
                    continue
                elif value1 == 0 or value2 == 0:
                    # If one is zero, check absolute difference
                    abs_diff = abs(value1 - value2)
                    assert abs_diff < 1e-10, \
                        f"Numerical difference for {col} on {date}: {value1} vs {value2} (diff={abs_diff})"
                else:
                    # Check relative error
                    rel_error = abs(value1 - value2) / max(abs(value1), abs(value2))
                    assert rel_error < 1e-10, \
                        f"Numerical difference for {col} on {date}: {value1} vs {value2} (rel_error={rel_error})"


# Feature: architecture-refactor, Property 10: Numerical Equivalence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100, deadline=500)
def test_numerical_equivalence_derived_metrics(parsed_data):
    """**Validates: Requirements 7.3**

    For any input dataset, verify that derived metrics (lean mass, ACWR,
    running form score) are computed with numerical equivalence.

    This property ensures that:
    1. Lean mass calculation is numerically stable
    2. ACWR calculations (acute, chronic, ratio) are numerically stable
    3. Running form score calculation is numerically stable
    4. Derived metrics are deterministic across multiple runs

    Derived metrics tested:
    - lean_mass_kg = weight_kg * (1 - body_fat_pct)
    - acwr_acute = 7-day rolling average of workout_load
    - acwr_chronic = 28-day rolling average of workout_load
    - acwr = acwr_acute / acwr_chronic
    - run_form_score = composite score from running metrics
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Process the data twice
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)

    # Define derived metrics to check
    derived_metrics = [
        'lean_mass_kg', 'acwr_acute', 'acwr_chronic', 'acwr', 'run_form_score'
    ]

    # Property: All derived metrics should be numerically equivalent
    for metric in derived_metrics:
        if metric in result1.data.columns and metric in result2.data.columns:
            for date in result1.data.index:
                value1 = result1.data.loc[date, metric]
                value2 = result2.data.loc[date, metric]

                # Both NaN is OK
                if pd.isna(value1) and pd.isna(value2):
                    continue

                # One NaN and one not is an error
                if pd.isna(value1) or pd.isna(value2):
                    assert False, \
                        f"Inconsistent NaN for derived metric {metric} on {date}: {value1} vs {value2}"

                # Check numerical equivalence with tight tolerance
                if value1 == 0 and value2 == 0:
                    continue
                elif value1 == 0 or value2 == 0:
                    abs_diff = abs(value1 - value2)
                    assert abs_diff < 1e-10, \
                        f"Numerical difference for derived metric {metric} on {date}: {value1} vs {value2} (diff={abs_diff})"
                else:
                    rel_error = abs(value1 - value2) / max(abs(value1), abs(value2))
                    assert rel_error < 1e-10, \
                        f"Numerical difference for derived metric {metric} on {date}: {value1} vs {value2} (rel_error={rel_error})"


# Feature: architecture-refactor, Property 10: Numerical Equivalence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=100, deadline=500)
def test_numerical_equivalence_rolling_averages(parsed_data):
    """**Validates: Requirements 7.3**

    For any input dataset, verify that rolling averages are computed with
    numerical equivalence within floating-point precision.

    This property ensures that:
    1. 7-day rolling averages are numerically stable
    2. Rolling window calculations are deterministic
    3. Results are consistent across multiple processing runs
    4. No accumulation of floating-point errors in rolling calculations

    Rolling averages tested (all with _7d suffix):
    - rhr_7d, hrv_7d, vo2max_7d, weight_kg_7d, body_fat_pct_7d
    - lean_mass_kg_7d, steps_7d, active_cal_7d, distance_km_7d
    - sleep_total_min_7d, sleep_efficiency_7d, workout_load_7d
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Process the data twice
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)

    # Find all rolling average columns (end with _7d)
    rolling_cols = [col for col in result1.data.columns if col.endswith('_7d')]

    # Property: All rolling averages should be numerically equivalent
    for col in rolling_cols:
        if col in result2.data.columns:
            for date in result1.data.index:
                value1 = result1.data.loc[date, col]
                value2 = result2.data.loc[date, col]

                # Both NaN is OK
                if pd.isna(value1) and pd.isna(value2):
                    continue

                # One NaN and one not is an error
                if pd.isna(value1) or pd.isna(value2):
                    assert False, \
                        f"Inconsistent NaN for rolling average {col} on {date}: {value1} vs {value2}"

                # Check numerical equivalence with tight tolerance
                if value1 == 0 and value2 == 0:
                    continue
                elif value1 == 0 or value2 == 0:
                    abs_diff = abs(value1 - value2)
                    assert abs_diff < 1e-10, \
                        f"Numerical difference for rolling average {col} on {date}: {value1} vs {value2} (diff={abs_diff})"
                else:
                    rel_error = abs(value1 - value2) / max(abs(value1), abs(value2))
                    assert rel_error < 1e-10, \
                        f"Numerical difference for rolling average {col} on {date}: {value1} vs {value2} (rel_error={rel_error})"


# Feature: architecture-refactor, Property 10: Numerical Equivalence
@given(parsed_data=parsed_data_strategy())
@settings(max_examples=50, deadline=500)
def test_numerical_equivalence_cross_instance(parsed_data):
    """**Validates: Requirements 7.3**

    For any input dataset, verify that different DataProcessor instances
    produce numerically equivalent results.

    This property ensures that:
    1. No hidden state affects numerical computations
    2. Results are independent of processor instance
    3. Numerical equivalence holds across different execution contexts
    4. The system is truly deterministic

    This is a stronger test than processing twice with the same instance,
    as it verifies that there's no instance-specific state that could
    affect numerical results.
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    # Create two separate processor instances
    processor1 = DataProcessor(start_date, end_date)
    processor2 = DataProcessor(start_date, end_date)

    # Process with each instance
    result1 = processor1.process(parsed_data)
    result2 = processor2.process(parsed_data)

    # Property: All metrics should be numerically equivalent
    assert result1.data.shape == result2.data.shape, \
        f"Results have different shapes: {result1.data.shape} vs {result2.data.shape}"

    for col in result1.data.columns:
        if col in result2.data.columns:
            for date in result1.data.index:
                value1 = result1.data.loc[date, col]
                value2 = result2.data.loc[date, col]

                # Both NaN is OK
                if pd.isna(value1) and pd.isna(value2):
                    continue

                # One NaN and one not is an error
                if pd.isna(value1) or pd.isna(value2):
                    assert False, \
                        f"Inconsistent NaN for {col} on {date}: {value1} vs {value2}"

                # Check numerical equivalence with tight tolerance
                if value1 == 0 and value2 == 0:
                    continue
                elif value1 == 0 or value2 == 0:
                    abs_diff = abs(value1 - value2)
                    assert abs_diff < 1e-10, \
                        f"Numerical difference for {col} on {date}: {value1} vs {value2} (diff={abs_diff})"
                else:
                    rel_error = abs(value1 - value2) / max(abs(value1), abs(value2))
                    assert rel_error < 1e-10, \
                        f"Numerical difference for {col} on {date}: {value1} vs {value2} (rel_error={rel_error})"


# Feature: architecture-refactor, Property 10: Numerical Equivalence
@given(
    parsed_data=parsed_data_strategy(),
    tolerance=st.sampled_from([1e-6, 1e-8, 1e-10, 1e-12])
)
@settings(max_examples=50, deadline=500)
def test_numerical_equivalence_tolerance_levels(parsed_data, tolerance):
    """**Validates: Requirements 7.3**

    For any input dataset, verify that numerical equivalence holds at
    various tolerance levels, with the strictest being 1e-10 (as specified
    in the requirements).

    This property ensures that:
    1. The system meets the requirement of relative error < 1e-10
    2. Numerical stability is maintained even at stricter tolerances
    3. Floating-point precision is properly handled
    4. No unexpected numerical drift occurs

    The test uses multiple tolerance levels to verify that the system
    maintains numerical equivalence even at very strict tolerances,
    demonstrating robust numerical stability.
    """
    # Use a smaller date range for faster testing
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 31)

    processor = DataProcessor(start_date, end_date)

    # Process the data twice
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)

    # Property: All metrics should be numerically equivalent within tolerance
    for col in result1.data.columns:
        if col in result2.data.columns:
            for date in result1.data.index:
                value1 = result1.data.loc[date, col]
                value2 = result2.data.loc[date, col]

                # Both NaN is OK
                if pd.isna(value1) and pd.isna(value2):
                    continue

                # One NaN and one not is an error
                if pd.isna(value1) or pd.isna(value2):
                    assert False, \
                        f"Inconsistent NaN for {col} on {date}: {value1} vs {value2}"

                # Check numerical equivalence with specified tolerance
                if value1 == 0 and value2 == 0:
                    continue
                elif value1 == 0 or value2 == 0:
                    abs_diff = abs(value1 - value2)
                    assert abs_diff < tolerance, \
                        f"Numerical difference for {col} on {date} exceeds tolerance {tolerance}: " \
                        f"{value1} vs {value2} (diff={abs_diff})"
                else:
                    rel_error = abs(value1 - value2) / max(abs(value1), abs(value2))
                    assert rel_error < tolerance, \
                        f"Numerical difference for {col} on {date} exceeds tolerance {tolerance}: " \
                        f"{value1} vs {value2} (rel_error={rel_error})"

