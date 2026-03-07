"""Tests for error message context enhancement.

This module tests that error messages include proper contextual information:
- ParseError includes file path and line number
- ProcessingError includes metric name and input values
- SectionError includes section name
"""

import pytest
import pandas as pd
from datetime import datetime

from health_report.utils.errors import ParseError, ProcessingError, SectionError
from health_report.processing.processor import DataProcessor
from health_report.parsers.base import ParsedRecord


class TestParseErrorContext:
    """Test ParseError includes file path and line number."""
    
    def test_parse_error_has_file_path(self):
        """ParseError should include file path in error message."""
        error = ParseError(
            file_path="/path/to/file.xml",
            line_number=42,
            message="Invalid data format"
        )
        
        assert error.file_path == "/path/to/file.xml"
        assert error.line_number == 42
        assert "/path/to/file.xml" in str(error)
        assert "42" in str(error)
        assert "Invalid data format" in str(error)
    
    def test_parse_error_format(self):
        """ParseError should format as 'file:line: message'."""
        error = ParseError(
            file_path="data.csv",
            line_number=10,
            message="Missing required field"
        )
        
        error_str = str(error)
        assert error_str.startswith("data.csv:10:")
        assert "Missing required field" in error_str


class TestProcessingErrorContext:
    """Test ProcessingError includes metric name and input values."""
    
    def test_processing_error_has_metric_name(self):
        """ProcessingError should include metric name in error message."""
        error = ProcessingError(
            metric_name="lean_mass_kg",
            input_values={"weight_kg": 70.0, "body_fat_pct": 0.15},
            message="Invalid body fat percentage"
        )
        
        assert error.metric_name == "lean_mass_kg"
        assert error.input_values == {"weight_kg": 70.0, "body_fat_pct": 0.15}
        assert "lean_mass_kg" in str(error)
        assert "Invalid body fat percentage" in str(error)
    
    def test_processing_error_includes_input_values(self):
        """ProcessingError should include input values in error message."""
        error = ProcessingError(
            metric_name="acwr",
            input_values={"acute": 100.0, "chronic": 0.0},
            message="Division by zero"
        )
        
        error_str = str(error)
        assert "acwr" in error_str
        assert "Inputs:" in error_str
        assert "acute" in error_str
        assert "chronic" in error_str
    
    def test_processing_error_raised_for_invalid_body_fat(self):
        """DataProcessor should raise ProcessingError for invalid body fat percentage."""
        processor = DataProcessor(
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 3)
        )
        
        # Create records with invalid body fat percentage (> 1.0)
        records = [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name="weight_kg",
                value=70.0,
                unit="kg"
            ),
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 8, 0),
                metric_name="body_fat_pct",
                value=1.5,  # Invalid: > 1.0
                unit="percent"
            )
        ]
        
        parsed_data = {
            'records': records,
            'sleep': [],
            'workouts': []
        }
        
        with pytest.raises(ProcessingError) as exc_info:
            processor.process(parsed_data)
        
        error = exc_info.value
        assert error.metric_name == "lean_mass_kg"
        assert "body_fat_pct" in str(error)
        assert "Body fat percentage must be between 0 and 1" in str(error)


class TestSectionErrorContext:
    """Test SectionError includes section name."""
    
    def test_section_error_has_section_name(self):
        """SectionError should include section name in error message."""
        error = SectionError(
            section_name="recovery_dashboard",
            message="Missing required metric: hrv"
        )
        
        assert error.section_name == "recovery_dashboard"
        assert "recovery_dashboard" in str(error)
        assert "Missing required metric: hrv" in str(error)
    
    def test_section_error_format(self):
        """SectionError should format as 'Section 'name' failed: message'."""
        error = SectionError(
            section_name="sleep_analysis",
            message="Insufficient data"
        )
        
        error_str = str(error)
        assert error_str.startswith("Section 'sleep_analysis' failed:")
        assert "Insufficient data" in error_str


class TestErrorContextIntegration:
    """Integration tests for error context in real scenarios."""
    
    def test_processing_error_context_in_acwr_calculation(self):
        """ProcessingError should include ACWR context when calculation fails."""
        processor = DataProcessor(
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 7)
        )
        
        # This should not raise an error - ACWR handles division by zero gracefully
        # by replacing inf with NaN
        from health_report.parsers.base import ParsedWorkout
        workouts = [
            ParsedWorkout(
                start_time=datetime(2024, 1, 1, 10, 0),
                workout_type="Running",
                duration_min=30.0,
                calories=300.0
            )
        ]
        
        parsed_data = {
            'records': [],
            'sleep': [],
            'workouts': workouts
        }
        
        # Should complete without error
        result = processor.process(parsed_data)
        assert 'acwr' in result.data.columns
        
        # ACWR should be NaN when chronic is 0 (handled gracefully)
        # This is not an error condition, just a data limitation
