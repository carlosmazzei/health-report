"""Custom exception hierarchy for health report system."""

from typing import Dict, List, Optional


class HealthReportError(Exception):
    """Base exception for all health report errors."""
    pass


class ParseError(HealthReportError):
    """Error during data parsing."""
    
    def __init__(self, file_path: str, line_number: int, message: str):
        self.file_path = file_path
        self.line_number = line_number
        super().__init__(f"{file_path}:{line_number}: {message}")


class ProcessingError(HealthReportError):
    """Error during data processing."""
    
    def __init__(self, metric_name: str, input_values: Dict, message: str):
        self.metric_name = metric_name
        self.input_values = input_values
        super().__init__(
            f"Error computing {metric_name}: {message}\nInputs: {input_values}"
        )


class VisualizationError(HealthReportError):
    """Error during visualization generation."""
    pass


class ConfigurationError(HealthReportError):
    """Error in configuration."""
    
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__(
            "Configuration validation failed:\n" + 
            "\n".join(f"  - {e}" for e in errors)
        )


class SectionError(HealthReportError):
    """Error during report section generation."""
    
    def __init__(self, section_name: str, message: str):
        self.section_name = section_name
        super().__init__(f"Section '{section_name}' failed: {message}")
