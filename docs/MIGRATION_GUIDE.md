# Migration Guide: Monolithic to Modular Architecture

This guide helps you transition from the monolithic `health-report.py` system (~3,800 lines) to the new modular architecture. The refactored system maintains backward compatibility while providing improved extensibility, testability, and maintainability.

## Table of Contents

1. [Overview of Changes](#overview-of-changes)
2. [Architecture Comparison](#architecture-comparison)
3. [Breaking Changes](#breaking-changes)
4. [Migration Steps](#migration-steps)
5. [Configuration Migration](#configuration-migration)
6. [Code Organization Changes](#code-organization-changes)
7. [Extending the New System](#extending-the-new-system)
8. [Troubleshooting](#troubleshooting)

## Overview of Changes

### What Changed

The monolithic `health-report.py` file has been refactored into a modular, plugin-based architecture with clear separation of concerns:

**Old System (Monolithic)**:
- Single 3,800-line Python file
- Tightly coupled components
- Difficult to test individual components
- Hard to extend with new data sources or report sections
- All logic mixed together (parsing, processing, visualization, reporting)

**New System (Modular)**:
- Organized into 7 separate packages
- Clear module boundaries with no circular dependencies
- Individual components can be tested in isolation
- Plugin-based architecture for data sources and report sections
- YAML configuration support
- Comprehensive error handling and logging

### What Stayed the Same

- **Output Compatibility**: Generates identical PDF reports and CSV files
- **Command-Line Interface**: Supports all original CLI arguments
- **Data Processing**: Maintains all existing metric calculations
- **Visual Styling**: Produces the same charts and visualizations

## Architecture Comparison

### Old Monolithic Structure

```
health-report.py (3,800 lines)
├── Imports and constants
├── Color palette definitions
├── Parsing functions (Apple Health XML, Fitbod CSV)
├── Data processing functions
├── Visualization functions
├── Report section generation functions
├── PDF assembly logic
└── Main execution flow
```

**Problems**:
- Everything in one file makes it hard to navigate
- Tight coupling between components
- Difficult to test individual functions
- Hard to add new data sources without modifying existing code
- No clear separation of concerns

### New Modular Structure

```
health_report/
├── config/              # Configuration management
│   ├── manager.py       # Load and validate YAML config
│   └── schema.py        # Configuration data classes
├── parsers/             # Data source parsers
│   ├── base.py          # Parser interface and registry
│   ├── apple_health.py  # Apple Health XML parser
│   ├── fitbod.py        # Fitbod CSV parser
│   └── utils.py         # Common parsing utilities
├── processing/          # Data processing layer
│   ├── processor.py     # Main data processor
│   └── schema.py        # Data structure definitions
├── visualization/       # Visualization engine
│   ├── engine.py        # Core visualization logic
│   ├── theme.py         # Styling and themes
│   └── utils.py         # Common plotting utilities
├── reporting/           # Report generation
│   ├── generator.py     # Report orchestration
│   ├── sections/        # Modular report sections
│   │   ├── base.py      # Section interface
│   │   ├── recovery.py  # Recovery dashboard
│   │   ├── sleep.py     # Sleep analysis
│   │   ├── training.py  # Training load
│   │   └── ...          # Other sections
│   ├── insights.py      # Insights generation
│   └── pdf_builder.py   # PDF assembly
└── utils/               # Shared utilities
    ├── errors.py        # Custom exceptions
    └── logging.py       # Logging configuration
```

**Benefits**:
- Clear separation of concerns
- Each module has a single responsibility
- Easy to test individual components
- Plugin architecture for extensibility
- No circular dependencies (DAG structure)
- Easy to navigate and understand

## Breaking Changes

### None for Basic Usage!

If you're using the original command-line interface, **there are no breaking changes**. The new system maintains full backward compatibility:

```bash
# Old way (still works!)
python health-report.py --zip export.zip --fitbod fitbod.csv --start 2024-01-01 --end 2024-12-31 --out ./output

# New way (same result!)
python cli.py --zip export.zip --fitbod fitbod.csv --start 2024-01-01 --end 2024-12-31 --out ./output
```

### Breaking Changes for Advanced Users

If you were importing or modifying `health-report.py` directly, you'll need to update your code:

1. **Import Paths Changed**: Functions are now in separate modules
   ```python
   # Old (doesn't work anymore)
   from health_report import parse_apple_health
   
   # New
   from health_report.parsers.apple_health import AppleHealthParser
   ```

2. **Function Signatures Changed**: Some functions now use classes and methods
   ```python
   # Old
   data = parse_apple_health(xml_path, start_date, end_date)
   
   # New
   parser = AppleHealthParser()
   data = parser.parse(xml_path, start_date, end_date)
   ```

3. **Data Structures Changed**: Parsed data now uses dataclasses
   ```python
   # Old: Dictionary with mixed structure
   data = {'records': [...], 'sleep': [...], 'workouts': [...]}
   
   # New: Structured dataclasses
   data = {
       'records': [ParsedRecord(timestamp=..., metric_name=..., value=..., unit=...)],
       'sleep': [ParsedSleepRecord(start_time=..., end_time=..., stage=...)],
       'workouts': [ParsedWorkout(start_time=..., workout_type=..., duration_min=...)]
   }
   ```

## Migration Steps

### Step 1: Verify Your Current Setup

Before migrating, ensure your current system works:

```bash
# Test your current setup
python health-report.py --zip data/export.zip --fitbod data/WorkoutExport.csv --start 2024-01-01 --end 2024-12-31 --out ./output_old
```

Save the output for comparison later.

### Step 2: Install the New System

The new system has the same dependencies as the old one:

```bash
# If using pip
pip install pandas numpy matplotlib seaborn scipy pyyaml

# If using uv (recommended)
uv sync
```

### Step 3: Test with Legacy CLI

Test the new system using the same command-line arguments:

```bash
# Use the new CLI with old-style arguments
python cli.py --zip data/export.zip --fitbod data/WorkoutExport.csv --start 2024-01-01 --end 2024-12-31 --out ./output_new
```

### Step 4: Compare Outputs

Verify that the outputs are identical:

```bash
# Compare CSV files
diff output_old/apple_health_daily.csv output_new/apple_health_daily.csv

# Compare PDF files (visually inspect)
open output_old/apple_health_report_v4.pdf
open output_new/apple_health_report_v4.pdf
```

The CSV files should be identical. The PDF files should look the same (minor differences in metadata are acceptable).

### Step 5: Migrate to Configuration File (Optional)

For easier management, create a YAML configuration file:

```bash
# Copy the sample configuration
cp config_sample.yaml my_config.yaml

# Edit with your settings
nano my_config.yaml
```

Then use the configuration file:

```bash
python cli.py --config my_config.yaml
```

### Step 6: Update Your Scripts (If Applicable)

If you have scripts that import or modify `health-report.py`, update them to use the new modular API. See the [API Documentation](API.md) for details.

## Configuration Migration

### Old Way: Command-Line Arguments Only

```bash
python health-report.py \
    --zip data/export.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --out ./output
```

### New Way: YAML Configuration File

Create `config.yaml`:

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
  pdf_filename: "apple_health_report_v4.pdf"
  csv_exports:
    - "apple_health_daily.csv"
    - "fitbod_processed.csv"
    - "workouts_detailed.csv"

sections:
  enabled:
    - recovery_dashboard
    - sleep_analysis
    - training_load
    - body_composition
    - strength_progression
    - correlations
    - running_form
    - wellness
    - workout_deepdive
  
  order:
    recovery_dashboard: 1
    sleep_analysis: 2
    training_load: 3
    body_composition: 4
    strength_progression: 5
    correlations: 6
    running_form: 7
    wellness: 8
    workout_deepdive: 9

visualization:
  dpi: 150
  compatibility_mode: false

logging:
  level: "INFO"
  file: null
```

Then run:

```bash
python cli.py --config config.yaml
```

### Benefits of Configuration Files

1. **Reusability**: Save different configurations for different use cases
2. **Version Control**: Track configuration changes in git
3. **Clarity**: All settings in one place, easy to review
4. **Flexibility**: Enable/disable sections without changing code
5. **Override**: CLI arguments still override config file values

```bash
# Use config but override date range
python cli.py --config config.yaml --start 2024-06-01 --end 2024-12-31
```

## Code Organization Changes

### Parsing Logic

**Old Location**: Lines 200-800 in `health-report.py`

**New Location**: `health_report/parsers/`

| Old Function | New Location |
|-------------|--------------|
| `parse_apple_health_xml()` | `AppleHealthParser.parse()` in `parsers/apple_health.py` |
| `parse_fitbod_csv()` | `FitbodParser.parse()` in `parsers/fitbod.py` |
| `extract_zip()` | `AppleHealthParser._extract_zip()` in `parsers/apple_health.py` |

**Example Migration**:

```python
# Old
def parse_apple_health_xml(xml_path, start_date, end_date):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    # ... parsing logic ...
    return records, sleep_data, workouts

# New
class AppleHealthParser(DataParser):
    def parse(self, source_path: str, start_date: datetime, end_date: datetime) -> Dict[str, List]:
        tree = ET.parse(source_path)
        root = tree.getroot()
        # ... parsing logic ...
        return {
            'records': records,
            'sleep': sleep_data,
            'workouts': workouts
        }
```

### Processing Logic

**Old Location**: Lines 800-1500 in `health-report.py`

**New Location**: `health_report/processing/`

| Old Function | New Location |
|-------------|--------------|
| `build_daily_dataframe()` | `DataProcessor._build_daily_dataframe()` in `processing/processor.py` |
| `aggregate_metrics()` | `DataProcessor._aggregate_records()` in `processing/processor.py` |
| `compute_acwr()` | `DataProcessor._compute_derived_metrics()` in `processing/processor.py` |
| `compute_rolling_averages()` | `DataProcessor._compute_rolling_averages()` in `processing/processor.py` |

**Example Migration**:

```python
# Old
def build_daily_dataframe(start_date, end_date):
    dates = pd.date_range(start_date, end_date, freq='D')
    df = pd.DataFrame(index=dates)
    return df

# New
class DataProcessor:
    def _build_daily_dataframe(self) -> pd.DataFrame:
        dates = pd.date_range(self.start_date, self.end_date, freq='D')
        df = pd.DataFrame(index=dates)
        return df
```

### Visualization Logic

**Old Location**: Lines 1500-2500 in `health-report.py`

**New Location**: `health_report/visualization/`

| Old Function | New Location |
|-------------|--------------|
| `setup_plot_style()` | `VisualizationEngine._apply_theme()` in `visualization/engine.py` |
| `create_figure()` | `VisualizationEngine.create_figure()` in `visualization/engine.py` |
| `plot_scatter_with_trend()` | `scatter_line()` in `visualization/utils.py` |
| `add_trend_annotation()` | `annotate_trend()` in `visualization/utils.py` |

**Example Migration**:

```python
# Old
def setup_plot_style():
    plt.style.use('dark_background')
    plt.rcParams['figure.facecolor'] = '#08090F'
    # ... more styling ...

# New
class VisualizationEngine:
    def _apply_theme(self):
        plt.style.use('dark_background')
        plt.rcParams['figure.facecolor'] = self.config.bg_color
        # ... more styling ...
```

### Report Section Logic

**Old Location**: Lines 2500-3500 in `health-report.py`

**New Location**: `health_report/reporting/sections/`

| Old Function | New Location |
|-------------|--------------|
| `generate_recovery_dashboard()` | `RecoveryDashboardSection.generate()` in `sections/recovery.py` |
| `generate_sleep_analysis()` | `SleepAnalysisSection.generate()` in `sections/sleep.py` |
| `generate_training_load()` | `TrainingLoadSection.generate()` in `sections/training.py` |
| `generate_body_composition()` | `BodyCompositionSection.generate()` in `sections/body_comp.py` |

**Example Migration**:

```python
# Old
def generate_recovery_dashboard(daily_df, output_dir):
    fig, axes = plt.subplots(3, 2, figsize=(11, 8.5))
    # ... plotting logic ...
    output_path = output_dir / "recovery_dashboard.png"
    fig.savefig(output_path, dpi=150)
    return output_path

# New
class RecoveryDashboardSection(ReportSection):
    @property
    def metadata(self) -> SectionMetadata:
        return SectionMetadata(
            name="recovery_dashboard",
            title="Recovery Dashboard",
            order=1,
            required_metrics=["rhr", "hrv", "vo2max"]
        )
    
    def generate(self, daily_metrics: DailyMetrics, viz_engine: VisualizationEngine, 
                 output_dir: Path, **kwargs) -> Optional[Path]:
        fig, axes = viz_engine.create_figure("Recovery Dashboard")
        # ... plotting logic ...
        output_path = viz_engine.save_figure(fig, output_dir / "recovery_dashboard.png")
        return output_path
```

### PDF Assembly Logic

**Old Location**: Lines 3500-3800 in `health-report.py`

**New Location**: `health_report/reporting/pdf_builder.py`

| Old Function | New Location |
|-------------|--------------|
| `build_pdf()` | `build_pdf()` in `reporting/pdf_builder.py` |
| `add_title_page()` | `_add_title_page()` in `reporting/pdf_builder.py` |
| `add_insights_page()` | `_add_insights_page()` in `reporting/pdf_builder.py` |

## Extending the New System

The modular architecture makes it easy to extend the system with new functionality.

### Adding a New Data Source

See the [Custom Parser Guide](CUSTOM_PARSER_GUIDE.md) for detailed instructions.

**Quick Example**:

1. Create a new parser class in `health_report/parsers/`:

```python
from health_report.parsers.base import DataParser, ParsedRecord
from datetime import datetime
from typing import Dict, List

class GarminParser(DataParser):
    def parse(self, source_path: str, start_date: datetime, end_date: datetime) -> Dict[str, List]:
        # Your parsing logic here
        return {'records': [], 'sleep': [], 'workouts': []}
    
    def validate(self, source_path: str) -> tuple[bool, str]:
        # Validation logic
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        return ["rhr", "hrv", "steps", "calories"]
```

2. Register it in `cli.py`:

```python
from health_report.parsers.garmin import GarminParser

parser_registry.register('garmin', GarminParser())
```

3. Add it to your config:

```yaml
data_sources:
  garmin:
    enabled: true
    path: "data/garmin_export.json"
```

### Adding a New Report Section

See the [Custom Section Guide](CUSTOM_SECTION_GUIDE.md) for detailed instructions.

**Quick Example**:

1. Create a new section class in `health_report/reporting/sections/`:

```python
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from pathlib import Path
from typing import Optional

class HydrationSection(ReportSection):
    @property
    def metadata(self) -> SectionMetadata:
        return SectionMetadata(
            name="hydration",
            title="Hydration Analysis",
            order=10,
            required_metrics=["water_intake_ml"]
        )
    
    def can_generate(self, daily_metrics, **kwargs) -> bool:
        return "water_intake_ml" in daily_metrics.data.columns
    
    def generate(self, daily_metrics, viz_engine, output_dir: Path, **kwargs) -> Optional[Path]:
        # Your visualization logic here
        fig, ax = viz_engine.create_figure("Hydration Analysis")
        # ... plotting ...
        return viz_engine.save_figure(fig, output_dir / "hydration.png")
```

2. Register it in `cli.py`:

```python
from health_report.reporting.sections.hydration import HydrationSection

section_registry.register(HydrationSection())
```

3. Add it to your config:

```yaml
sections:
  enabled:
    - hydration
  order:
    hydration: 10
```

## Troubleshooting

### Issue: "No module named 'health_report'"

**Solution**: Make sure you're running from the project root directory and the package is installed:

```bash
# Install in development mode
pip install -e .

# Or use uv
uv sync
```

### Issue: "Configuration validation failed"

**Solution**: Check your YAML syntax and ensure all required fields are present:

```bash
# Validate YAML syntax
python -c "import yaml; yaml.safe_load(open('config.yaml'))"

# Check for required fields
python cli.py --config config.yaml
```

### Issue: "Parser validation failed"

**Solution**: Ensure your data files exist and are in the correct format:

```bash
# Check file exists
ls -lh data/export.zip

# Check file format
file data/export.zip

# Try extracting manually
unzip -t data/export.zip
```

### Issue: "Section skipped: missing required data"

**Solution**: Check the log output to see which metrics are missing. You may need to:

1. Enable additional data sources in your config
2. Ensure your data files contain the required metrics
3. Disable sections that require unavailable data

```yaml
sections:
  enabled:
    # Comment out sections you don't have data for
    # - strength_progression  # Requires Fitbod data
```

### Issue: "Output differs from old system"

**Solution**: Enable compatibility mode to ensure byte-identical output:

```yaml
visualization:
  compatibility_mode: true
```

Or via CLI:

```bash
python cli.py --config config.yaml --compatibility-mode
```

### Issue: "Performance is slower than old system"

**Solution**: Check the performance benchmarks and logs:

```bash
# Run with debug logging
python cli.py --config config.yaml --log-level DEBUG

# Run performance benchmark
python tests/benchmark.py
```

If performance is significantly slower (>110% of baseline), please file an issue with your benchmark results.

### Getting Help

- **Documentation**: See [docs/README.md](README.md) for all available guides
- **API Reference**: See [docs/API.md](API.md) for detailed API documentation
- **Examples**: See [docs/CUSTOM_PARSER_GUIDE.md](CUSTOM_PARSER_GUIDE.md) and [docs/CUSTOM_SECTION_GUIDE.md](CUSTOM_SECTION_GUIDE.md)
- **Issues**: File a bug report on GitHub with your configuration and error logs

## Summary

The migration from monolithic to modular architecture provides:

- **Better Organization**: Clear separation of concerns across 7 packages
- **Easier Testing**: Individual components can be tested in isolation
- **Extensibility**: Plugin architecture for data sources and report sections
- **Maintainability**: No circular dependencies, clear module boundaries
- **Backward Compatibility**: Existing CLI and outputs work unchanged
- **Configuration**: YAML-based configuration for easier management

The new system maintains all functionality of the old system while providing a solid foundation for future enhancements.
