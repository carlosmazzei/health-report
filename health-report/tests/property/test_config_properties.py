"""Property-based tests for configuration manager.

This module contains property-based tests using Hypothesis to verify
universal properties of the configuration system across all possible inputs.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from datetime import datetime, timedelta
from pathlib import Path

from health_report.config.manager import ConfigManager
from health_report.config.schema import (
    Config,
    DataSourceConfig,
    DateRangeConfig,
    OutputConfig,
    SectionsConfig,
    VisualizationConfig,
    LoggingConfig,
)


# Hypothesis strategies for generating test data

@st.composite
def valid_date_string(draw):
    """Generate a valid date string in YYYY-MM-DD format."""
    year = draw(st.integers(min_value=2000, max_value=2030))
    month = draw(st.integers(min_value=1, max_value=12))
    day = draw(st.integers(min_value=1, max_value=28))  # Safe for all months
    return f"{year:04d}-{month:02d}-{day:02d}"


@st.composite
def invalid_date_string(draw):
    """Generate an invalid date string that strptime will reject."""
    # Various invalid date formats that strptime will actually reject
    invalid_formats = [
        st.just("2024/01/01"),  # Wrong separator
        st.just("01-01-2024"),  # Wrong order
        st.just("2024-13-01"),  # Invalid month
        st.just("2024-01-32"),  # Invalid day
        st.just("not-a-date"),  # Completely invalid
        st.just(""),            # Empty string
        st.just("2024-02-30"),  # Invalid day for February
        st.just("2024-00-01"),  # Invalid month (0)
        st.just("2024-01-00"),  # Invalid day (0)
    ]
    return draw(st.one_of(invalid_formats))


@st.composite
def invalid_section_name(draw):
    """Generate an invalid section name."""
    # Generate strings that are NOT in VALID_SECTIONS
    invalid_names = [
        st.text(min_size=1, max_size=50).filter(
            lambda x: x not in ConfigManager.VALID_SECTIONS
        ),
        st.just("invalid_section"),
        st.just("nonexistent_section"),
        st.just(""),
        st.just("123"),
        st.just("section with spaces"),
    ]
    return draw(st.one_of(invalid_names))


@st.composite
def invalid_log_level(draw):
    """Generate an invalid log level."""
    # Generate strings that are NOT in VALID_LOG_LEVELS
    invalid_levels = [
        st.text(min_size=1, max_size=20).filter(
            lambda x: x.upper() not in ConfigManager.VALID_LOG_LEVELS
        ),
        st.just("INVALID"),
        st.just("TRACE"),
        st.just("CRITICAL"),
        st.just(""),
        st.just("123"),
    ]
    return draw(st.one_of(invalid_levels))


@st.composite
def nonexistent_file_path(draw):
    """Generate a file path that doesn't exist."""
    # Generate random paths that are unlikely to exist
    random_name = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')),
        min_size=10,
        max_size=30
    ))
    extension = draw(st.sampled_from(['.csv', '.xml', '.zip', '.txt']))
    return f"/nonexistent/path/{random_name}{extension}"


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    start_date=invalid_date_string(),
    end_date=valid_date_string(),
)
@settings(max_examples=100)
def test_invalid_date_format_returns_error(start_date, end_date):
    """**Validates: Requirements 8.4**
    
    For any configuration with invalid date format, validation should return
    descriptive error message about the date format issue.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start=start_date, end=end_date),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention date format
    assert "date" in error_msg.lower() or "format" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    start_date=valid_date_string(),
    end_date=valid_date_string(),
)
@settings(max_examples=100)
def test_start_after_end_date_returns_error(start_date, end_date):
    """**Validates: Requirements 8.4**
    
    For any configuration where start date is after end date, validation
    should return descriptive error message.
    """
    # Ensure start is actually after end
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
    assume(start_dt > end_dt)
    
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start=start_date, end=end_date),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention start/end date relationship
    assert "start" in error_msg.lower() and "end" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    file_path=nonexistent_file_path(),
    use_zip=st.booleans(),
)
@settings(max_examples=100)
def test_nonexistent_file_path_returns_error(file_path, use_zip):
    """**Validates: Requirements 8.4**
    
    For any configuration with non-existent file paths for enabled data sources,
    validation should return descriptive error message listing the missing file.
    """
    # Ensure the path doesn't exist
    assume(not Path(file_path).exists())
    
    if use_zip:
        data_source = DataSourceConfig(enabled=True, zip_path=file_path)
    else:
        data_source = DataSourceConfig(enabled=True, path=file_path)
    
    config = Config(
        data_sources={"test_source": data_source},
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention the file doesn't exist
    assert "does not exist" in error_msg.lower() or "not exist" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    section_names=st.lists(invalid_section_name(), min_size=1, max_size=5, unique=True),
)
@settings(max_examples=100)
def test_invalid_section_names_return_error(section_names):
    """**Validates: Requirements 8.4**
    
    For any configuration with invalid section names, validation should return
    descriptive error message listing the invalid section names.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=section_names, order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention invalid section
    assert "section" in error_msg.lower() and "invalid" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    section_name=invalid_section_name(),
    order_value=st.integers(min_value=1, max_value=100),
)
@settings(max_examples=100)
def test_invalid_section_in_order_returns_error(section_name, order_value):
    """**Validates: Requirements 8.4**
    
    For any configuration with invalid section names in the order dict,
    validation should return descriptive error message.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={section_name: order_value}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention invalid section in order
    assert "section" in error_msg.lower() and ("order" in error_msg.lower() or "invalid" in error_msg.lower())


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    log_level=invalid_log_level(),
)
@settings(max_examples=100)
def test_invalid_log_level_returns_error(log_level):
    """**Validates: Requirements 8.4**
    
    For any configuration with invalid log level, validation should return
    descriptive error message about the invalid log level.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level=log_level, file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention log level
    assert "log level" in error_msg.lower() or "level" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    dpi=st.integers(max_value=0),
)
@settings(max_examples=100)
def test_non_positive_dpi_returns_error(dpi):
    """**Validates: Requirements 8.4**
    
    For any configuration with non-positive DPI value, validation should return
    descriptive error message about the DPI requirement.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=dpi, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention DPI
    assert "dpi" in error_msg.lower() and "positive" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    source_name=st.text(min_size=1, max_size=20),
)
@settings(max_examples=100)
def test_enabled_source_without_path_returns_error(source_name):
    """**Validates: Requirements 8.4**
    
    For any configuration with enabled data source that has neither path nor zip_path,
    validation should return descriptive error message.
    """
    config = Config(
        data_sources={
            source_name: DataSourceConfig(enabled=True)  # No path or zip_path
        },
        date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=[], order={}),
        visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
        logging=LoggingConfig(level="INFO", file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    # Error message should mention missing path
    assert "path" in error_msg.lower() or "zip_path" in error_msg.lower()


# Feature: architecture-refactor, Property 11: Configuration Validation
@given(
    # Generate multiple types of errors simultaneously
    start_date=invalid_date_string(),
    section_names=st.lists(invalid_section_name(), min_size=1, max_size=3, unique=True),
    log_level=invalid_log_level(),
    dpi=st.integers(max_value=0),
)
@settings(max_examples=50)
def test_multiple_errors_all_reported(start_date, section_names, log_level, dpi):
    """**Validates: Requirements 8.4**
    
    For any configuration with multiple validation errors, validation should return
    descriptive error message listing ALL issues found, not just the first one.
    """
    config = Config(
        data_sources={},
        date_range=DateRangeConfig(start=start_date, end="2024-12-31"),
        output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
        sections=SectionsConfig(enabled=section_names, order={}),
        visualization=VisualizationConfig(dpi=dpi, compatibility_mode=False),
        logging=LoggingConfig(level=log_level, file=None),
    )
    
    is_valid, error_msg = ConfigManager.validate(config)
    
    # Should be invalid
    assert is_valid is False
    assert error_msg is not None
    
    # Error message should contain multiple error indicators
    # We expect at least 2 different types of errors to be mentioned
    error_indicators = 0
    
    if "date" in error_msg.lower() or "format" in error_msg.lower():
        error_indicators += 1
    
    if "section" in error_msg.lower():
        error_indicators += 1
    
    if "log level" in error_msg.lower() or "level" in error_msg.lower():
        error_indicators += 1
    
    if "dpi" in error_msg.lower():
        error_indicators += 1
    
    # Should report multiple errors (at least 2 out of 4 possible)
    assert error_indicators >= 2, f"Expected multiple errors reported, but only found {error_indicators} error types in: {error_msg}"
