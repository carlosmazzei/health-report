"""Unit tests for the CLI module.

Tests the command-line interface including argument parsing, configuration
loading, and backward compatibility with the original health-report.py script.
"""

import argparse
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import tempfile
import yaml

from cli import (
    create_parser,
    merge_config_with_args,
    validate_cli_args,
    load_configuration,
)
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


class TestCreateParser:
    """Tests for create_parser function."""
    
    def test_parser_creation(self):
        """Test that parser is created with correct arguments."""
        parser = create_parser()
        
        assert parser.prog == 'health-report'
        assert 'Apple Health' in parser.description
    
    def test_parser_has_config_argument(self):
        """Test that parser has --config argument."""
        parser = create_parser()
        
        # Parse with config argument
        args = parser.parse_args(['--config', 'config.yaml', '--start', '2024-01-01', '--end', '2024-12-31'])
        assert args.config == Path('config.yaml')
    
    def test_parser_has_legacy_arguments(self):
        """Test that parser has all legacy arguments from health-report.py."""
        parser = create_parser()
        
        # Parse with legacy arguments
        args = parser.parse_args([
            '--zip', 'export.zip',
            '--fitbod', 'fitbod.csv',
            '--start', '2024-01-01',
            '--end', '2024-12-31',
            '--out', './output',
        ])
        
        assert args.zip == 'export.zip'
        assert args.fitbod == 'fitbod.csv'
        assert args.start == '2024-01-01'
        assert args.end == '2024-12-31'
        assert args.out == './output'
    
    def test_parser_zip_xml_mutually_exclusive(self):
        """Test that --zip and --xml are mutually exclusive."""
        parser = create_parser()
        
        # Should raise error when both provided
        with pytest.raises(SystemExit):
            parser.parse_args([
                '--zip', 'export.zip',
                '--xml', 'export.xml',
                '--start', '2024-01-01',
                '--end', '2024-12-31',
            ])
    
    def test_parser_has_optional_arguments(self):
        """Test that parser has optional arguments."""
        parser = create_parser()
        
        args = parser.parse_args([
            '--config', 'config.yaml',
            '--start', '2024-01-01',
            '--end', '2024-12-31',
            '--log-level', 'DEBUG',
            '--compatibility-mode',
        ])
        
        assert args.log_level == 'DEBUG'
        assert args.compatibility_mode is True


class TestMergeConfigWithArgs:
    """Tests for merge_config_with_args function."""
    
    def test_merge_zip_argument(self):
        """Test that --zip argument overrides config."""
        config = Config(
            data_sources={
                'apple_health': DataSourceConfig(enabled=False),
            },
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.data_sources['apple_health'].enabled is True
        assert merged.data_sources['apple_health'].zip_path == 'export.zip'
        assert merged.data_sources['apple_health'].path is None
    
    def test_merge_xml_argument(self):
        """Test that --xml argument overrides config."""
        config = Config(
            data_sources={
                'apple_health': DataSourceConfig(enabled=False),
            },
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml='export.xml',
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.data_sources['apple_health'].enabled is True
        assert merged.data_sources['apple_health'].path == 'export.xml'
        assert merged.data_sources['apple_health'].zip_path is None
    
    def test_merge_fitbod_argument(self):
        """Test that --fitbod argument overrides config."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod='fitbod.csv',
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.data_sources['fitbod'].enabled is True
        assert merged.data_sources['fitbod'].path == 'fitbod.csv'
    
    def test_merge_date_range_arguments(self):
        """Test that --start and --end arguments override config."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod=None,
            start='2024-06-01',
            end='2024-12-31',
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.date_range.start == '2024-06-01'
        assert merged.date_range.end == '2024-12-31'
    
    def test_merge_output_argument(self):
        """Test that --out argument overrides config."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out='./custom_output',
            log_level=None,
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.output.directory == './custom_output'
    
    def test_merge_log_level_argument(self):
        """Test that --log-level argument overrides config."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level='DEBUG',
            compatibility_mode=False,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.logging.level == 'DEBUG'
    
    def test_merge_compatibility_mode_argument(self):
        """Test that --compatibility-mode argument overrides config."""
        config = Config(
            data_sources={},
            date_range=DateRangeConfig(start='2024-01-01', end='2024-12-31'),
            output=OutputConfig(directory='./output', pdf_filename='report.pdf', csv_exports=[]),
            sections=SectionsConfig(enabled=[], order={}),
            visualization=VisualizationConfig(dpi=150, compatibility_mode=False),
            logging=LoggingConfig(level='INFO', file=None),
        )
        
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=True,
        )
        
        merged = merge_config_with_args(config, args)
        
        assert merged.visualization.compatibility_mode is True


class TestValidateCliArgs:
    """Tests for validate_cli_args function."""
    
    def test_validate_with_config_file(self):
        """Test that validation passes when config file is provided."""
        args = argparse.Namespace(
            config=Path('config.yaml'),
            zip=None,
            xml=None,
            start=None,
            end=None,
        )
        
        error = validate_cli_args(args)
        assert error is None
    
    def test_validate_legacy_mode_missing_data_source(self):
        """Test that validation fails when no data source provided in legacy mode."""
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            start='2024-01-01',
            end='2024-12-31',
        )
        
        error = validate_cli_args(args)
        assert error is not None
        assert '--zip or --xml must be provided' in error
    
    def test_validate_legacy_mode_missing_start_date(self):
        """Test that validation fails when start date missing in legacy mode."""
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            start=None,
            end='2024-12-31',
        )
        
        error = validate_cli_args(args)
        assert error is not None
        assert '--start is required' in error
    
    def test_validate_legacy_mode_missing_end_date(self):
        """Test that validation fails when end date missing in legacy mode."""
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            start='2024-01-01',
            end=None,
        )
        
        error = validate_cli_args(args)
        assert error is not None
        assert '--end is required' in error
    
    def test_validate_legacy_mode_invalid_date_format(self):
        """Test that validation fails with invalid date format."""
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            start='01-01-2024',  # Wrong format
            end='2024-12-31',
        )
        
        error = validate_cli_args(args)
        assert error is not None
        assert 'Invalid date format' in error
    
    def test_validate_legacy_mode_start_after_end(self):
        """Test that validation fails when start date is after end date."""
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            start='2024-12-31',
            end='2024-01-01',
        )
        
        error = validate_cli_args(args)
        assert error is not None
        assert 'must be before' in error
    
    def test_validate_legacy_mode_success(self):
        """Test that validation passes with valid legacy arguments."""
        args = argparse.Namespace(
            config=None,
            zip='export.zip',
            xml=None,
            start='2024-01-01',
            end='2024-12-31',
        )
        
        error = validate_cli_args(args)
        assert error is None


class TestLoadConfiguration:
    """Tests for load_configuration function."""
    
    def test_load_from_config_file(self, tmp_path):
        """Test loading configuration from YAML file."""
        # Create a temporary data file
        data_file = tmp_path / "export.zip"
        data_file.touch()
        
        # Create a temporary config file
        config_file = tmp_path / "config.yaml"
        config_data = {
            'data_sources': {
                'apple_health': {
                    'enabled': True,
                    'zip_path': str(data_file),
                },
            },
            'date_range': {
                'start': '2024-01-01',
                'end': '2024-12-31',
            },
            'output': {
                'directory': str(tmp_path / 'output'),
                'pdf_filename': 'report.pdf',
                'csv_exports': [],
            },
        }
        
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        args = argparse.Namespace(
            config=config_file,
            zip=None,
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        config = load_configuration(args)
        
        assert config.data_sources['apple_health'].enabled is True
        assert config.data_sources['apple_health'].zip_path == str(data_file)
        assert config.date_range.start == '2024-01-01'
        assert config.date_range.end == '2024-12-31'
    
    def test_load_with_cli_override(self, tmp_path):
        """Test that CLI arguments override config file values."""
        # Create a temporary data file
        data_file = tmp_path / "export.zip"
        data_file.touch()
        
        # Create a temporary config file
        config_file = tmp_path / "config.yaml"
        config_data = {
            'data_sources': {
                'apple_health': {
                    'enabled': True,
                    'zip_path': str(data_file),
                },
            },
            'date_range': {
                'start': '2024-01-01',
                'end': '2024-12-31',
            },
            'output': {
                'directory': str(tmp_path / 'output'),
                'pdf_filename': 'report.pdf',
                'csv_exports': [],
            },
        }
        
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        args = argparse.Namespace(
            config=config_file,
            zip=None,
            xml=None,
            fitbod=None,
            start='2024-06-01',  # Override start date
            end=None,
            out=str(tmp_path / 'custom_output'),  # Override output directory
            log_level=None,
            compatibility_mode=False,
        )
        
        config = load_configuration(args)
        
        assert config.date_range.start == '2024-06-01'  # Overridden
        assert config.date_range.end == '2024-12-31'  # From config file
        assert config.output.directory == str(tmp_path / 'custom_output')  # Overridden
    
    def test_load_without_config_file(self):
        """Test loading default configuration when no config file provided."""
        args = argparse.Namespace(
            config=None,
            zip=None,
            xml=None,
            fitbod=None,
            start=None,
            end=None,
            out=None,
            log_level=None,
            compatibility_mode=False,
        )
        
        config = load_configuration(args)
        
        # Should have default values
        assert config.output.directory == './output'
        assert config.visualization.dpi == 150
        assert config.logging.level == 'INFO'


class TestBackwardCompatibility:
    """Tests for backward compatibility with health-report.py."""
    
    def test_legacy_zip_mode(self):
        """Test that legacy --zip mode works."""
        parser = create_parser()
        args = parser.parse_args([
            '--zip', 'export.zip',
            '--start', '2024-01-01',
            '--end', '2024-12-31',
        ])
        
        assert args.zip == 'export.zip'
        assert args.start == '2024-01-01'
        assert args.end == '2024-12-31'
        
        # Validation should pass
        error = validate_cli_args(args)
        assert error is None
    
    def test_legacy_xml_mode(self):
        """Test that legacy --xml mode works."""
        parser = create_parser()
        args = parser.parse_args([
            '--xml', 'export.xml',
            '--start', '2024-01-01',
            '--end', '2024-12-31',
        ])
        
        assert args.xml == 'export.xml'
        assert args.start == '2024-01-01'
        assert args.end == '2024-12-31'
        
        # Validation should pass
        error = validate_cli_args(args)
        assert error is None
    
    def test_legacy_with_fitbod(self):
        """Test that legacy mode with Fitbod works."""
        parser = create_parser()
        args = parser.parse_args([
            '--zip', 'export.zip',
            '--fitbod', 'fitbod.csv',
            '--start', '2024-01-01',
            '--end', '2024-12-31',
            '--out', './output',
        ])
        
        assert args.zip == 'export.zip'
        assert args.fitbod == 'fitbod.csv'
        assert args.start == '2024-01-01'
        assert args.end == '2024-12-31'
        assert args.out == './output'
        
        # Validation should pass
        error = validate_cli_args(args)
        assert error is None
