"""Unit tests for configuration manager.

Tests cover:
- Valid configuration loading
- Invalid configuration validation (malformed YAML, invalid dates, missing files)
- Default configuration generation
"""

import pytest
from pathlib import Path
from datetime import datetime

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
from health_report.utils.errors import ConfigurationError


# Test fixtures directory
FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "test_data"


class TestConfigManagerLoad:
    """Tests for ConfigManager.load() method."""
    
    def test_load_valid_config(self):
        """Test loading a valid configuration file."""
        config_path = FIXTURES_DIR / "valid_config.yaml"
        config = ConfigManager.load(config_path)
        
        # Verify config structure
        assert isinstance(config, Config)
        assert isinstance(config.data_sources, dict)
        assert isinstance(config.date_range, DateRangeConfig)
        assert isinstance(config.output, OutputConfig)
        assert isinstance(config.sections, SectionsConfig)
        assert isinstance(config.visualization, VisualizationConfig)
        assert isinstance(config.logging, LoggingConfig)
        
        # Verify data sources
        assert "apple_health" in config.data_sources
        assert config.data_sources["apple_health"].enabled is True
        assert config.data_sources["apple_health"].zip_path == "data/exportar.zip"
        
        assert "fitbod" in config.data_sources
        assert config.data_sources["fitbod"].enabled is True
        assert config.data_sources["fitbod"].path == "data/WorkoutExport.csv"
        
        # Verify date range
        assert config.date_range.start == "2024-01-01"
        assert config.date_range.end == "2024-12-31"
        
        # Verify output
        assert config.output.directory == "./output"
        assert config.output.pdf_filename == "test_report.pdf"
        assert len(config.output.csv_exports) == 2
        
        # Verify sections
        assert len(config.sections.enabled) == 3
        assert "recovery_dashboard" in config.sections.enabled
        assert config.sections.order["recovery_dashboard"] == 1
        
        # Verify visualization
        assert config.visualization.dpi == 150
        assert config.visualization.compatibility_mode is False
        
        # Verify logging
        assert config.logging.level == "INFO"
        assert config.logging.file is None
    
    def test_load_nonexistent_config_returns_default(self):
        """Test that loading a nonexistent config file returns default config."""
        config_path = Path("nonexistent_config.yaml")
        config = ConfigManager.load(config_path)
        
        # Should return default config
        assert isinstance(config, Config)
        assert "apple_health" in config.data_sources
        assert "fitbod" in config.data_sources
    
    def test_load_none_path_returns_default(self):
        """Test that loading with None path returns default config."""
        config = ConfigManager.load(None)
        
        # Should return default config
        assert isinstance(config, Config)
        assert "apple_health" in config.data_sources
        assert "fitbod" in config.data_sources


class TestConfigManagerInvalidConfigs:
    """Tests for invalid configuration handling."""
    
    def test_load_malformed_yaml_raises_error(self):
        """Test that malformed YAML raises ConfigurationError."""
        config_path = FIXTURES_DIR / "invalid_yaml.yaml"
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigManager.load(config_path)
        
        assert "Invalid YAML syntax" in str(exc_info.value)
    
    def test_load_empty_config_raises_error(self):
        """Test that empty configuration file raises ConfigurationError."""
        config_path = FIXTURES_DIR / "empty_config.yaml"
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigManager.load(config_path)
        
        assert "Configuration file is empty" in str(exc_info.value)
    
    def test_load_missing_required_fields_raises_error(self):
        """Test that missing required fields raises ConfigurationError."""
        config_path = FIXTURES_DIR / "malformed_config.yaml"
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigManager.load(config_path)
        
        # Should raise error about missing required field
        assert "Missing required configuration field" in str(exc_info.value) or \
               "KeyError" in str(type(exc_info.value.__cause__))


class TestConfigManagerValidation:
    """Tests for configuration validation."""
    
    def test_validate_invalid_date_format(self):
        """Test validation catches invalid date format."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024/01/01", end="2024-12-31"),  # Wrong format
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "Invalid date format" in error_msg
    
    def test_validate_start_after_end_date(self):
        """Test validation catches start date after end date."""
        config_path = FIXTURES_DIR / "invalid_dates_config.yaml"
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigManager.load(config_path)
        
        assert "Start date" in str(exc_info.value)
        assert "must be before end date" in str(exc_info.value)
    
    def test_validate_missing_data_source_files(self):
        """Test validation catches missing data source files."""
        config_path = FIXTURES_DIR / "missing_files_config.yaml"
        
        with pytest.raises(ConfigurationError) as exc_info:
            ConfigManager.load(config_path)
        
        error_msg = str(exc_info.value)
        assert "does not exist" in error_msg
    
    def test_validate_invalid_section_name(self):
        """Test validation catches invalid section names."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(
                enabled=["invalid_section_name", "another_invalid"],
                order={}
            ),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "Invalid section name" in error_msg
        assert "invalid_section_name" in error_msg
    
    def test_validate_invalid_section_in_order(self):
        """Test validation catches invalid section names in order dict."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(
                enabled=[],
                order={"invalid_section": 1}
            ),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "Invalid section name in order" in error_msg
    
    def test_validate_invalid_log_level(self):
        """Test validation catches invalid log level."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INVALID_LEVEL", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "Invalid log level" in error_msg
        assert "INVALID_LEVEL" in error_msg
    
    def test_validate_negative_dpi(self):
        """Test validation catches negative DPI value."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=-100, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "DPI must be positive" in error_msg
    
    def test_validate_zero_dpi(self):
        """Test validation catches zero DPI value."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=0, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "DPI must be positive" in error_msg
    
    def test_validate_enabled_source_without_path(self):
        """Test validation catches enabled data source without path or zip_path."""
        config = Config(
            data_sources={
                "test_source": DataSourceConfig(enabled=True)  # No path or zip_path
            },
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is False
        assert error_msg is not None
        assert "has no path or zip_path specified" in error_msg


class TestConfigManagerDefaultConfig:
    """Tests for default configuration generation."""
    
    def test_default_config_structure(self):
        """Test that default config has correct structure."""
        config = ConfigManager._default_config()
        
        assert isinstance(config, Config)
        assert isinstance(config.data_sources, dict)
        assert isinstance(config.date_range, DateRangeConfig)
        assert isinstance(config.output, OutputConfig)
        assert isinstance(config.sections, SectionsConfig)
        assert isinstance(config.visualization, VisualizationConfig)
        assert isinstance(config.logging, LoggingConfig)
    
    def test_default_config_has_data_sources(self):
        """Test that default config includes expected data sources."""
        config = ConfigManager._default_config()
        
        assert "apple_health" in config.data_sources
        assert "fitbod" in config.data_sources
        
        # Apple Health should be enabled with zip path
        assert config.data_sources["apple_health"].enabled is True
        assert config.data_sources["apple_health"].zip_path is not None
        
        # Fitbod should be enabled with path
        assert config.data_sources["fitbod"].enabled is True
        assert config.data_sources["fitbod"].path is not None
    
    def test_default_config_date_range(self):
        """Test that default config has reasonable date range (last 365 days)."""
        config = ConfigManager._default_config()
        
        # Parse dates
        start_date = datetime.strptime(config.date_range.start, '%Y-%m-%d')
        end_date = datetime.strptime(config.date_range.end, '%Y-%m-%d')
        
        # Check that it's approximately 1 year range
        delta = (end_date - start_date).days
        assert 360 <= delta <= 370  # Allow some flexibility
        
        # End date should be close to today
        today = datetime.now()
        days_diff = abs((end_date - today).days)
        assert days_diff <= 1  # Within 1 day of today
    
    def test_default_config_has_all_sections(self):
        """Test that default config enables all report sections."""
        config = ConfigManager._default_config()
        
        expected_sections = [
            'recovery_dashboard',
            'sleep_analysis',
            'training_load',
            'body_composition',
            'strength_progression',
            'correlations',
            'running_form',
            'wellness',
            'workout_deepdive',
        ]
        
        assert len(config.sections.enabled) == len(expected_sections)
        for section in expected_sections:
            assert section in config.sections.enabled
    
    def test_default_config_section_order(self):
        """Test that default config has proper section ordering."""
        config = ConfigManager._default_config()
        
        # Check that all enabled sections have an order
        for section in config.sections.enabled:
            assert section in config.sections.order
            assert isinstance(config.sections.order[section], int)
            assert config.sections.order[section] > 0
    
    def test_default_config_output_settings(self):
        """Test that default config has reasonable output settings."""
        config = ConfigManager._default_config()
        
        assert config.output.directory == './output'
        assert config.output.pdf_filename == 'apple_health_report_v4.pdf'
        assert len(config.output.csv_exports) == 3
        assert 'apple_health_daily.csv' in config.output.csv_exports
    
    def test_default_config_visualization_settings(self):
        """Test that default config has reasonable visualization settings."""
        config = ConfigManager._default_config()
        
        assert config.visualization.dpi == 150
        assert config.visualization.compatibility_mode is False
    
    def test_default_config_logging_settings(self):
        """Test that default config has reasonable logging settings."""
        config = ConfigManager._default_config()
        
        assert config.logging.level == 'INFO'
        assert config.logging.file is None


class TestConfigManagerValidSections:
    """Tests for valid section names."""
    
    def test_valid_sections_constant(self):
        """Test that VALID_SECTIONS contains expected section names."""
        expected_sections = {
            'recovery_dashboard',
            'sleep_analysis',
            'training_load',
            'body_composition',
            'strength_progression',
            'correlations',
            'running_form',
            'wellness',
            'workout_deepdive',
        }
        
        assert ConfigManager.VALID_SECTIONS == expected_sections
    
    def test_valid_log_levels_constant(self):
        """Test that VALID_LOG_LEVELS contains expected log levels."""
        expected_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR'}
        
        assert ConfigManager.VALID_LOG_LEVELS == expected_levels


class TestConfigManagerEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_config_with_disabled_data_sources(self):
        """Test that disabled data sources don't require file validation."""
        config = Config(
            data_sources={
                "test_source": DataSourceConfig(
                    enabled=False,
                    path="nonexistent.csv"  # File doesn't exist but source is disabled
                )
            },
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        # Should be valid because source is disabled
        assert is_valid is True
        assert error_msg is None
    
    def test_config_with_empty_sections(self):
        """Test that config with no enabled sections is valid."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="INFO", file=None),
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        assert is_valid is True
        assert error_msg is None
    
    def test_config_with_case_insensitive_log_level(self):
        """Test that log level validation is case-insensitive."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start="2024-01-01", end="2024-12-31"),
            output=OutputConfig(directory="./output", pdf_filename="test.pdf", csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level="info", file=None),  # lowercase
        )
        
        is_valid, error_msg = ConfigManager.validate(config)
        
        # Should be valid because validation converts to uppercase
        assert is_valid is True
        assert error_msg is None
