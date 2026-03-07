"""Configuration manager for loading and validating configuration.

This module provides the ConfigManager class which handles loading configuration
from YAML files, parsing it into structured Config objects, and validating the
configuration for correctness.
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import yaml

from .schema import (
    Config,
    DataSourceConfig,
    DateRangeConfig,
    OutputConfig,
    SectionsConfig,
    VisualizationConfig,
    LoggingConfig,
)
from ..utils.errors import ConfigurationError


class ConfigManager:
    """Manages configuration loading and validation."""
    
    # Valid section names that can be enabled
    VALID_SECTIONS = {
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
    
    # Valid log levels
    VALID_LOG_LEVELS = {'DEBUG', 'INFO', 'WARNING', 'ERROR'}
    
    @staticmethod
    def load(config_path: Optional[Path] = None) -> Config:
        """Load configuration from file or use defaults.
        
        Args:
            config_path: Path to YAML configuration file. If None or file doesn't exist,
                        returns default configuration.
        
        Returns:
            Config object with loaded or default configuration.
        
        Raises:
            ConfigurationError: If configuration file exists but is invalid.
        """
        if config_path and config_path.exists():
            try:
                with open(config_path) as f:
                    data = yaml.safe_load(f)
                
                if data is None:
                    raise ConfigurationError(["Configuration file is empty"])
                
                config = ConfigManager._parse_config(data)
                
                # Validate the loaded configuration
                is_valid, error_msg = ConfigManager.validate(config)
                if not is_valid:
                    raise ConfigurationError([error_msg])
                
                return config
            
            except yaml.YAMLError as e:
                raise ConfigurationError([f"Invalid YAML syntax: {e}"])
            except KeyError as e:
                raise ConfigurationError([f"Missing required configuration field: {e}"])
        
        else:
            return ConfigManager._default_config()

    @staticmethod
    def _parse_config(data: Dict) -> Config:
        """Parse configuration dictionary into Config object.
        
        Args:
            data: Dictionary loaded from YAML file.
        
        Returns:
            Config object with parsed configuration.
        
        Raises:
            KeyError: If required fields are missing.
        """
        # Parse data sources
        data_sources = {}
        for name, source_data in data.get('data_sources', {}).items():
            data_sources[name] = DataSourceConfig(
                enabled=source_data.get('enabled', False),
                path=source_data.get('path'),
                zip_path=source_data.get('zip_path'),
            )
        
        # Parse date range
        date_range_data = data['date_range']
        date_range = DateRangeConfig(
            start=date_range_data['start'],
            end=date_range_data['end'],
        )
        
        # Parse output configuration
        output_data = data['output']
        output = OutputConfig(
            directory=output_data['directory'],
            pdf_filename=output_data['pdf_filename'],
            csv_exports=output_data.get('csv_exports', []),
        )
        
        # Parse sections configuration
        sections_data = data.get('sections', {})
        sections = SectionsConfig(
            enabled=sections_data.get('enabled', []),
            order=sections_data.get('order', {}),
        )
        
        # Parse visualization configuration
        viz_data = data.get('visualization', {})
        visualization = VisualizationConfig(
            dpi=viz_data.get('dpi', 150),
            compatibility_mode=viz_data.get('compatibility_mode', False),
        )
        
        # Parse logging configuration
        log_data = data.get('logging', {})
        logging = LoggingConfig(
            level=log_data.get('level', 'INFO'),
            file=log_data.get('file'),
        )
        
        return Config(
            data_sources=data_sources,
            date_range=date_range,
            output=output,
            sections=sections,
            visualization=visualization,
            logging=logging,
        )

    @staticmethod
    def _default_config() -> Config:
        """Return default configuration matching current CLI behavior.
        
        Returns:
            Config object with sensible defaults.
        """
        # Calculate default date range (last 365 days)
        end_date = datetime.now()
        start_date = datetime(end_date.year - 1, end_date.month, end_date.day)
        
        return Config(
            data_sources={
                'apple_health': DataSourceConfig(
                    enabled=True,
                    zip_path='data/exportar.zip',
                ),
                'fitbod': DataSourceConfig(
                    enabled=True,
                    path='data/WorkoutExport.csv',
                ),
            },
            date_range=DateRangeConfig(
                start=start_date.strftime('%Y-%m-%d'),
                end=end_date.strftime('%Y-%m-%d'),
            ),
            output=OutputConfig(
                directory='./output',
                pdf_filename='apple_health_report_v4.pdf',
                csv_exports=[
                    'apple_health_daily.csv',
                    'fitbod_processed.csv',
                    'workouts_detailed.csv',
                ],
            ),
            sections=SectionsConfig(
                enabled=[
                    'recovery_dashboard',
                    'sleep_analysis',
                    'training_load',
                    'body_composition',
                    'strength_progression',
                    'correlations',
                    'running_form',
                    'wellness',
                    'workout_deepdive',
                ],
                order={
                    'recovery_dashboard': 1,
                    'sleep_analysis': 2,
                    'training_load': 3,
                    'body_composition': 4,
                    'strength_progression': 5,
                    'correlations': 6,
                    'running_form': 7,
                    'wellness': 8,
                    'workout_deepdive': 9,
                },
            ),
            visualization=VisualizationConfig(
                dpi=150,
                compatibility_mode=False,
            ),
            logging=LoggingConfig(
                level='INFO',
                file=None,
            ),
        )

    @staticmethod
    def validate(config: Config) -> Tuple[bool, Optional[str]]:
        """Validate configuration.
        
        Args:
            config: Config object to validate.
        
        Returns:
            Tuple of (is_valid, error_message). If valid, error_message is None.
        """
        errors = []
        
        # Validate date format and range
        try:
            start_date = datetime.strptime(config.date_range.start, '%Y-%m-%d')
            end_date = datetime.strptime(config.date_range.end, '%Y-%m-%d')
            
            if start_date > end_date:
                errors.append(f"Start date ({config.date_range.start}) must be before end date ({config.date_range.end})")
        
        except ValueError as e:
            errors.append(f"Invalid date format: {e}. Expected YYYY-MM-DD")
        
        # Validate data source paths exist
        for source_name, source_config in config.data_sources.items():
            if source_config.enabled:
                if source_config.path:
                    path = Path(source_config.path)
                    if not path.exists():
                        errors.append(f"Data source '{source_name}' path does not exist: {source_config.path}")
                
                elif source_config.zip_path:
                    zip_path = Path(source_config.zip_path)
                    if not zip_path.exists():
                        errors.append(f"Data source '{source_name}' zip_path does not exist: {source_config.zip_path}")
                
                else:
                    errors.append(f"Data source '{source_name}' is enabled but has no path or zip_path specified")
        
        # Validate section names
        for section_name in config.sections.enabled:
            if section_name not in ConfigManager.VALID_SECTIONS:
                errors.append(f"Invalid section name: '{section_name}'. Valid sections: {', '.join(sorted(ConfigManager.VALID_SECTIONS))}")
        
        # Validate section order references
        for section_name in config.sections.order.keys():
            if section_name not in ConfigManager.VALID_SECTIONS:
                errors.append(f"Invalid section name in order: '{section_name}'. Valid sections: {', '.join(sorted(ConfigManager.VALID_SECTIONS))}")
        
        # Validate log level
        if config.logging.level.upper() not in ConfigManager.VALID_LOG_LEVELS:
            errors.append(f"Invalid log level: '{config.logging.level}'. Valid levels: {', '.join(sorted(ConfigManager.VALID_LOG_LEVELS))}")
        
        # Validate output directory can be created
        output_dir = Path(config.output.directory)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            errors.append(f"Cannot create output directory '{config.output.directory}': {e}")
        
        # Validate DPI is positive
        if config.visualization.dpi <= 0:
            errors.append(f"DPI must be positive, got: {config.visualization.dpi}")
        
        if errors:
            return False, "\n".join(errors)
        
        return True, None
