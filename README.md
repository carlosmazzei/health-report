# Health Report System

> A modular, extensible system for generating comprehensive health and fitness reports from Apple Health, Fitbod, and other wearable device data.

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-657%20passing-brightgreen.svg)](tests/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Overview

The Health Report System transforms raw health data from multiple sources into beautiful, comprehensive PDF reports with detailed visualizations and insights. Built with a modular, plugin-based architecture, it's easy to extend with new data sources and custom report sections.

### Key Features

- **Multi-Source Data Integration**: Combine data from Apple Health, Fitbod, and other devices
- **Comprehensive Metrics**: Track 50+ health metrics including vitals, sleep, activity, body composition, and workout performance
- **Beautiful Visualizations**: Generate professional charts and graphs with consistent styling
- **Modular Architecture**: Plugin-based system for easy extensibility
- **Backward Compatible**: Maintains compatibility with the original monolithic system
- **Well Tested**: 657 tests including property-based testing for correctness guarantees
- **Fully Documented**: Comprehensive guides for users and developers

### What's New in v4.0

The system has been completely refactored from a monolithic 3,800-line script into a modular architecture:

- ✅ **Modular Design**: Separated into 7 packages (config, parsers, processing, visualization, reporting, utils, cli)
- ✅ **Plugin System**: Easy to add new data sources and report sections
- ✅ **YAML Configuration**: Manage settings with configuration files
- ✅ **Comprehensive Testing**: 508 unit tests + 149 property-based tests
- ✅ **Developer Guides**: Step-by-step documentation for extending the system
- ✅ **Example Implementations**: Working examples for custom parsers and sections

See the [Migration Guide](docs/MIGRATION_GUIDE.md) for details on transitioning from v3.x.

## Quick Start

### Prerequisites

- Python 3.13 or higher
- Apple Health export (ZIP or XML)
- Fitbod export (CSV) - optional but recommended

### Installation

```bash
# Clone the repository
git clone https://github.com/carlosmazzei/health-report.git
cd health-report

# Install dependencies using uv (recommended)
uv sync

# Or using pip
pip install -e .
```

### Basic Usage

#### Option 1: Command Line (Legacy Mode)

```bash
python cli.py \
    --zip data/export.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --out ./output
```

#### Option 2: Configuration File (Recommended)

1. Copy the sample configuration:
```bash
cp config_sample.yaml my_config.yaml
```

2. Edit `my_config.yaml` with your settings:
```yaml
data_sources:
  apple_health:
    enabled: true
    zip_path: "data/export.zip"
  
  fitbod:
    enabled: true
    path: "data/WorkoutExport.csv"

date_range:
  start: "2024-01-01"
  end: "2024-12-31"

output:
  directory: "./output"
  pdf_filename: "health_report.pdf"
```

3. Run the report generator:
```bash
python cli.py --config my_config.yaml
```

### Output

The system generates:
- **PDF Report**: Multi-page report with visualizations and insights
- **CSV Files**: Daily metrics exported for further analysis
- **Section Images**: Individual PNG files for each report section

## Supported Data Sources

### Built-in Support

- **Apple Health**: XML/ZIP exports from the Apple Health app
  - Vitals (heart rate, HRV, VO2 max, SpO2, respiratory rate)
  - Body composition (weight, body fat, lean mass, muscle mass)
  - Activity (steps, calories, distance, flights)
  - Sleep (stages, efficiency, duration)
  - Workouts (type, duration, calories, distance, stats)
  - Running form (power, cadence, stride, vertical oscillation, ground contact time)
  - Wellness (noise exposure, daylight, mindfulness)

- **Fitbod**: CSV exports from the Fitbod workout tracking app
  - Exercise history
  - Sets, reps, and weights
  - Workout volume and progression

### Adding New Data Sources

The plugin architecture makes it easy to add support for new devices:

- **Garmin Connect** - See [example implementation](health_report/parsers/garmin_example.py)
- **Oura Ring** - Follow the [parser development guide](docs/CUSTOM_PARSER_GUIDE.md)
- **Whoop** - Use the same parser interface
- **Any other device** - Implement the `DataParser` interface

See the [Custom Parser Guide](docs/CUSTOM_PARSER_GUIDE.md) for step-by-step instructions.

## Report Sections

The system generates 9 comprehensive report sections:

1. **Recovery Dashboard**: RHR, HRV, VO2 max, wrist temperature, HR recovery
2. **Sleep Analysis**: Sleep stages, efficiency, duration trends
3. **Training Load**: ACWR (Acute:Chronic Workload Ratio), workout volume
4. **Body Composition**: Weight, body fat, lean mass, segmental composition
5. **Strength Progression**: Exercise progression from Fitbod data
6. **Correlations**: Metric correlation analysis and scatter plots
7. **Running Form**: Running power, cadence, stride, vertical oscillation, GCT
8. **Wellness**: SpO2, respiratory rate, noise exposure, daylight, mindfulness
9. **Workout Deep Dive**: Detailed workout analysis and statistics

### Adding Custom Sections

Create your own report sections to analyze specific metrics:

```python
from health_report.reporting.sections.base import ReportSection, SectionMetadata

class HydrationSection(ReportSection):
    @property
    def metadata(self):
        return SectionMetadata(
            name="hydration",
            title="Hydration Analysis",
            order=10,
            required_metrics=["water_intake_l"]
        )
    
    def can_generate(self, daily_metrics, **kwargs):
        return "water_intake_l" in daily_metrics.data.columns
    
    def generate(self, daily_metrics, viz_engine, output_dir, **kwargs):
        # Your visualization logic here
        pass
```

See the [Custom Section Guide](docs/CUSTOM_SECTION_GUIDE.md) and [example implementation](health_report/reporting/sections/hydration_example.py).

## Architecture

The system uses a modular, plugin-based architecture with clear separation of concerns:

```
┌─────────────────┐
│   CLI / Config  │
└────────┬────────┘
         │
    ┌────▼────┐
    │ Parsers │ ──► Apple Health, Fitbod, Custom Parsers
    └────┬────┘
         │
    ┌────▼────────┐
    │  Processor  │ ──► Daily Aggregation, Derived Metrics
    └────┬────────┘
         │
    ┌────▼──────────────┐
    │  Visualization    │ ──► Charts, Plots, Themes
    └────┬──────────────┘
         │
    ┌────▼────────────────┐
    │  Report Generator   │ ──► Section Orchestration
    └────┬────────────────┘
         │
    ┌────▼──────────┐
    │  PDF Builder  │ ──► Final Report Assembly
    └───────────────┘
```

### Module Structure

```
health_report/
├── config/              # Configuration management
├── parsers/             # Data source parsers (Apple Health, Fitbod, etc.)
├── processing/          # Data aggregation and transformation
├── visualization/       # Chart generation and styling
├── reporting/           # Report sections and PDF assembly
│   └── sections/        # Individual report sections
└── utils/               # Shared utilities (logging, errors)
```

See the [Architecture Overview](docs/ARCHITECTURE.md) for detailed design documentation.

## Configuration

### Configuration File Structure

```yaml
data_sources:
  apple_health:
    enabled: true
    zip_path: "data/export.zip"  # or path: "data/export.xml"
  
  fitbod:
    enabled: true
    path: "data/WorkoutExport.csv"

date_range:
  start: "2024-01-01"
  end: "2024-12-31"

output:
  directory: "./output"
  pdf_filename: "health_report.pdf"
  csv_exports:
    - "daily_metrics.csv"
    - "workouts.csv"

sections:
  enabled:
    - recovery_dashboard
    - sleep_analysis
    - training_load
    # ... more sections
  
  order:
    recovery_dashboard: 1
    sleep_analysis: 2
    # ... section ordering

visualization:
  dpi: 150
  compatibility_mode: false

logging:
  level: "INFO"
  file: null  # or "health_report.log"
```

### Command-Line Options

```bash
# Data sources
--zip FILE              Apple Health export.zip file
--xml FILE              Extracted Apple Health export.xml file
--fitbod FILE           Fitbod CSV export file

# Date range
--start DATE            Start date (YYYY-MM-DD)
--end DATE              End date (YYYY-MM-DD)

# Output
--out DIR               Output directory (default: ./output)

# Configuration
--config FILE           YAML configuration file
--log-level LEVEL       Logging level (DEBUG, INFO, WARNING, ERROR)
--compatibility-mode    Enable byte-identical output with v3.x

# Help
--help                  Show help message
--version               Show version information
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=health_report --cov-report=html

# Run specific test categories
pytest tests/unit/           # Unit tests
pytest tests/property/       # Property-based tests
pytest tests/integration/    # Integration tests

# Run performance benchmarks
python tests/benchmark.py --zip data/export.zip --start 2024-01-01 --end 2024-12-31
```

### Code Quality

```bash
# Linting
ruff check .

# Formatting
ruff format .

# Type checking
mypy health_report/
```

### Project Structure

```
health-report/
├── health_report/           # Main package
│   ├── config/             # Configuration management
│   ├── parsers/            # Data source parsers
│   ├── processing/         # Data processing
│   ├── visualization/      # Chart generation
│   ├── reporting/          # Report generation
│   └── utils/              # Utilities
├── tests/                  # Test suite
│   ├── unit/              # Unit tests
│   ├── property/          # Property-based tests
│   ├── integration/       # Integration tests
│   └── fixtures/          # Test data and fixtures
├── docs/                   # Documentation
├── cli.py                  # Command-line interface
├── pyproject.toml         # Project configuration
└── README.md              # This file
```

## Documentation

### For Users

- [Quick Start Guide](docs/README.md#quick-links) - Get started in 5 minutes
- [Configuration Guide](docs/CONFIGURATION.md) - Detailed configuration options *(coming soon)*
- [Migration Guide](docs/MIGRATION_GUIDE.md) - Migrate from v3.x to v4.0

### For Developers

- [Custom Parser Guide](docs/CUSTOM_PARSER_GUIDE.md) - Add new data sources
- [Custom Section Guide](docs/CUSTOM_SECTION_GUIDE.md) - Add new report sections
- [API Documentation](docs/API.md) - Complete API reference *(coming soon)*
- [Architecture Overview](docs/ARCHITECTURE.md) - System design and decisions *(coming soon)*

### Examples

- [Garmin Parser Example](health_report/parsers/garmin_example.py) - Complete custom parser
- [Hydration Section Example](health_report/reporting/sections/hydration_example.py) - Complete custom section

## Contributing

Contributions are welcome! Here's how you can help:

1. **Report Bugs**: Open an issue with details and reproduction steps
2. **Suggest Features**: Open an issue describing the feature and use case
3. **Add Data Sources**: Implement parsers for new devices (see [guide](docs/CUSTOM_PARSER_GUIDE.md))
4. **Add Report Sections**: Create new visualizations (see [guide](docs/CUSTOM_SECTION_GUIDE.md))
5. **Improve Documentation**: Fix typos, add examples, clarify instructions
6. **Write Tests**: Add test coverage for existing functionality

### Development Workflow

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Troubleshooting

### Common Issues

**Issue**: "No module named 'health_report'"
```bash
# Solution: Install the package
pip install -e .
```

**Issue**: "Configuration validation failed"
```bash
# Solution: Check YAML syntax
python -c "import yaml; yaml.safe_load(open('config.yaml'))"
```

**Issue**: "Parser validation failed"
```bash
# Solution: Verify file exists and format is correct
ls -lh data/export.zip
file data/export.zip
```

**Issue**: "Section skipped: missing required data"
```bash
# Solution: Check which metrics are missing in the logs
# Disable sections that require unavailable data in config.yaml
```

See the [Migration Guide](docs/MIGRATION_GUIDE.md#troubleshooting) for more solutions.

## Performance

The system is designed for efficiency:

- **Streaming Processing**: Processes data without loading entire datasets into memory
- **Parallel Section Generation**: Report sections can be generated in parallel
- **Optimized Calculations**: Vectorized operations using pandas and numpy
- **Performance Target**: Within 110% of original monolithic system runtime

Benchmark results on a typical dataset (1 year, ~500K records):
- Parsing: ~3-5 seconds
- Processing: ~2-3 seconds
- Visualization: ~10-15 seconds
- Total: ~15-25 seconds

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [pandas](https://pandas.pydata.org/), [matplotlib](https://matplotlib.org/), and [seaborn](https://seaborn.pydata.org/)
- Property-based testing with [Hypothesis](https://hypothesis.readthedocs.io/)
- Inspired by the quantified self movement and personal health tracking

## Support

- **Documentation**: [docs/](docs/)
- **Issues**: [GitHub Issues](https://github.com/carlosmazzei/health-report/issues)
- **Discussions**: [GitHub Discussions](https://github.com/carlosmazzei/health-report/discussions)

---

**Version**: 4.0.0 (Modular Architecture)  
**Last Updated**: March 2026  
**Maintainer**: Carlos Mazzei
