#!/usr/bin/env python3
"""Command-line interface for the Health Report System.

This module provides the CLI entry point for the health report system,
supporting both legacy command-line arguments and new YAML configuration files.
It maintains backward compatibility with the original health-report.py script
while enabling the new modular architecture.

Usage:
    # Legacy mode (backward compatible)
    python cli.py --zip export.zip --fitbod fitbod.csv --start 2024-01-01 --end 2024-12-31 --out ./output
    
    # Configuration file mode
    python cli.py --config config.yaml
    
    # Mix of both (CLI args override config file)
    python cli.py --config config.yaml --start 2024-06-01 --end 2024-12-31
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from health_report.config.manager import ConfigManager
from health_report.config.schema import (
    Config,
    DataSourceConfig,
    DateRangeConfig,
    OutputConfig,
)
from health_report.utils.errors import ConfigurationError


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser.
    
    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog='health-report',
        description='Apple Health + Watch Ultra 2 + Fitbod Report v4 - Modular Architecture',
        epilog='For more information, see the documentation at https://github.com/yourusername/health-report',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    # Configuration file option (new in refactored version)
    parser.add_argument(
        '--config',
        type=Path,
        help='Path to YAML configuration file. If provided, other arguments override config file values.',
        metavar='FILE',
    )
    
    # Data source arguments (backward compatible)
    source_group = parser.add_mutually_exclusive_group()
    source_group.add_argument(
        '--zip',
        type=str,
        help='Apple Health export.zip file',
        metavar='FILE',
    )
    source_group.add_argument(
        '--xml',
        type=str,
        help='Extracted Apple Health export.xml file',
        metavar='FILE',
    )
    
    parser.add_argument(
        '--fitbod',
        type=str,
        help='Fitbod CSV export file (optional but recommended)',
        metavar='FILE',
    )
    
    # Date range arguments (backward compatible)
    parser.add_argument(
        '--start',
        type=str,
        help='Start date in YYYY-MM-DD format',
        metavar='DATE',
    )
    parser.add_argument(
        '--end',
        type=str,
        help='End date in YYYY-MM-DD format',
        metavar='DATE',
    )
    
    # Output arguments (backward compatible)
    parser.add_argument(
        '--out',
        type=str,
        default=None,
        help='Output directory (default: ./output)',
        metavar='DIR',
    )
    
    # Additional options
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level (default: INFO)',
        metavar='LEVEL',
    )
    
    parser.add_argument(
        '--compatibility-mode',
        action='store_true',
        help='Enable compatibility mode for byte-identical output with original system',
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 4.0.0 (modular architecture)',
    )
    
    return parser


def merge_config_with_args(config: Config, args: argparse.Namespace) -> Config:
    """Merge command-line arguments with configuration.
    
    Command-line arguments take precedence over configuration file values.
    
    Args:
        config: Base configuration (from file or defaults).
        args: Parsed command-line arguments.
    
    Returns:
        Merged Config object.
    """
    # Override data sources if CLI args provided
    if args.zip or args.xml:
        # Update Apple Health data source
        apple_health_config = config.data_sources.get('apple_health', DataSourceConfig(enabled=False))
        
        if args.zip:
            apple_health_config = DataSourceConfig(
                enabled=True,
                zip_path=args.zip,
                path=None,
            )
        elif args.xml:
            apple_health_config = DataSourceConfig(
                enabled=True,
                path=args.xml,
                zip_path=None,
            )
        
        config.data_sources['apple_health'] = apple_health_config
    
    if args.fitbod:
        # Update Fitbod data source
        config.data_sources['fitbod'] = DataSourceConfig(
            enabled=True,
            path=args.fitbod,
        )
    
    # Override date range if CLI args provided
    if args.start:
        config.date_range.start = args.start
    
    if args.end:
        config.date_range.end = args.end
    
    # Override output directory if CLI arg provided
    if args.out:
        config.output.directory = args.out
    
    # Override log level if CLI arg provided
    if args.log_level:
        config.logging.level = args.log_level
    
    # Override compatibility mode if CLI flag provided
    if args.compatibility_mode:
        config.visualization.compatibility_mode = True
    
    return config


def validate_cli_args(args: argparse.Namespace) -> Optional[str]:
    """Validate command-line arguments for backward compatibility.
    
    In legacy mode (no --config), --start and --end are required,
    and at least one data source (--zip or --xml) must be provided.
    
    Args:
        args: Parsed command-line arguments.
    
    Returns:
        Error message if validation fails, None otherwise.
    """
    # If config file is provided, validation happens in ConfigManager
    if args.config:
        return None
    
    # Legacy mode validation: require data source and date range
    if not (args.zip or args.xml):
        return "Error: Either --zip or --xml must be provided (or use --config)"
    
    if not args.start:
        return "Error: --start is required (or use --config)"
    
    if not args.end:
        return "Error: --end is required (or use --config)"
    
    # Validate date format
    try:
        start_date = datetime.strptime(args.start, '%Y-%m-%d')
        end_date = datetime.strptime(args.end, '%Y-%m-%d')
        
        if start_date > end_date:
            return f"Error: Start date ({args.start}) must be before end date ({args.end})"
    
    except ValueError as e:
        return f"Error: Invalid date format: {e}. Expected YYYY-MM-DD"
    
    return None


def load_configuration(args: argparse.Namespace) -> Config:
    """Load configuration from file or create from CLI arguments.
    
    Args:
        args: Parsed command-line arguments.
    
    Returns:
        Config object.
    
    Raises:
        ConfigurationError: If configuration is invalid.
    """
    # Load base configuration
    if args.config:
        # Load from config file
        config = ConfigManager.load(args.config)
    else:
        # Use defaults
        config = ConfigManager._default_config()
    
    # Merge CLI arguments (they take precedence)
    config = merge_config_with_args(config, args)
    
    # Validate final configuration
    is_valid, error_msg = ConfigManager.validate(config)
    if not is_valid:
        raise ConfigurationError([error_msg])
    
    return config


def main() -> int:
    """Main entry point for the CLI.
    
    Returns:
        Exit code (0 for success, non-zero for failure).
    """
    # Parse command-line arguments
    parser = create_parser()
    args = parser.parse_args()
    
    try:
        # Validate CLI arguments for backward compatibility
        error_msg = validate_cli_args(args)
        if error_msg:
            print(error_msg, file=sys.stderr)
            parser.print_help(sys.stderr)
            return 1
        
        # Load and merge configuration
        config = load_configuration(args)
        
        # Set up logging
        from health_report.utils.logging import setup_logging, get_logger
        log_file = Path(config.logging.file) if config.logging.file else None
        setup_logging(level=config.logging.level, log_file=log_file)
        logger = get_logger("CLI")
        
        logger.info("=" * 80)
        logger.info("Health Report System v4.0 - Modular Architecture")
        logger.info("=" * 80)
        logger.info(f"Date range: {config.date_range.start} to {config.date_range.end}")
        logger.info(f"Output directory: {config.output.directory}")
        
        # Parse date range
        start_date = datetime.strptime(config.date_range.start, '%Y-%m-%d')
        end_date = datetime.strptime(config.date_range.end, '%Y-%m-%d')
        
        # Create output directory
        output_dir = Path(config.output.directory)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Step 1: Initialize parser registry and register parsers
        logger.info("Initializing parsers...")
        from health_report.parsers.base import ParserRegistry
        from health_report.parsers.apple_health import AppleHealthParser
        from health_report.parsers.fitbod import FitbodParser
        
        parser_registry = ParserRegistry()
        parser_registry.register('apple_health', AppleHealthParser())
        parser_registry.register('fitbod', FitbodParser())
        logger.info(f"Registered parsers: {parser_registry.list_parsers()}")
        
        # Step 2: Parse data from all enabled sources
        logger.info("Parsing data from enabled sources...")
        parsed_sources = []
        
        for source_name, source_config in config.data_sources.items():
            if not source_config.enabled:
                logger.info(f"Skipping disabled source: {source_name}")
                continue
            
            parser = parser_registry.get(source_name)
            if not parser:
                logger.warning(f"No parser found for source: {source_name}")
                continue
            
            # Determine source path
            source_path = source_config.zip_path or source_config.path
            if not source_path:
                logger.warning(f"No path configured for source: {source_name}")
                continue
            
            # Validate source
            is_valid, error_msg = parser.validate(source_path)
            if not is_valid:
                logger.error(f"Validation failed for {source_name}: {error_msg}")
                continue
            
            # Parse data
            try:
                parsed_data = parser.parse(source_path, start_date, end_date)
                parsed_sources.append({
                    'name': source_name,
                    'priority': 1 if source_name == 'apple_health' else 2,
                    'data': parsed_data
                })
                logger.info(
                    f"Parsed {source_name}: "
                    f"{len(parsed_data.get('records', []))} records, "
                    f"{len(parsed_data.get('sleep', []))} sleep intervals, "
                    f"{len(parsed_data.get('workouts', []))} workouts"
                )
            except Exception as e:
                logger.error(f"Failed to parse {source_name}: {e}", exc_info=True)
                continue
        
        if not parsed_sources:
            logger.error("No data sources were successfully parsed")
            return 1
        
        # Step 3: Process data into daily metrics
        logger.info("Processing data into daily metrics...")
        from health_report.processing.processor import DataProcessor
        
        processor = DataProcessor(start_date, end_date)
        
        if len(parsed_sources) == 1:
            # Single source - use simple processing
            daily_metrics = processor.process(parsed_sources[0]['data'])
        else:
            # Multiple sources - use multi-source processing with conflict resolution
            daily_metrics = processor.process_multi_source(parsed_sources)
        
        logger.info(f"Processed {len(daily_metrics.data)} days of data")
        logger.info(f"Available metrics: {len(daily_metrics.data.columns)} columns")
        
        # Step 4: Export CSV files
        logger.info("Exporting CSV files...")
        for csv_filename in config.output.csv_exports:
            csv_path = output_dir / csv_filename
            try:
                daily_metrics.to_csv(csv_path)
                logger.info(f"Exported CSV: {csv_path}")
            except Exception as e:
                logger.error(f"Failed to export CSV {csv_filename}: {e}", exc_info=True)
        
        # Step 5: Initialize visualization engine
        logger.info("Initializing visualization engine...")
        from health_report.visualization.engine import VisualizationEngine
        from health_report.visualization.theme import VisualizationConfig
        
        viz_config = VisualizationConfig(
            dpi=config.visualization.dpi
        )
        viz_engine = VisualizationEngine(viz_config)
        logger.info("Visualization engine initialized")
        
        # Step 6: Initialize section registry and register sections
        logger.info("Registering report sections...")
        from health_report.reporting.generator import SectionRegistry
        from health_report.reporting.sections.recovery import RecoveryDashboardSection
        from health_report.reporting.sections.sleep import SleepAnalysisSection
        from health_report.reporting.sections.training import TrainingLoadSection
        from health_report.reporting.sections.body_comp import BodyCompositionSection
        from health_report.reporting.sections.strength import StrengthProgressionSection
        from health_report.reporting.sections.correlations import CorrelationsSection
        from health_report.reporting.sections.running import RunningFormSection
        from health_report.reporting.sections.wellness import WellnessSection
        from health_report.reporting.sections.workout import WorkoutDeepDiveSection
        from health_report.reporting.sections.progress import ProgressReportSection
        
        section_registry = SectionRegistry()
        
        # Register all sections
        all_sections = [
            RecoveryDashboardSection(),
            SleepAnalysisSection(),
            TrainingLoadSection(),
            BodyCompositionSection(),
            StrengthProgressionSection(),
            CorrelationsSection(),
            RunningFormSection(),
            WellnessSection(),
            WorkoutDeepDiveSection(),
            ProgressReportSection(),
        ]
        
        for section in all_sections:
            # Only register sections that are enabled in config
            if section.metadata.name in config.sections.enabled:
                section_registry.register(section)
                logger.info(f"Registered section: {section.metadata.name}")
        
        logger.info(f"Total sections registered: {len(section_registry.list_sections())}")
        
        # Step 7: Generate report
        logger.info("Generating report...")
        from health_report.reporting.generator import ReportGenerator
        
        report_generator = ReportGenerator(section_registry, viz_engine)
        
        # Prepare additional kwargs for sections (e.g., Fitbod data for strength section)
        kwargs = {}
        
        # If Fitbod was parsed, extract workout data for strength section
        for source in parsed_sources:
            if source['name'] == 'fitbod':
                # The strength section may need access to raw workout data
                kwargs['fitbod_workouts'] = source['data'].get('workouts', [])
        
        # Convert config to dict for report generator
        config_dict = {
            'data_sources': {k: v.__dict__ for k, v in config.data_sources.items()},
            'date_range': {'start': config.date_range.start, 'end': config.date_range.end},
            'output': {
                'directory': config.output.directory,
                'pdf_filename': config.output.pdf_filename,
                'csv_exports': config.output.csv_exports,
            },
            'sections': {
                'enabled': config.sections.enabled,
                'order': config.sections.order,
            },
            'visualization': {
                'dpi': config.visualization.dpi,
                'compatibility_mode': config.visualization.compatibility_mode,
            },
            'logging': {
                'level': config.logging.level,
                'file': config.logging.file,
            },
        }
        
        # Generate the report
        try:
            pdf_path = report_generator.generate(
                daily_metrics=daily_metrics,
                output_dir=output_dir,
                config=config_dict,
                **kwargs
            )
            logger.info(f"Report generated successfully: {pdf_path}")
        except Exception as e:
            logger.error(f"Failed to generate report: {e}", exc_info=True)
            return 1
        
        # Success!
        logger.info("=" * 80)
        logger.info("Report generation completed successfully!")
        logger.info(f"Output: {pdf_path}")
        logger.info("=" * 80)
        
        return 0
    
    except ConfigurationError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1
    
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
