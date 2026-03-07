"""Unit tests for parser utilities.

Tests cover:
- Date parsing with various formats
- Unit conversions (weight, distance, temperature, time)
- Data validation (numeric, string, date range)
- Metric name normalization
"""

import pytest
from datetime import datetime

from health_report.parsers.utils import (
    # Date parsing
    parse_date,
    parse_iso_date,
    # Weight conversions
    pounds_to_kg,
    kg_to_pounds,
    # Distance conversions
    miles_to_km,
    km_to_miles,
    meters_to_km,
    km_to_meters,
    # Temperature conversions
    fahrenheit_to_celsius,
    celsius_to_fahrenheit,
    # Time conversions
    seconds_to_minutes,
    minutes_to_seconds,
    hours_to_minutes,
    minutes_to_hours,
    # Validation
    validate_numeric,
    validate_string,
    validate_date_range,
    normalize_metric_name,
)
from health_report.utils.errors import ParseError


class TestDateParsing:
    """Tests for date parsing functions."""
    
    def test_parse_iso_date_with_time(self):
        """Test parsing ISO date with time."""
        result = parse_date("2024-01-15 14:30:00")
        assert result == datetime(2024, 1, 15, 14, 30, 0)
    
    def test_parse_iso_date_only(self):
        """Test parsing ISO date without time."""
        result = parse_date("2024-01-15")
        assert result == datetime(2024, 1, 15, 0, 0, 0)
    
    def test_parse_us_format_date(self):
        """Test parsing US format date (MM/DD/YYYY)."""
        result = parse_date("01/15/2024")
        assert result == datetime(2024, 1, 15, 0, 0, 0)
    
    def test_parse_european_format_date(self):
        """Test parsing European format date (DD-MM-YYYY)."""
        result = parse_date("15-01-2024")
        assert result == datetime(2024, 1, 15, 0, 0, 0)
    
    def test_parse_date_with_custom_format(self):
        """Test parsing date with custom format list."""
        result = parse_date("2024.01.15", formats=["%Y.%m.%d"])
        assert result == datetime(2024, 1, 15, 0, 0, 0)
    
    def test_parse_date_strips_whitespace(self):
        """Test that date parsing strips leading/trailing whitespace."""
        result = parse_date("  2024-01-15  ")
        assert result == datetime(2024, 1, 15, 0, 0, 0)
    
    def test_parse_date_invalid_format_raises_error(self):
        """Test that invalid date format raises ParseError."""
        with pytest.raises(ParseError) as exc_info:
            parse_date("not-a-date", source_file="test.csv", line_number=42)
        
        assert "test.csv:42" in str(exc_info.value)
        assert "Unable to parse date" in str(exc_info.value)
    
    def test_parse_date_empty_string_raises_error(self):
        """Test that empty date string raises ParseError."""
        with pytest.raises(ParseError) as exc_info:
            parse_date("", source_file="test.csv", line_number=10)
        
        assert "test.csv:10" in str(exc_info.value)
        assert "Empty date string" in str(exc_info.value)
    
    def test_parse_iso_date_valid(self):
        """Test parse_iso_date with valid ISO format."""
        result = parse_iso_date("2024-01-15 14:30:00")
        assert result == datetime(2024, 1, 15, 14, 30, 0)
    
    def test_parse_iso_date_invalid_raises_error(self):
        """Test parse_iso_date with invalid format raises ParseError."""
        with pytest.raises(ParseError):
            parse_iso_date("01/15/2024")  # US format, not ISO


class TestWeightConversions:
    """Tests for weight conversion functions."""
    
    def test_pounds_to_kg(self):
        """Test pounds to kilograms conversion."""
        assert abs(pounds_to_kg(220.0) - 99.79) < 0.01
        assert abs(pounds_to_kg(150.0) - 68.04) < 0.01
        assert pounds_to_kg(0.0) == 0.0
    
    def test_kg_to_pounds(self):
        """Test kilograms to pounds conversion."""
        assert abs(kg_to_pounds(100.0) - 220.46) < 0.01
        assert abs(kg_to_pounds(70.0) - 154.32) < 0.01
        assert kg_to_pounds(0.0) == 0.0
    
    def test_weight_conversion_round_trip(self):
        """Test that converting back and forth preserves value."""
        original = 75.5
        converted = kg_to_pounds(pounds_to_kg(original))
        assert abs(converted - original) < 0.0001


class TestDistanceConversions:
    """Tests for distance conversion functions."""
    
    def test_miles_to_km(self):
        """Test miles to kilometers conversion."""
        assert abs(miles_to_km(10.0) - 16.09) < 0.01
        assert abs(miles_to_km(5.0) - 8.05) < 0.01
        assert miles_to_km(0.0) == 0.0
    
    def test_km_to_miles(self):
        """Test kilometers to miles conversion."""
        assert abs(km_to_miles(10.0) - 6.21) < 0.01
        assert abs(km_to_miles(5.0) - 3.11) < 0.01
        assert km_to_miles(0.0) == 0.0
    
    def test_meters_to_km(self):
        """Test meters to kilometers conversion."""
        assert meters_to_km(1000.0) == 1.0
        assert meters_to_km(5000.0) == 5.0
        assert meters_to_km(0.0) == 0.0
    
    def test_km_to_meters(self):
        """Test kilometers to meters conversion."""
        assert km_to_meters(1.0) == 1000.0
        assert km_to_meters(5.0) == 5000.0
        assert km_to_meters(0.0) == 0.0
    
    def test_distance_conversion_round_trip(self):
        """Test that converting back and forth preserves value."""
        original = 42.195  # Marathon distance in km
        converted = miles_to_km(km_to_miles(original))
        assert abs(converted - original) < 0.0001


class TestTemperatureConversions:
    """Tests for temperature conversion functions."""
    
    def test_fahrenheit_to_celsius(self):
        """Test Fahrenheit to Celsius conversion."""
        assert abs(fahrenheit_to_celsius(32.0) - 0.0) < 0.01
        assert abs(fahrenheit_to_celsius(212.0) - 100.0) < 0.01
        assert abs(fahrenheit_to_celsius(98.6) - 37.0) < 0.01
    
    def test_celsius_to_fahrenheit(self):
        """Test Celsius to Fahrenheit conversion."""
        assert abs(celsius_to_fahrenheit(0.0) - 32.0) < 0.01
        assert abs(celsius_to_fahrenheit(100.0) - 212.0) < 0.01
        assert abs(celsius_to_fahrenheit(37.0) - 98.6) < 0.01
    
    def test_temperature_conversion_round_trip(self):
        """Test that converting back and forth preserves value."""
        original = 20.5
        converted = fahrenheit_to_celsius(celsius_to_fahrenheit(original))
        assert abs(converted - original) < 0.0001


class TestTimeConversions:
    """Tests for time conversion functions."""
    
    def test_seconds_to_minutes(self):
        """Test seconds to minutes conversion."""
        assert seconds_to_minutes(60.0) == 1.0
        assert seconds_to_minutes(120.0) == 2.0
        assert seconds_to_minutes(90.0) == 1.5
        assert seconds_to_minutes(0.0) == 0.0
    
    def test_minutes_to_seconds(self):
        """Test minutes to seconds conversion."""
        assert minutes_to_seconds(1.0) == 60.0
        assert minutes_to_seconds(2.0) == 120.0
        assert minutes_to_seconds(1.5) == 90.0
        assert minutes_to_seconds(0.0) == 0.0
    
    def test_hours_to_minutes(self):
        """Test hours to minutes conversion."""
        assert hours_to_minutes(1.0) == 60.0
        assert hours_to_minutes(2.5) == 150.0
        assert hours_to_minutes(0.0) == 0.0
    
    def test_minutes_to_hours(self):
        """Test minutes to hours conversion."""
        assert minutes_to_hours(60.0) == 1.0
        assert minutes_to_hours(150.0) == 2.5
        assert minutes_to_hours(0.0) == 0.0
    
    def test_time_conversion_round_trip(self):
        """Test that converting back and forth preserves value."""
        original = 45.5
        converted = seconds_to_minutes(minutes_to_seconds(original))
        assert abs(converted - original) < 0.0001


class TestValidateNumeric:
    """Tests for numeric validation."""
    
    def test_validate_numeric_valid_float(self):
        """Test validating a valid float value."""
        result = validate_numeric(42.5, "test_field")
        assert result == 42.5
    
    def test_validate_numeric_valid_int(self):
        """Test validating a valid integer value."""
        result = validate_numeric(42, "test_field")
        assert result == 42.0
    
    def test_validate_numeric_string_number(self):
        """Test validating a numeric string."""
        result = validate_numeric("42.5", "test_field")
        assert result == 42.5
    
    def test_validate_numeric_negative_allowed(self):
        """Test validating negative number when allowed."""
        result = validate_numeric(-10.5, "test_field", allow_negative=True)
        assert result == -10.5
    
    def test_validate_numeric_negative_not_allowed(self):
        """Test that negative number raises error when not allowed."""
        with pytest.raises(ParseError) as exc_info:
            validate_numeric(-10.5, "test_field", allow_negative=False, 
                           source_file="test.csv", line_number=5)
        
        assert "test.csv:5" in str(exc_info.value)
        assert "Negative value not allowed" in str(exc_info.value)
    
    def test_validate_numeric_min_value(self):
        """Test validating with minimum value constraint."""
        result = validate_numeric(50.0, "test_field", min_value=10.0)
        assert result == 50.0
        
        with pytest.raises(ParseError) as exc_info:
            validate_numeric(5.0, "test_field", min_value=10.0,
                           source_file="test.csv", line_number=10)
        
        assert "below minimum" in str(exc_info.value)
    
    def test_validate_numeric_max_value(self):
        """Test validating with maximum value constraint."""
        result = validate_numeric(50.0, "test_field", max_value=100.0)
        assert result == 50.0
        
        with pytest.raises(ParseError) as exc_info:
            validate_numeric(150.0, "test_field", max_value=100.0,
                           source_file="test.csv", line_number=15)
        
        assert "exceeds maximum" in str(exc_info.value)
    
    def test_validate_numeric_invalid_string(self):
        """Test that non-numeric string raises error."""
        with pytest.raises(ParseError) as exc_info:
            validate_numeric("not-a-number", "test_field",
                           source_file="test.csv", line_number=20)
        
        assert "Invalid numeric value" in str(exc_info.value)
    
    def test_validate_numeric_none_raises_error(self):
        """Test that None value raises error."""
        with pytest.raises(ParseError):
            validate_numeric(None, "test_field")


class TestValidateString:
    """Tests for string validation."""
    
    def test_validate_string_valid(self):
        """Test validating a valid string."""
        result = validate_string("test value", "test_field")
        assert result == "test value"
    
    def test_validate_string_converts_to_string(self):
        """Test that non-string values are converted to string."""
        result = validate_string(42, "test_field")
        assert result == "42"
    
    def test_validate_string_empty_allowed(self):
        """Test validating empty string when allowed."""
        result = validate_string("", "test_field", allow_empty=True)
        assert result == ""
    
    def test_validate_string_empty_not_allowed(self):
        """Test that empty string raises error when not allowed."""
        with pytest.raises(ParseError) as exc_info:
            validate_string("", "test_field", allow_empty=False,
                          source_file="test.csv", line_number=5)
        
        assert "Empty value not allowed" in str(exc_info.value)
    
    def test_validate_string_allowed_values(self):
        """Test validating with allowed values constraint."""
        result = validate_string("option1", "test_field", 
                               allowed_values=["option1", "option2", "option3"])
        assert result == "option1"
        
        with pytest.raises(ParseError) as exc_info:
            validate_string("invalid", "test_field",
                          allowed_values=["option1", "option2"],
                          source_file="test.csv", line_number=10)
        
        assert "Invalid value" in str(exc_info.value)
        assert "Allowed values" in str(exc_info.value)
    
    def test_validate_string_min_length(self):
        """Test validating with minimum length constraint."""
        result = validate_string("hello", "test_field", min_length=3)
        assert result == "hello"
        
        with pytest.raises(ParseError) as exc_info:
            validate_string("hi", "test_field", min_length=5,
                          source_file="test.csv", line_number=15)
        
        assert "too short" in str(exc_info.value)
    
    def test_validate_string_max_length(self):
        """Test validating with maximum length constraint."""
        result = validate_string("hello", "test_field", max_length=10)
        assert result == "hello"
        
        with pytest.raises(ParseError) as exc_info:
            validate_string("very long string", "test_field", max_length=5,
                          source_file="test.csv", line_number=20)
        
        assert "too long" in str(exc_info.value)


class TestValidateDateRange:
    """Tests for date range validation."""
    
    def test_validate_date_range_valid(self):
        """Test validating a valid date range."""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 12, 31)
        
        # Should not raise any exception
        validate_date_range(start, end)
    
    def test_validate_date_range_same_date(self):
        """Test validating date range with same start and end."""
        date = datetime(2024, 1, 1)
        
        # Should not raise any exception
        validate_date_range(date, date)
    
    def test_validate_date_range_invalid(self):
        """Test that invalid date range raises error."""
        start = datetime(2024, 12, 31)
        end = datetime(2024, 1, 1)
        
        with pytest.raises(ParseError) as exc_info:
            validate_date_range(start, end, source_file="test.csv", line_number=5)
        
        assert "Invalid date range" in str(exc_info.value)
        assert "is after" in str(exc_info.value)


class TestNormalizeMetricName:
    """Tests for metric name normalization."""
    
    def test_normalize_simple_name(self):
        """Test normalizing a simple metric name."""
        assert normalize_metric_name("steps") == "steps"
    
    def test_normalize_with_spaces(self):
        """Test normalizing metric name with spaces."""
        assert normalize_metric_name("Heart Rate") == "heart_rate"
        assert normalize_metric_name("Resting Heart Rate") == "resting_heart_rate"
    
    def test_normalize_with_hyphens(self):
        """Test normalizing metric name with hyphens."""
        assert normalize_metric_name("Body-Fat") == "body_fat"
    
    def test_normalize_with_percentage(self):
        """Test normalizing metric name with percentage symbol."""
        assert normalize_metric_name("Body Fat%") == "body_fat_pct"
        assert normalize_metric_name("Water%") == "water_pct"
    
    def test_normalize_with_numbers(self):
        """Test normalizing metric name with numbers."""
        assert normalize_metric_name("VO2 Max") == "vo2_max"
        assert normalize_metric_name("SpO2") == "spo2"
    
    def test_normalize_with_special_characters(self):
        """Test normalizing metric name with special characters."""
        assert normalize_metric_name("Heart.Rate") == "heart_rate"
        assert normalize_metric_name("Body-Fat%") == "body_fat_pct"
    
    def test_normalize_removes_duplicate_underscores(self):
        """Test that normalization removes duplicate underscores."""
        assert normalize_metric_name("Heart  Rate") == "heart_rate"
        assert normalize_metric_name("Body--Fat") == "body_fat"
    
    def test_normalize_strips_underscores(self):
        """Test that normalization strips leading/trailing underscores."""
        assert normalize_metric_name(" Heart Rate ") == "heart_rate"
        assert normalize_metric_name("-Body Fat-") == "body_fat"
    
    def test_normalize_lowercase(self):
        """Test that normalization converts to lowercase."""
        assert normalize_metric_name("HEART RATE") == "heart_rate"
        assert normalize_metric_name("HeArT RaTe") == "heart_rate"
    
    def test_normalize_complex_examples(self):
        """Test normalizing complex real-world metric names."""
        assert normalize_metric_name("Resting Heart Rate") == "resting_heart_rate"
        assert normalize_metric_name("VO2 Max") == "vo2_max"
        assert normalize_metric_name("Body Fat %") == "body_fat_pct"
        assert normalize_metric_name("Walking-Speed") == "walking_speed"
        assert normalize_metric_name("Environmental.Noise") == "environmental_noise"


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_validate_numeric_zero(self):
        """Test that zero is handled correctly."""
        result = validate_numeric(0.0, "test_field")
        assert result == 0.0
        
        # Zero should fail when min_value is positive
        with pytest.raises(ParseError):
            validate_numeric(0.0, "test_field", min_value=1.0)
    
    def test_validate_numeric_very_large_number(self):
        """Test handling very large numbers."""
        large_num = 1e100
        result = validate_numeric(large_num, "test_field")
        assert result == large_num
    
    def test_validate_numeric_very_small_number(self):
        """Test handling very small numbers."""
        small_num = 1e-100
        result = validate_numeric(small_num, "test_field")
        assert result == small_num
    
    def test_validate_string_none_converts_to_empty(self):
        """Test that None is converted to empty string."""
        result = validate_string(None, "test_field", allow_empty=True)
        assert result == ""
    
    def test_normalize_metric_name_empty_string(self):
        """Test normalizing empty string."""
        assert normalize_metric_name("") == ""
    
    def test_normalize_metric_name_only_special_chars(self):
        """Test normalizing string with only special characters."""
        assert normalize_metric_name("---") == ""
        assert normalize_metric_name("...") == ""
