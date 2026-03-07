"""Unit tests for parser base classes.

Tests cover:
- ParserRegistry registration and retrieval
- Parsed data structure creation (ParsedRecord, ParsedSleepRecord, ParsedWorkout)
- Data structure validation
"""

import pytest
from datetime import datetime
from typing import Dict, List, Optional

from health_report.parsers.base import (
    ParsedRecord,
    ParsedSleepRecord,
    ParsedWorkout,
    DataParser,
    ParserRegistry,
)


# Mock parser for testing
class MockParser(DataParser):
    """Mock parser implementation for testing."""
    
    def parse(
        self, 
        source_path: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> Dict[str, List]:
        """Mock parse method."""
        return {
            'records': [],
            'sleep': [],
            'workouts': []
        }
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Mock validate method."""
        return (True, None)
    
    @property
    def supported_metrics(self) -> List[str]:
        """Mock supported metrics."""
        return ['rhr', 'hrv', 'steps']


class TestParsedRecord:
    """Tests for ParsedRecord data structure."""
    
    def test_create_parsed_record_minimal(self):
        """Test creating ParsedRecord with minimal required fields."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            metric_name='rhr',
            value=65.0,
            unit='bpm'
        )
        
        assert record.timestamp == datetime(2024, 1, 15, 10, 30, 0)
        assert record.metric_name == 'rhr'
        assert record.value == 65.0
        assert record.unit == 'bpm'
        assert record.metadata is None
    
    def test_create_parsed_record_with_metadata(self):
        """Test creating ParsedRecord with metadata."""
        metadata = {'source': 'Apple Watch', 'device_id': '12345'}
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            metric_name='hrv',
            value=45.5,
            unit='ms',
            metadata=metadata
        )
        
        assert record.metadata == metadata
        assert record.metadata['source'] == 'Apple Watch'
        assert record.metadata['device_id'] == '12345'
    
    def test_parsed_record_with_integer_value(self):
        """Test ParsedRecord with integer value (should be converted to float)."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='steps',
            value=10000,
            unit='count'
        )
        
        assert isinstance(record.value, (int, float))
        assert record.value == 10000
    
    def test_parsed_record_with_zero_value(self):
        """Test ParsedRecord with zero value."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='active_cal',
            value=0.0,
            unit='kcal'
        )
        
        assert record.value == 0.0
    
    def test_parsed_record_with_negative_value(self):
        """Test ParsedRecord with negative value (e.g., temperature delta)."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='wrist_temp_delta',
            value=-0.5,
            unit='°C'
        )
        
        assert record.value == -0.5


class TestParsedSleepRecord:
    """Tests for ParsedSleepRecord data structure."""
    
    def test_create_parsed_sleep_record_rem(self):
        """Test creating ParsedSleepRecord for REM sleep stage."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 23, 0, 0),
            end_time=datetime(2024, 1, 15, 23, 30, 0),
            stage='rem',
            duration_min=30.0
        )
        
        assert record.start_time == datetime(2024, 1, 15, 23, 0, 0)
        assert record.end_time == datetime(2024, 1, 15, 23, 30, 0)
        assert record.stage == 'rem'
        assert record.duration_min == 30.0
    
    def test_create_parsed_sleep_record_core(self):
        """Test creating ParsedSleepRecord for core sleep stage."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 15, 23, 0, 0),
            stage='core',
            duration_min=60.0
        )
        
        assert record.stage == 'core'
        assert record.duration_min == 60.0
    
    def test_create_parsed_sleep_record_deep(self):
        """Test creating ParsedSleepRecord for deep sleep stage."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 15, 23, 0, 0),
            stage='deep',
            duration_min=60.0
        )
        
        assert record.stage == 'deep'
    
    def test_create_parsed_sleep_record_awake(self):
        """Test creating ParsedSleepRecord for awake stage."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 15, 22, 5, 0),
            stage='awake',
            duration_min=5.0
        )
        
        assert record.stage == 'awake'
    
    def test_create_parsed_sleep_record_inbed(self):
        """Test creating ParsedSleepRecord for in-bed stage."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 16, 6, 0, 0),
            stage='inbed',
            duration_min=480.0
        )
        
        assert record.stage == 'inbed'
    
    def test_parsed_sleep_record_invalid_stage_raises_error(self):
        """Test that invalid sleep stage raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 15, 22, 0, 0),
                end_time=datetime(2024, 1, 15, 23, 0, 0),
                stage='invalid_stage',
                duration_min=60.0
            )
        
        assert "Invalid sleep stage" in str(exc_info.value)
        assert "invalid_stage" in str(exc_info.value)
        assert "rem" in str(exc_info.value)
        assert "core" in str(exc_info.value)
        assert "deep" in str(exc_info.value)
        assert "awake" in str(exc_info.value)
        assert "inbed" in str(exc_info.value)
    
    def test_parsed_sleep_record_case_sensitive_stage(self):
        """Test that sleep stage validation is case-sensitive."""
        with pytest.raises(ValueError):
            ParsedSleepRecord(
                start_time=datetime(2024, 1, 15, 22, 0, 0),
                end_time=datetime(2024, 1, 15, 23, 0, 0),
                stage='REM',  # Should be lowercase
                duration_min=60.0
            )
    
    def test_parsed_sleep_record_zero_duration(self):
        """Test ParsedSleepRecord with zero duration."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 15, 22, 0, 0),
            stage='awake',
            duration_min=0.0
        )
        
        assert record.duration_min == 0.0


class TestParsedWorkout:
    """Tests for ParsedWorkout data structure."""
    
    def test_create_parsed_workout_minimal(self):
        """Test creating ParsedWorkout with minimal required fields."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0
        )
        
        assert workout.start_time == datetime(2024, 1, 15, 7, 0, 0)
        assert workout.workout_type == 'Running'
        assert workout.duration_min == 30.0
        assert workout.calories == 250.0
        assert workout.distance_km is None
        assert workout.stats == {}
    
    def test_create_parsed_workout_with_distance(self):
        """Test creating ParsedWorkout with distance."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0,
            distance_km=5.0
        )
        
        assert workout.distance_km == 5.0
    
    def test_create_parsed_workout_with_stats(self):
        """Test creating ParsedWorkout with additional stats."""
        stats = {
            'avg_hr': 145.0,
            'max_hr': 165.0,
            'avg_power': 220.0,
            'avg_cadence': 180.0
        }
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0,
            distance_km=5.0,
            stats=stats
        )
        
        assert workout.stats == stats
        assert workout.stats['avg_hr'] == 145.0
        assert workout.stats['max_hr'] == 165.0
    
    def test_parsed_workout_strength_training(self):
        """Test ParsedWorkout for strength training (no distance)."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 18, 0, 0),
            workout_type='Strength Training',
            duration_min=45.0,
            calories=180.0
        )
        
        assert workout.workout_type == 'Strength Training'
        assert workout.distance_km is None
    
    def test_parsed_workout_cycling_with_stats(self):
        """Test ParsedWorkout for cycling with detailed stats."""
        stats = {
            'avg_power': 200.0,
            'normalized_power': 210.0,
            'avg_cadence': 90.0,
            'elevation_gain': 150.0
        }
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 8, 0, 0),
            workout_type='Cycling',
            duration_min=60.0,
            calories=400.0,
            distance_km=25.0,
            stats=stats
        )
        
        assert workout.workout_type == 'Cycling'
        assert workout.distance_km == 25.0
        assert workout.stats['avg_power'] == 200.0
    
    def test_parsed_workout_zero_calories(self):
        """Test ParsedWorkout with zero calories."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Yoga',
            duration_min=30.0,
            calories=0.0
        )
        
        assert workout.calories == 0.0
    
    def test_parsed_workout_empty_stats_dict(self):
        """Test that ParsedWorkout initializes with empty stats dict by default."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0
        )
        
        assert isinstance(workout.stats, dict)
        assert len(workout.stats) == 0


class TestParserRegistry:
    """Tests for ParserRegistry."""
    
    def test_create_empty_registry(self):
        """Test creating an empty ParserRegistry."""
        registry = ParserRegistry()
        
        assert isinstance(registry, ParserRegistry)
        assert registry.list_parsers() == []
    
    def test_register_single_parser(self):
        """Test registering a single parser."""
        registry = ParserRegistry()
        parser = MockParser()
        
        registry.register('mock_parser', parser)
        
        assert 'mock_parser' in registry.list_parsers()
        assert len(registry.list_parsers()) == 1
    
    def test_register_multiple_parsers(self):
        """Test registering multiple parsers."""
        registry = ParserRegistry()
        parser1 = MockParser()
        parser2 = MockParser()
        parser3 = MockParser()
        
        registry.register('parser1', parser1)
        registry.register('parser2', parser2)
        registry.register('parser3', parser3)
        
        parsers = registry.list_parsers()
        assert len(parsers) == 3
        assert 'parser1' in parsers
        assert 'parser2' in parsers
        assert 'parser3' in parsers
    
    def test_register_duplicate_name_raises_error(self):
        """Test that registering a parser with duplicate name raises ValueError."""
        registry = ParserRegistry()
        parser1 = MockParser()
        parser2 = MockParser()
        
        registry.register('test_parser', parser1)
        
        with pytest.raises(ValueError) as exc_info:
            registry.register('test_parser', parser2)
        
        assert "already registered" in str(exc_info.value)
        assert "test_parser" in str(exc_info.value)
    
    def test_get_registered_parser(self):
        """Test retrieving a registered parser."""
        registry = ParserRegistry()
        parser = MockParser()
        
        registry.register('test_parser', parser)
        
        retrieved = registry.get('test_parser')
        assert retrieved is parser
        assert isinstance(retrieved, MockParser)
    
    def test_get_nonexistent_parser_returns_none(self):
        """Test that getting a nonexistent parser returns None."""
        registry = ParserRegistry()
        
        result = registry.get('nonexistent_parser')
        
        assert result is None
    
    def test_get_parser_after_registering_multiple(self):
        """Test retrieving specific parser after registering multiple."""
        registry = ParserRegistry()
        parser1 = MockParser()
        parser2 = MockParser()
        parser3 = MockParser()
        
        registry.register('parser1', parser1)
        registry.register('parser2', parser2)
        registry.register('parser3', parser3)
        
        retrieved = registry.get('parser2')
        assert retrieved is parser2
    
    def test_list_parsers_returns_all_names(self):
        """Test that list_parsers returns all registered parser names."""
        registry = ParserRegistry()
        
        registry.register('apple_health', MockParser())
        registry.register('fitbod', MockParser())
        registry.register('garmin', MockParser())
        
        parsers = registry.list_parsers()
        
        assert len(parsers) == 3
        assert set(parsers) == {'apple_health', 'fitbod', 'garmin'}
    
    def test_list_parsers_empty_registry(self):
        """Test that list_parsers returns empty list for empty registry."""
        registry = ParserRegistry()
        
        parsers = registry.list_parsers()
        
        assert parsers == []
        assert isinstance(parsers, list)
    
    def test_registry_isolation(self):
        """Test that multiple registries are independent."""
        registry1 = ParserRegistry()
        registry2 = ParserRegistry()
        
        registry1.register('parser1', MockParser())
        registry2.register('parser2', MockParser())
        
        assert 'parser1' in registry1.list_parsers()
        assert 'parser1' not in registry2.list_parsers()
        assert 'parser2' in registry2.list_parsers()
        assert 'parser2' not in registry1.list_parsers()


class TestDataParserInterface:
    """Tests for DataParser abstract interface."""
    
    def test_mock_parser_implements_interface(self):
        """Test that MockParser properly implements DataParser interface."""
        parser = MockParser()
        
        assert isinstance(parser, DataParser)
        assert hasattr(parser, 'parse')
        assert hasattr(parser, 'validate')
        assert hasattr(parser, 'supported_metrics')
    
    def test_mock_parser_parse_returns_correct_structure(self):
        """Test that parse method returns expected dictionary structure."""
        parser = MockParser()
        
        result = parser.parse(
            'test.xml',
            datetime(2024, 1, 1),
            datetime(2024, 12, 31)
        )
        
        assert isinstance(result, dict)
        assert 'records' in result
        assert 'sleep' in result
        assert 'workouts' in result
        assert isinstance(result['records'], list)
        assert isinstance(result['sleep'], list)
        assert isinstance(result['workouts'], list)
    
    def test_mock_parser_validate_returns_tuple(self):
        """Test that validate method returns (bool, str) tuple."""
        parser = MockParser()
        
        result = parser.validate('test.xml')
        
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], bool)
        assert result[1] is None or isinstance(result[1], str)
    
    def test_mock_parser_supported_metrics_returns_list(self):
        """Test that supported_metrics returns list of strings."""
        parser = MockParser()
        
        metrics = parser.supported_metrics
        
        assert isinstance(metrics, list)
        assert len(metrics) > 0
        assert all(isinstance(m, str) for m in metrics)
        assert 'rhr' in metrics
        assert 'hrv' in metrics
        assert 'steps' in metrics


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_parsed_record_with_very_large_value(self):
        """Test ParsedRecord with very large value."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='steps',
            value=1e10,
            unit='count'
        )
        
        assert record.value == 1e10
    
    def test_parsed_record_with_very_small_value(self):
        """Test ParsedRecord with very small value."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='hrv',
            value=1e-10,
            unit='ms'
        )
        
        assert record.value == 1e-10
    
    def test_parsed_sleep_record_with_fractional_duration(self):
        """Test ParsedSleepRecord with fractional duration."""
        record = ParsedSleepRecord(
            start_time=datetime(2024, 1, 15, 22, 0, 0),
            end_time=datetime(2024, 1, 15, 22, 30, 30),
            stage='rem',
            duration_min=30.5
        )
        
        assert record.duration_min == 30.5
    
    def test_parsed_workout_with_fractional_distance(self):
        """Test ParsedWorkout with fractional distance."""
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0,
            distance_km=5.123
        )
        
        assert workout.distance_km == 5.123
    
    def test_registry_with_special_characters_in_name(self):
        """Test registering parser with special characters in name."""
        registry = ParserRegistry()
        parser = MockParser()
        
        # Should work with underscores and hyphens
        registry.register('apple_health', parser)
        registry.register('fitbod-parser', parser)
        
        assert 'apple_health' in registry.list_parsers()
        assert 'fitbod-parser' in registry.list_parsers()
    
    def test_parsed_record_with_empty_metadata(self):
        """Test ParsedRecord with empty metadata dict."""
        record = ParsedRecord(
            timestamp=datetime(2024, 1, 15),
            metric_name='rhr',
            value=65.0,
            unit='bpm',
            metadata={}
        )
        
        assert record.metadata == {}
        assert isinstance(record.metadata, dict)
    
    def test_parsed_workout_with_nested_stats(self):
        """Test ParsedWorkout with nested dictionary in stats."""
        stats = {
            'heart_rate': {
                'avg': 145.0,
                'max': 165.0,
                'min': 120.0
            },
            'power': {
                'avg': 220.0,
                'max': 280.0
            }
        }
        workout = ParsedWorkout(
            start_time=datetime(2024, 1, 15, 7, 0, 0),
            workout_type='Running',
            duration_min=30.0,
            calories=250.0,
            stats=stats
        )
        
        assert workout.stats['heart_rate']['avg'] == 145.0
        assert workout.stats['power']['max'] == 280.0
