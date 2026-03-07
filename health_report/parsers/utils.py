"""Common parsing utilities for data parsers.

This module provides utility functions for date parsing, unit conversion,
and data validation that are shared across different parser implementations.
"""

from datetime import datetime
from typing import Optional, Union
from health_report.utils.errors import ParseError


# Date parsing utilities

def parse_date(
    date_str: str,
    formats: Optional[list[str]] = None,
    source_file: str = "",
    line_number: int = 0
) -> datetime:
    """Parse a date string using multiple format attempts.
    
    Tries to parse the date string using a list of common date formats.
    If no formats are provided, uses a default set of common formats.
    
    Args:
        date_str: Date string to parse
        formats: Optional list of datetime format strings to try
        source_file: Source file path for error reporting
        line_number: Line number for error reporting
        
    Returns:
        Parsed datetime object
        
    Raises:
        ParseError: If the date string cannot be parsed with any format
        
    Examples:
        >>> parse_date("2024-01-15")
        datetime.datetime(2024, 1, 15, 0, 0)
        >>> parse_date("2024-01-15 14:30:00")
        datetime.datetime(2024, 1, 15, 14, 30)
    """
    if not date_str:
        raise ParseError(
            source_file, 
            line_number, 
            "Empty date string"
        )
    
    # Default formats to try
    if formats is None:
        formats = [
            "%Y-%m-%d %H:%M:%S %z",  # ISO with timezone
            "%Y-%m-%d %H:%M:%S",      # ISO without timezone
            "%Y-%m-%d %H:%M",         # ISO without seconds
            "%Y-%m-%d",               # ISO date only
            "%Y/%m/%d %H:%M:%S",      # Slash separator with time
            "%Y/%m/%d",               # Slash separator date only
            "%m/%d/%Y %H:%M:%S",      # US format with time
            "%m/%d/%Y",               # US format date only
            "%d-%m-%Y %H:%M:%S",      # European format with time
            "%d-%m-%Y",               # European format date only
        ]
    
    # Try each format
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    
    # If no format worked, raise an error
    raise ParseError(
        source_file,
        line_number,
        f"Unable to parse date '{date_str}'. Tried formats: {', '.join(formats)}"
    )


def parse_iso_date(
    date_str: str,
    source_file: str = "",
    line_number: int = 0
) -> datetime:
    """Parse an ISO 8601 formatted date string.
    
    Handles common ISO 8601 variants including timezone information.
    
    Args:
        date_str: ISO 8601 date string
        source_file: Source file path for error reporting
        line_number: Line number for error reporting
        
    Returns:
        Parsed datetime object
        
    Raises:
        ParseError: If the date string is not valid ISO 8601 format
    """
    formats = [
        "%Y-%m-%d %H:%M:%S %z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ]
    return parse_date(date_str, formats, source_file, line_number)


# Unit conversion utilities

# Weight conversions
def pounds_to_kg(pounds: float) -> float:
    """Convert pounds to kilograms.
    
    Args:
        pounds: Weight in pounds
        
    Returns:
        Weight in kilograms
    """
    return pounds * 0.45359237


def kg_to_pounds(kg: float) -> float:
    """Convert kilograms to pounds.
    
    Args:
        kg: Weight in kilograms
        
    Returns:
        Weight in pounds
    """
    return kg / 0.45359237


# Distance conversions
def miles_to_km(miles: float) -> float:
    """Convert miles to kilometers.
    
    Args:
        miles: Distance in miles
        
    Returns:
        Distance in kilometers
    """
    return miles * 1.60934


def km_to_miles(km: float) -> float:
    """Convert kilometers to miles.
    
    Args:
        km: Distance in kilometers
        
    Returns:
        Distance in miles
    """
    return km / 1.60934


def meters_to_km(meters: float) -> float:
    """Convert meters to kilometers.
    
    Args:
        meters: Distance in meters
        
    Returns:
        Distance in kilometers
    """
    return meters / 1000.0


def km_to_meters(km: float) -> float:
    """Convert kilometers to meters.
    
    Args:
        km: Distance in kilometers
        
    Returns:
        Distance in meters
    """
    return km * 1000.0


# Temperature conversions
def fahrenheit_to_celsius(fahrenheit: float) -> float:
    """Convert Fahrenheit to Celsius.
    
    Args:
        fahrenheit: Temperature in Fahrenheit
        
    Returns:
        Temperature in Celsius
    """
    return (fahrenheit - 32) * 5 / 9


def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert Celsius to Fahrenheit.
    
    Args:
        celsius: Temperature in Celsius
        
    Returns:
        Temperature in Fahrenheit
    """
    return celsius * 9 / 5 + 32


# Time conversions
def seconds_to_minutes(seconds: float) -> float:
    """Convert seconds to minutes.
    
    Args:
        seconds: Time in seconds
        
    Returns:
        Time in minutes
    """
    return seconds / 60.0


def minutes_to_seconds(minutes: float) -> float:
    """Convert minutes to seconds.
    
    Args:
        minutes: Time in minutes
        
    Returns:
        Time in seconds
    """
    return minutes * 60.0


def hours_to_minutes(hours: float) -> float:
    """Convert hours to minutes.
    
    Args:
        hours: Time in hours
        
    Returns:
        Time in minutes
    """
    return hours * 60.0


def minutes_to_hours(minutes: float) -> float:
    """Convert minutes to hours.
    
    Args:
        minutes: Time in minutes
        
    Returns:
        Time in hours
    """
    return minutes / 60.0


# Data validation utilities

def validate_numeric(
    value: Union[str, int, float],
    field_name: str,
    source_file: str = "",
    line_number: int = 0,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
    allow_negative: bool = True
) -> float:
    """Validate and convert a value to a numeric type.
    
    Args:
        value: Value to validate and convert
        field_name: Name of the field being validated (for error messages)
        source_file: Source file path for error reporting
        line_number: Line number for error reporting
        min_value: Optional minimum allowed value
        max_value: Optional maximum allowed value
        allow_negative: Whether negative values are allowed
        
    Returns:
        Validated numeric value as float
        
    Raises:
        ParseError: If the value is not numeric or fails validation
    """
    # Try to convert to float
    try:
        numeric_value = float(value)
    except (ValueError, TypeError):
        raise ParseError(
            source_file,
            line_number,
            f"Invalid numeric value for {field_name}: '{value}'"
        )
    
    # Check for NaN or infinity
    if not isinstance(numeric_value, (int, float)) or numeric_value != numeric_value:
        raise ParseError(
            source_file,
            line_number,
            f"Invalid numeric value for {field_name}: NaN or infinity"
        )
    
    # Check negative values
    if not allow_negative and numeric_value < 0:
        raise ParseError(
            source_file,
            line_number,
            f"Negative value not allowed for {field_name}: {numeric_value}"
        )
    
    # Check min value
    if min_value is not None and numeric_value < min_value:
        raise ParseError(
            source_file,
            line_number,
            f"Value for {field_name} ({numeric_value}) is below minimum ({min_value})"
        )
    
    # Check max value
    if max_value is not None and numeric_value > max_value:
        raise ParseError(
            source_file,
            line_number,
            f"Value for {field_name} ({numeric_value}) exceeds maximum ({max_value})"
        )
    
    return numeric_value


def validate_string(
    value: Union[str, any],
    field_name: str,
    source_file: str = "",
    line_number: int = 0,
    allowed_values: Optional[list[str]] = None,
    min_length: Optional[int] = None,
    max_length: Optional[int] = None,
    allow_empty: bool = False
) -> str:
    """Validate a string value.
    
    Args:
        value: Value to validate
        field_name: Name of the field being validated (for error messages)
        source_file: Source file path for error reporting
        line_number: Line number for error reporting
        allowed_values: Optional list of allowed string values
        min_length: Optional minimum string length
        max_length: Optional maximum string length
        allow_empty: Whether empty strings are allowed
        
    Returns:
        Validated string value
        
    Raises:
        ParseError: If the value fails validation
    """
    # Convert to string
    str_value = str(value) if value is not None else ""
    
    # Check empty
    if not allow_empty and not str_value:
        raise ParseError(
            source_file,
            line_number,
            f"Empty value not allowed for {field_name}"
        )
    
    # Check length
    if min_length is not None and len(str_value) < min_length:
        raise ParseError(
            source_file,
            line_number,
            f"Value for {field_name} is too short (minimum {min_length} characters)"
        )
    
    if max_length is not None and len(str_value) > max_length:
        raise ParseError(
            source_file,
            line_number,
            f"Value for {field_name} is too long (maximum {max_length} characters)"
        )
    
    # Check allowed values
    if allowed_values is not None and str_value not in allowed_values:
        raise ParseError(
            source_file,
            line_number,
            f"Invalid value for {field_name}: '{str_value}'. "
            f"Allowed values: {', '.join(allowed_values)}"
        )
    
    return str_value


def validate_date_range(
    start_date: datetime,
    end_date: datetime,
    source_file: str = "",
    line_number: int = 0
) -> None:
    """Validate that a date range is valid (start <= end).
    
    Args:
        start_date: Start date
        end_date: End date
        source_file: Source file path for error reporting
        line_number: Line number for error reporting
        
    Raises:
        ParseError: If start_date is after end_date
    """
    if start_date > end_date:
        raise ParseError(
            source_file,
            line_number,
            f"Invalid date range: start_date ({start_date}) is after end_date ({end_date})"
        )


def normalize_metric_name(metric_name: str) -> str:
    """Normalize a metric name to a standard format.
    
    Converts metric names to lowercase with underscores, removing special characters.
    
    Args:
        metric_name: Original metric name
        
    Returns:
        Normalized metric name
        
    Examples:
        >>> normalize_metric_name("Heart Rate")
        'heart_rate'
        >>> normalize_metric_name("VO2 Max")
        'vo2_max'
        >>> normalize_metric_name("Body-Fat%")
        'body_fat_pct'
    """
    # Convert to lowercase
    normalized = metric_name.lower()
    
    # Replace common separators with underscores
    normalized = normalized.replace(" ", "_")
    normalized = normalized.replace("-", "_")
    normalized = normalized.replace(".", "_")
    
    # Handle percentage symbol
    normalized = normalized.replace("%", "_pct")
    
    # Remove any remaining special characters
    normalized = "".join(c if c.isalnum() or c == "_" else "" for c in normalized)
    
    # Remove duplicate underscores
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    
    # Remove leading/trailing underscores
    normalized = normalized.strip("_")
    
    return normalized
