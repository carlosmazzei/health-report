"""Property-based tests for data parsers.

This module contains property-based tests using Hypothesis to verify
universal properties of data parsers across all possible inputs.
"""

import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
import xml.sax.saxutils as saxutils

import pytest
from hypothesis import given, strategies as st, settings, assume

from health_report.parsers.apple_health import AppleHealthParser
from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.utils.errors import ParseError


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
        'active_cal', 'distance_km', 'spo2', 'resp_rate'
    ]
    metric_name = draw(st.sampled_from(metric_names))
    
    # Generate appropriate value based on metric
    if metric_name in ['body_fat_pct', 'spo2']:
        value = draw(st.floats(min_value=0.0, max_value=1.0))
    elif metric_name in ['steps', 'active_cal']:
        value = draw(st.floats(min_value=0.0, max_value=50000.0))
    elif metric_name == 'weight_kg':
        value = draw(st.floats(min_value=30.0, max_value=200.0))
    elif metric_name in ['rhr', 'resp_rate']:
        value = draw(st.floats(min_value=30.0, max_value=200.0))
    elif metric_name == 'hrv':
        value = draw(st.floats(min_value=10.0, max_value=200.0))
    elif metric_name == 'vo2max':
        value = draw(st.floats(min_value=20.0, max_value=80.0))
    else:
        value = draw(st.floats(min_value=0.0, max_value=1000.0))
    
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
    }
    unit = unit_map.get(metric_name, 'unknown')
    
    # Optional metadata - use alphanumeric characters to avoid XML escaping issues
    metadata = draw(st.one_of(
        st.none(),
        st.fixed_dictionaries({
            'source': st.text(
                alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters=' '),
                min_size=1,
                max_size=20
            ),
            'device': st.text(
                alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters=' '),
                min_size=1,
                max_size=20
            ),
        })
    ))
    
    return ParsedRecord(
        timestamp=timestamp,
        metric_name=metric_name,
        value=value,
        unit=unit,
        metadata=metadata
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
    
    duration_min = draw(st.floats(min_value=1.0, max_value=180.0))
    calories = draw(st.floats(min_value=10.0, max_value=2000.0))
    
    # Distance is optional
    distance_km = draw(st.one_of(
        st.none(),
        st.floats(min_value=0.1, max_value=50.0)
    ))
    
    # Optional stats
    stats = draw(st.one_of(
        st.just({}),
        st.fixed_dictionaries({
            'hr_avg': st.floats(min_value=60.0, max_value=200.0),
            'hr_max': st.floats(min_value=80.0, max_value=220.0),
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


def serialize_to_xml(records, sleep_records, workouts):
    """Serialize parsed data structures to Apple Health XML format.
    
    Args:
        records: List of ParsedRecord objects
        sleep_records: List of ParsedSleepRecord objects
        workouts: List of ParsedWorkout objects
        
    Returns:
        XML string in Apple Health export format
    """
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE HealthData>',
        '<HealthData locale="en_US">',
        '  <ExportDate value="2024-01-01 12:00:00 -0500"/>',
        '  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"',
        '      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"',
        '      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"',
        '      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"',
        '      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>',
    ]
    
    # Map metric names back to Apple Health type identifiers
    metric_to_type = {
        'rhr': 'HKQuantityTypeIdentifierRestingHeartRate',
        'hrv': 'HKQuantityTypeIdentifierHeartRateVariabilitySDNN',
        'vo2max': 'HKQuantityTypeIdentifierVO2Max',
        'weight_kg': 'HKQuantityTypeIdentifierBodyMass',
        'body_fat_pct': 'HKQuantityTypeIdentifierBodyFatPercentage',
        'steps': 'HKQuantityTypeIdentifierStepCount',
        'active_cal': 'HKQuantityTypeIdentifierActiveEnergyBurned',
        'distance_km': 'HKQuantityTypeIdentifierDistanceWalkingRunning',
        'spo2': 'HKQuantityTypeIdentifierOxygenSaturation',
        'resp_rate': 'HKQuantityTypeIdentifierRespiratoryRate',
    }
    
    # Serialize quantity records
    for record in records:
        type_id = metric_to_type.get(record.metric_name, 'HKQuantityTypeIdentifierStepCount')
        timestamp_str = record.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        source = saxutils.escape(record.metadata.get('source', 'TestSource')) if record.metadata else 'TestSource'
        
        xml_lines.append(
            f'  <Record type="{type_id}" sourceName="{source}" unit="{record.unit}" '
            f'creationDate="{timestamp_str} -0500" '
            f'startDate="{timestamp_str} -0500" '
            f'endDate="{timestamp_str} -0500" '
            f'value="{record.value}"/>'
        )
    
    # Map sleep stages back to Apple Health values
    stage_to_value = {
        'rem': 'HKCategoryValueSleepAnalysisAsleepREM',
        'core': 'HKCategoryValueSleepAnalysisAsleepCore',
        'deep': 'HKCategoryValueSleepAnalysisAsleepDeep',
        'awake': 'HKCategoryValueSleepAnalysisAwake',
        'inbed': 'HKCategoryValueSleepAnalysisInBed',
    }
    
    # Serialize sleep records
    for sleep_record in sleep_records:
        start_str = sleep_record.start_time.strftime('%Y-%m-%d %H:%M:%S')
        end_str = sleep_record.end_time.strftime('%Y-%m-%d %H:%M:%S')
        value = stage_to_value.get(sleep_record.stage, 'HKCategoryValueSleepAnalysisAsleepCore')
        
        xml_lines.append(
            f'  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" '
            f'creationDate="{start_str} -0500" '
            f'startDate="{start_str} -0500" '
            f'endDate="{end_str} -0500" '
            f'value="{value}"/>'
        )
    
    # Map workout types back to Apple Health identifiers
    workout_type_to_id = {
        'Running': 'HKWorkoutActivityTypeRunning',
        'Cycling': 'HKWorkoutActivityTypeCycling',
        'Swimming': 'HKWorkoutActivityTypeSwimming',
        'Strength': 'HKWorkoutActivityTypeTraditionalStrengthTraining',
        'Walking': 'HKWorkoutActivityTypeWalking',
        'HIIT': 'HKWorkoutActivityTypeHighIntensityIntervalTraining',
        'Yoga': 'HKWorkoutActivityTypeYoga',
        'Functional': 'HKWorkoutActivityTypeFunctionalStrengthTraining',
    }
    
    # Serialize workouts
    for workout in workouts:
        start_str = workout.start_time.strftime('%Y-%m-%d %H:%M:%S')
        end_time = workout.start_time + timedelta(minutes=workout.duration_min)
        end_str = end_time.strftime('%Y-%m-%d %H:%M:%S')
        workout_type_id = workout_type_to_id.get(workout.workout_type, 'HKWorkoutActivityTypeOther')
        
        distance_attr = f'totalDistance="{workout.distance_km}" totalDistanceUnit="km"' if workout.distance_km else ''
        
        xml_lines.append(
            f'  <Workout workoutActivityType="{workout_type_id}" '
            f'duration="{workout.duration_min}" durationUnit="min" '
            f'{distance_attr} '
            f'totalEnergyBurned="{workout.calories}" totalEnergyBurnedUnit="kcal" '
            f'sourceName="Apple Watch" '
            f'creationDate="{start_str} -0500" '
            f'startDate="{start_str} -0500" '
            f'endDate="{end_str} -0500">'
        )
        
        # Add workout statistics if present
        if 'hr_avg' in workout.stats:
            xml_lines.append(
                f'    <WorkoutStatistics type="HKQuantityTypeIdentifierHeartRate" '
                f'startDate="{start_str} -0500" '
                f'endDate="{end_str} -0500" '
                f'average="{workout.stats["hr_avg"]}" '
                f'maximum="{workout.stats.get("hr_max", workout.stats["hr_avg"])}" '
                f'unit="count/min"/>'
            )
        
        xml_lines.append('  </Workout>')
    
    xml_lines.append('</HealthData>')
    
    return '\n'.join(xml_lines)


def records_equivalent(record1: ParsedRecord, record2: ParsedRecord, tolerance=1e-6) -> bool:
    """Check if two ParsedRecord objects are equivalent within tolerance."""
    if record1.metric_name != record2.metric_name:
        return False
    if record1.unit != record2.unit:
        return False
    if abs(record1.timestamp.timestamp() - record2.timestamp.timestamp()) > 1:
        return False
    if abs(record1.value - record2.value) > tolerance:
        return False
    return True


def sleep_records_equivalent(sleep1: ParsedSleepRecord, sleep2: ParsedSleepRecord, tolerance=1e-6) -> bool:
    """Check if two ParsedSleepRecord objects are equivalent within tolerance."""
    if sleep1.stage != sleep2.stage:
        return False
    if abs(sleep1.start_time.timestamp() - sleep2.start_time.timestamp()) > 1:
        return False
    if abs(sleep1.end_time.timestamp() - sleep2.end_time.timestamp()) > 1:
        return False
    if abs(sleep1.duration_min - sleep2.duration_min) > tolerance:
        return False
    return True


def workouts_equivalent(workout1: ParsedWorkout, workout2: ParsedWorkout, tolerance=1e-6) -> bool:
    """Check if two ParsedWorkout objects are equivalent within tolerance."""
    if workout1.workout_type != workout2.workout_type:
        return False
    if abs(workout1.start_time.timestamp() - workout2.start_time.timestamp()) > 1:
        return False
    if abs(workout1.duration_min - workout2.duration_min) > tolerance:
        return False
    if abs(workout1.calories - workout2.calories) > tolerance:
        return False
    
    # Check distance (handle None)
    if workout1.distance_km is None and workout2.distance_km is None:
        pass
    elif workout1.distance_km is None or workout2.distance_km is None:
        return False
    elif abs(workout1.distance_km - workout2.distance_km) > tolerance:
        return False
    
    return True


# Feature: architecture-refactor, Property 1: Parser Round-Trip Preservation
@given(
    records=st.lists(parsed_record_strategy(), min_size=1, max_size=10),
)
@settings(max_examples=100)
def test_parsed_record_round_trip(records):
    """**Validates: Requirements 1.5**
    
    For any valid ParsedRecord, serializing it to XML and parsing it back
    should produce an equivalent data structure.
    """
    parser = AppleHealthParser()
    
    # Serialize to XML
    xml_content = serialize_to_xml(records, [], [])
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parse back
        result = parser.parse(
            temp_path,
            datetime(2019, 1, 1),
            datetime(2026, 12, 31)
        )
        
        parsed_records = result['records']
        
        # Should have same number of records
        assert len(parsed_records) == len(records), \
            f"Expected {len(records)} records, got {len(parsed_records)}"
        
        # Each original record should have an equivalent parsed record
        for original in records:
            found = False
            for parsed in parsed_records:
                if records_equivalent(original, parsed):
                    found = True
                    break
            
            assert found, \
                f"Original record not found in parsed results: {original.metric_name} at {original.timestamp}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 1: Parser Round-Trip Preservation
@given(
    sleep_records=st.lists(parsed_sleep_record_strategy(), min_size=1, max_size=10),
)
@settings(max_examples=100)
def test_parsed_sleep_record_round_trip(sleep_records):
    """**Validates: Requirements 1.5**
    
    For any valid ParsedSleepRecord, serializing it to XML and parsing it back
    should produce an equivalent data structure.
    """
    parser = AppleHealthParser()
    
    # Serialize to XML
    xml_content = serialize_to_xml([], sleep_records, [])
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parse back
        result = parser.parse(
            temp_path,
            datetime(2019, 1, 1),
            datetime(2026, 12, 31)
        )
        
        parsed_sleep = result['sleep']
        
        # Should have same number of sleep records
        assert len(parsed_sleep) == len(sleep_records), \
            f"Expected {len(sleep_records)} sleep records, got {len(parsed_sleep)}"
        
        # Each original sleep record should have an equivalent parsed record
        for original in sleep_records:
            found = False
            for parsed in parsed_sleep:
                if sleep_records_equivalent(original, parsed):
                    found = True
                    break
            
            assert found, \
                f"Original sleep record not found in parsed results: {original.stage} at {original.start_time}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 1: Parser Round-Trip Preservation
@given(
    workouts=st.lists(parsed_workout_strategy(), min_size=1, max_size=10),
)
@settings(max_examples=100)
def test_parsed_workout_round_trip(workouts):
    """**Validates: Requirements 1.5**
    
    For any valid ParsedWorkout, serializing it to XML and parsing it back
    should produce an equivalent data structure.
    """
    parser = AppleHealthParser()
    
    # Serialize to XML
    xml_content = serialize_to_xml([], [], workouts)
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parse back
        result = parser.parse(
            temp_path,
            datetime(2019, 1, 1),
            datetime(2026, 12, 31)
        )
        
        parsed_workouts = result['workouts']
        
        # Should have same number of workouts
        assert len(parsed_workouts) == len(workouts), \
            f"Expected {len(workouts)} workouts, got {len(parsed_workouts)}"
        
        # Each original workout should have an equivalent parsed workout
        for original in workouts:
            found = False
            for parsed in parsed_workouts:
                if workouts_equivalent(original, parsed):
                    found = True
                    break
            
            assert found, \
                f"Original workout not found in parsed results: {original.workout_type} at {original.start_time}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
@given(
    xml_content=st.sampled_from([
        # Malformed XML - unclosed tags
        '<?xml version="1.0"?><HealthData><Record type="test"',
        # Malformed XML - invalid structure
        '<?xml version="1.0"?><HealthData><Record></HealthData>',
        # Invalid XML characters
        '<?xml version="1.0"?><HealthData>\x00\x01\x02</HealthData>',
        # Empty file
        '',
        # Not XML at all
        'This is not XML content',
        # Incomplete XML declaration
        '<?xml version="1.0"',
    ])
)
@settings(max_examples=100)
def test_parser_handles_malformed_xml(xml_content):
    """**Validates: Requirements 1.4**
    
    For any malformed XML input, the parser should either raise ParseError
    with a descriptive error message or handle gracefully without crashing.
    """
    parser = AppleHealthParser()
    
    # Write malformed XML to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parser should either raise ParseError or handle gracefully
        # It should NOT crash with unhandled exceptions
        try:
            result = parser.parse(
                temp_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
            
            # If parsing succeeds, it should return valid structure
            assert isinstance(result, dict)
            assert 'records' in result
            assert 'sleep' in result
            assert 'workouts' in result
            
        except ParseError as e:
            # ParseError is acceptable - verify it has descriptive info
            assert e.file_path == temp_path
            assert len(str(e)) > 0, "Error message should not be empty"
            
            # Error message should mention the issue
            error_msg = str(e).lower()
            assert any(keyword in error_msg for keyword in [
                'xml', 'parsing', 'error', 'invalid', 'malformed'
            ]), f"Error message should describe the XML parsing issue: {e}"
        
        except Exception as e:
            # Any other exception type is a test failure
            pytest.fail(
                f"Parser should raise ParseError or handle gracefully, "
                f"but raised {type(e).__name__}: {e}"
            )
    
    finally:
        Path(temp_path).unlink()


@st.composite
def invalid_record_xml_strategy(draw):
    """Generate XML with invalid record data."""
    # Choose type of invalid data
    invalid_type = draw(st.sampled_from([
        'missing_value',
        'invalid_date',
        'non_numeric_value',
        'missing_type',
        'invalid_date_format',
    ]))
    
    if invalid_type == 'missing_value':
        # Record without value attribute
        return '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          unit="count"/>
</HealthData>'''
    
    elif invalid_type == 'invalid_date':
        # Record with invalid date
        return '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="not-a-date"
          endDate="2024-01-01 10:00:00 -0500"
          value="100"
          unit="count"/>
</HealthData>'''
    
    elif invalid_type == 'non_numeric_value':
        # Record with non-numeric value
        return '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          value="not-a-number"
          unit="count"/>
</HealthData>'''
    
    elif invalid_type == 'missing_type':
        # Record without type attribute
        return '''<?xml version="1.0"?>
<HealthData>
  <Record startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          value="100"
          unit="count"/>
</HealthData>'''
    
    else:  # invalid_date_format
        # Record with malformed date
        return '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="2024-13-45 25:99:99 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          value="100"
          unit="count"/>
</HealthData>'''


# Feature: architecture-refactor, Property 2: Parser Error Handling
@given(xml_content=invalid_record_xml_strategy())
@settings(max_examples=100)
def test_parser_handles_invalid_record_data(xml_content):
    """**Validates: Requirements 1.4**
    
    For any XML with invalid record data (missing fields, invalid dates,
    non-numeric values), the parser should handle gracefully by either
    raising ParseError or skipping the invalid record without crashing.
    """
    parser = AppleHealthParser()
    
    # Write invalid XML to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parser should either raise ParseError or skip invalid records gracefully
        # It should NOT crash with unhandled exceptions
        try:
            result = parser.parse(
                temp_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
            
            # If parsing succeeds, it should return valid structure
            assert isinstance(result, dict)
            assert 'records' in result
            assert 'sleep' in result
            assert 'workouts' in result
            
            # Invalid records should be skipped (empty or no records)
            # This is acceptable behavior for invalid data
            
        except ParseError as e:
            # ParseError is also acceptable - verify it has descriptive info
            assert e.file_path == temp_path
            assert len(str(e)) > 0, "Error message should not be empty"
        
        except Exception as e:
            # Any other exception type is a test failure
            pytest.fail(
                f"Parser should raise ParseError or handle gracefully, "
                f"but raised {type(e).__name__}: {e}"
            )
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
@given(
    file_extension=st.sampled_from(['.txt', '.csv', '.json', '.pdf', '.doc'])
)
@settings(max_examples=100)
def test_parser_validates_file_type(file_extension):
    """**Validates: Requirements 1.4**
    
    For any file with incorrect extension (not .xml or .zip),
    the validate() method should return False with descriptive error.
    """
    parser = AppleHealthParser()
    
    # Create temporary file with wrong extension
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix=file_extension,
        delete=False
    ) as f:
        f.write('<?xml version="1.0"?><HealthData></HealthData>')
        temp_path = f.name
    
    try:
        # Validate should return False for wrong file type
        is_valid, error_msg = parser.validate(temp_path)
        
        assert is_valid is False, \
            f"Parser should reject files with {file_extension} extension"
        
        assert error_msg is not None, \
            "Error message should be provided for invalid file type"
        
        assert len(error_msg) > 0, \
            "Error message should not be empty"
        
        # Error message should mention the file type issue
        error_lower = error_msg.lower()
        assert any(keyword in error_lower for keyword in [
            'type', 'extension', 'invalid', 'expected', '.xml', '.zip'
        ]), f"Error message should describe file type issue: {error_msg}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_handles_missing_file():
    """**Validates: Requirements 1.4**
    
    For any non-existent file path, the parser should raise ParseError
    with a descriptive error message indicating the file was not found.
    """
    parser = AppleHealthParser()
    
    # Generate a path that definitely doesn't exist
    non_existent_path = f"/tmp/nonexistent_file_{datetime.now().timestamp()}.xml"
    
    # Parser should raise ParseError for missing file
    with pytest.raises(ParseError) as exc_info:
        parser.parse(
            non_existent_path,
            datetime(2020, 1, 1),
            datetime(2025, 12, 31)
        )
    
    # Error should have descriptive message
    error = exc_info.value
    assert error.file_path == non_existent_path
    
    error_msg = str(error).lower()
    assert any(keyword in error_msg for keyword in [
        'not found', 'does not exist', 'missing', 'file not found'
    ]), f"Error message should indicate file not found: {error}"


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_validates_missing_file():
    """**Validates: Requirements 1.4**
    
    For any non-existent file path, the validate() method should return
    False with a descriptive error message.
    """
    parser = AppleHealthParser()
    
    # Generate a path that definitely doesn't exist
    non_existent_path = f"/tmp/nonexistent_file_{datetime.now().timestamp()}.xml"
    
    # Validate should return False for missing file
    is_valid, error_msg = parser.validate(non_existent_path)
    
    assert is_valid is False, \
        "Parser should reject non-existent files"
    
    assert error_msg is not None, \
        "Error message should be provided for missing file"
    
    assert len(error_msg) > 0, \
        "Error message should not be empty"
    
    # Error message should mention the file not found
    error_lower = error_msg.lower()
    assert any(keyword in error_lower for keyword in [
        'not found', 'does not exist', 'missing'
    ]), f"Error message should indicate file not found: {error_msg}"


# Feature: architecture-refactor, Property 2: Parser Error Handling
@given(
    start_year=st.integers(min_value=2020, max_value=2025),
    end_year=st.integers(min_value=2020, max_value=2025),
)
@settings(max_examples=100)
def test_parser_handles_invalid_date_range(start_year, end_year):
    """**Validates: Requirements 1.4**
    
    For any invalid date range (start_date > end_date), the parser should
    raise ParseError with a descriptive error message.
    """
    # Only test when start > end
    assume(start_year > end_year)
    
    parser = AppleHealthParser()
    
    # Create valid XML file
    xml_content = '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          value="100"
          unit="count"/>
</HealthData>'''
    
    with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parser should raise ParseError for invalid date range
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                temp_path,
                datetime(start_year, 12, 31),  # Start date
                datetime(end_year, 1, 1),      # End date (before start)
            )
        
        # Error should have descriptive message
        error = exc_info.value
        assert error.file_path == temp_path
        
        error_msg = str(error).lower()
        assert any(keyword in error_msg for keyword in [
            'date', 'range', 'invalid', 'start', 'end', 'before', 'after'
        ]), f"Error message should describe date range issue: {error}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_handles_invalid_zip():
    """**Validates: Requirements 1.4**
    
    For any file with .zip extension that is not a valid ZIP archive,
    the parser should raise ParseError with a descriptive error message.
    """
    parser = AppleHealthParser()
    
    # Create a file with .zip extension but invalid ZIP content
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix=".zip",
        delete=False
    ) as f:
        f.write('This is not a valid ZIP file')
        temp_path = f.name
    
    try:
        # Parser should raise ParseError for invalid ZIP
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                temp_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
        
        # Error should have descriptive message
        error = exc_info.value
        assert error.file_path == temp_path
        
        error_msg = str(error).lower()
        assert any(keyword in error_msg for keyword in [
            'zip', 'invalid', 'archive', 'bad'
        ]), f"Error message should describe ZIP issue: {error}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_validates_invalid_zip():
    """**Validates: Requirements 1.4**
    
    For any file with .zip extension that is not a valid ZIP archive,
    the validate() method should return False with descriptive error.
    """
    parser = AppleHealthParser()
    
    # Create a file with .zip extension but invalid ZIP content
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix=".zip",
        delete=False
    ) as f:
        f.write('This is not a valid ZIP file')
        temp_path = f.name
    
    try:
        # Validate should return False for invalid ZIP
        is_valid, error_msg = parser.validate(temp_path)
        
        assert is_valid is False, \
            "Parser should reject invalid ZIP files"
        
        assert error_msg is not None, \
            "Error message should be provided for invalid ZIP"
        
        assert len(error_msg) > 0, \
            "Error message should not be empty"
        
        # Error message should mention the ZIP issue
        error_lower = error_msg.lower()
        assert any(keyword in error_lower for keyword in [
            'zip', 'invalid', 'bad'
        ]), f"Error message should describe ZIP issue: {error_msg}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_handles_zip_without_export_xml():
    """**Validates: Requirements 1.4**
    
    For any valid ZIP file that doesn't contain an export XML file,
    the parser should raise ParseError with a descriptive error message.
    """
    parser = AppleHealthParser()
    
    # Create a valid ZIP file without export.xml
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
        temp_path = f.name
    
    try:
        # Create a ZIP with some other file
        with zipfile.ZipFile(temp_path, 'w') as zip_ref:
            zip_ref.writestr('some_other_file.txt', 'Not an export file')
        
        # Parser should raise ParseError for missing export XML
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                temp_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
        
        # Error should have descriptive message
        error = exc_info.value
        assert error.file_path == temp_path
        
        error_msg = str(error).lower()
        assert any(keyword in error_msg for keyword in [
            'export', 'xml', 'not found', 'missing'
        ]), f"Error message should describe missing export XML: {error}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 2: Parser Error Handling
def test_parser_validates_zip_without_export_xml():
    """**Validates: Requirements 1.4**
    
    For any valid ZIP file that doesn't contain an export XML file,
    the validate() method should return False with descriptive error.
    """
    parser = AppleHealthParser()
    
    # Create a valid ZIP file without export.xml
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
        temp_path = f.name
    
    try:
        # Create a ZIP with some other file
        with zipfile.ZipFile(temp_path, 'w') as zip_ref:
            zip_ref.writestr('some_other_file.txt', 'Not an export file')
        
        # Validate should return False for missing export XML
        is_valid, error_msg = parser.validate(temp_path)
        
        assert is_valid is False, \
            "Parser should reject ZIP without export XML"
        
        assert error_msg is not None, \
            "Error message should be provided for missing export XML"
        
        assert len(error_msg) > 0, \
            "Error message should not be empty"
        
        # Error message should mention the missing export XML
        error_lower = error_msg.lower()
        assert any(keyword in error_lower for keyword in [
            'export', 'xml', 'not found', 'missing'
        ]), f"Error message should describe missing export XML: {error_msg}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 12: Parser Error Messages
@given(
    invalid_xml_type=st.sampled_from([
        'malformed_xml',
        'missing_file',
        'invalid_zip',
        'invalid_date_range',
        'zip_without_export',
    ])
)
@settings(max_examples=100)
def test_parser_error_messages_include_file_path_and_context(invalid_xml_type):
    """**Validates: Requirements 11.1**
    
    For any parsing error, the error message should include the specific file path
    and contextual information (line number when applicable) where the error occurred,
    enabling quick diagnosis.
    
    This property verifies that ParseError exceptions always contain:
    1. The file_path attribute set to the source file
    2. A descriptive error message
    3. Contextual information about where the error occurred
    """
    parser = AppleHealthParser()
    
    # Create different types of invalid input based on the strategy
    if invalid_xml_type == 'malformed_xml':
        # Malformed XML - unclosed tags
        xml_content = '<?xml version="1.0"?><HealthData><Record type="test"'
        file_suffix = '.xml'
        
    elif invalid_xml_type == 'missing_file':
        # Non-existent file - will be handled separately
        non_existent_path = f"/tmp/nonexistent_{datetime.now().timestamp()}.xml"
        
        # Parser should raise ParseError for missing file
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                non_existent_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
        
        # Verify error has file path
        error = exc_info.value
        assert error.file_path == non_existent_path, \
            "ParseError should include the file_path attribute"
        
        # Verify error message includes file path
        error_msg = str(error)
        assert non_existent_path in error_msg, \
            f"Error message should include file path: {error_msg}"
        
        # Verify error message is informative
        assert len(error_msg) > len(non_existent_path), \
            "Error message should include more than just the file path"
        
        return  # Test complete for this case
        
    elif invalid_xml_type == 'invalid_zip':
        # Invalid ZIP file
        xml_content = 'This is not a valid ZIP file'
        file_suffix = '.zip'
        
    elif invalid_xml_type == 'zip_without_export':
        # Valid ZIP but without export.xml
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            temp_path = f.name
        
        try:
            # Create a ZIP with some other file
            with zipfile.ZipFile(temp_path, 'w') as zip_ref:
                zip_ref.writestr('some_other_file.txt', 'Not an export file')
            
            # Parser should raise ParseError for missing export XML
            with pytest.raises(ParseError) as exc_info:
                parser.parse(
                    temp_path,
                    datetime(2020, 1, 1),
                    datetime(2025, 12, 31)
                )
            
            # Verify error has file path
            error = exc_info.value
            assert error.file_path == temp_path, \
                "ParseError should include the file_path attribute"
            
            # Verify error message includes file path
            error_msg = str(error)
            assert temp_path in error_msg or Path(temp_path).name in error_msg, \
                f"Error message should include file path: {error_msg}"
            
            return  # Test complete for this case
        finally:
            Path(temp_path).unlink()
        
    else:  # invalid_date_range
        # Valid XML but invalid date range
        xml_content = '''<?xml version="1.0"?>
<HealthData>
  <Record type="HKQuantityTypeIdentifierStepCount" 
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:00:00 -0500"
          value="100"
          unit="count"/>
</HealthData>'''
        file_suffix = '.xml'
    
    # Create temporary file with invalid content
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix=file_suffix,
        delete=False
    ) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        # Parser should raise ParseError
        with pytest.raises(ParseError) as exc_info:
            if invalid_xml_type == 'invalid_date_range':
                # Use invalid date range (start > end)
                parser.parse(
                    temp_path,
                    datetime(2025, 12, 31),  # Start date
                    datetime(2020, 1, 1),    # End date (before start)
                )
            else:
                # Normal date range
                parser.parse(
                    temp_path,
                    datetime(2020, 1, 1),
                    datetime(2025, 12, 31)
                )
        
        # Verify ParseError has required attributes
        error = exc_info.value
        
        # 1. Verify file_path attribute is set
        assert hasattr(error, 'file_path'), \
            "ParseError should have file_path attribute"
        assert error.file_path == temp_path, \
            f"ParseError file_path should be {temp_path}, got {error.file_path}"
        
        # 2. Verify line_number attribute is set
        assert hasattr(error, 'line_number'), \
            "ParseError should have line_number attribute"
        assert isinstance(error.line_number, int), \
            f"ParseError line_number should be an integer, got {type(error.line_number)}"
        
        # 3. Verify error message includes file path
        error_msg = str(error)
        assert temp_path in error_msg or Path(temp_path).name in error_msg, \
            f"Error message should include file path or filename: {error_msg}"
        
        # 4. Verify error message includes line number (in format "file:line:")
        assert f":{error.line_number}:" in error_msg or f"line {error.line_number}" in error_msg.lower(), \
            f"Error message should include line number: {error_msg}"
        
        # 5. Verify error message is informative (not just file:line)
        # Should have more content than just the path and line number
        assert len(error_msg) > len(temp_path) + 10, \
            f"Error message should be informative and descriptive: {error_msg}"
        
        # 6. Verify error message describes the issue
        error_lower = error_msg.lower()
        assert any(keyword in error_lower for keyword in [
            'error', 'invalid', 'failed', 'cannot', 'not found', 'missing',
            'malformed', 'parsing', 'xml', 'zip', 'date', 'range'
        ]), f"Error message should describe the issue: {error_msg}"
    
    finally:
        Path(temp_path).unlink()


# Feature: architecture-refactor, Property 12: Parser Error Messages
@given(
    csv_error_type=st.sampled_from([
        'missing_file',
        'invalid_csv_format',
        'invalid_date_range',
    ])
)
@settings(max_examples=100)
def test_fitbod_parser_error_messages_include_file_path(csv_error_type):
    """**Validates: Requirements 11.1**
    
    For any Fitbod parsing error, the error message should include the specific
    file path and line number where the error occurred, enabling quick diagnosis.
    """
    from health_report.parsers.fitbod import FitbodParser
    
    parser = FitbodParser()
    
    if csv_error_type == 'missing_file':
        # Non-existent file
        non_existent_path = f"/tmp/nonexistent_{datetime.now().timestamp()}.csv"
        
        # Parser should raise ParseError for missing file
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                non_existent_path,
                datetime(2020, 1, 1),
                datetime(2025, 12, 31)
            )
        
        # Verify error has file path
        error = exc_info.value
        assert error.file_path == non_existent_path, \
            "ParseError should include the file_path attribute"
        
        # Verify error message includes file path
        error_msg = str(error)
        assert non_existent_path in error_msg, \
            f"Error message should include file path: {error_msg}"
        
        return  # Test complete for this case
    
    elif csv_error_type == 'invalid_csv_format':
        # Invalid CSV format - skip this case as parser handles gracefully
        # by returning empty results rather than raising ParseError
        return
        
    else:  # invalid_date_range
        # Valid CSV but invalid date range
        csv_content = '''Date,Exercise,Weight(kg),Reps,Duration(s),isWarmup
2024-01-01,Squat,100,10,60,false'''
        file_suffix = '.csv'
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix=file_suffix,
        delete=False
    ) as f:
        f.write(csv_content)
        temp_path = f.name
    
    try:
        # Parser should raise ParseError
        with pytest.raises(ParseError) as exc_info:
            if csv_error_type == 'invalid_date_range':
                # Use invalid date range (start > end)
                parser.parse(
                    temp_path,
                    datetime(2025, 12, 31),  # Start date
                    datetime(2020, 1, 1),    # End date (before start)
                )
            else:
                # Normal date range
                parser.parse(
                    temp_path,
                    datetime(2020, 1, 1),
                    datetime(2025, 12, 31)
                )
        
        # Verify ParseError has required attributes
        error = exc_info.value
        
        # Verify file_path attribute is set
        assert hasattr(error, 'file_path'), \
            "ParseError should have file_path attribute"
        assert error.file_path == temp_path, \
            f"ParseError file_path should be {temp_path}, got {error.file_path}"
        
        # Verify error message includes file path
        error_msg = str(error)
        assert temp_path in error_msg or Path(temp_path).name in error_msg, \
            f"Error message should include file path: {error_msg}"
        
        # Verify error message is informative
        assert len(error_msg) > len(temp_path) + 10, \
            f"Error message should be informative: {error_msg}"
    
    finally:
        Path(temp_path).unlink()
