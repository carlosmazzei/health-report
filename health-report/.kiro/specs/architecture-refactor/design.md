# Design Document: Health Report System Architecture Refactor

## Overview

This design transforms the monolithic health-report.py system (~3,800 lines) into a modular, plugin-based architecture with clear separation of concerns. The refactored system maintains backward compatibility while enabling extensibility for new data sources and report sections.

### Design Goals

1. **Modularity**: Separate parsing, processing, visualization, and reporting into independent packages
2. **Extensibility**: Support plugin-based architecture for data sources and report sections
3. **Testability**: Enable unit testing of individual components without file system dependencies
4. **Backward Compatibility**: Produce identical outputs to the current system
5. **Performance**: Maintain or improve current processing speed
6. **Maintainability**: Clear module boundaries with no circular dependencies

### Key Design Decisions

**Plugin Architecture**: We'll use a registration-based plugin system rather than dynamic discovery to maintain explicit control and avoid hidden dependencies.

**Data Flow**: Unidirectional data flow from parsing → processing → visualization → reporting ensures clear dependencies and testability.

**Configuration**: YAML-based configuration for user-facing settings, with sensible defaults matching current behavior.

**Backward Compatibility Mode**: A compatibility flag will ensure byte-for-byte identical outputs during migration.

## Architecture

### High-Level Architecture

```mermaid
graph TD
    A[CLI Entry Point] --> B[Configuration Manager]
    B --> C[Data Parser Registry]
    B --> D[Report Generator]
    
    C --> E[Apple Health Parser]
    C --> F[Fitbod Parser]
    C --> G[Plugin Parsers]
    
    E --> H[Data Processor]
    F --> H
    G --> H
    
    H --> I[Daily Metrics Builder]
    I --> J[Visualization Engine]
    
    J --> K[Report Section Registry]
    K --> L[Recovery Dashboard]
    K --> M[Sleep Analysis]
    K --> N[Training Load]
    K --> O[Other Sections]
    
    L --> P[PDF Builder]
    M --> P
    N --> P
    O --> P
    
    P --> Q[Output Files]
```

### Module Structure

```
health_report/
├── __init__.py
├── cli.py                    # Command-line interface
├── config/
│   ├── __init__.py
│   ├── manager.py            # Configuration loading and validation
│   └── schema.py             # Configuration data classes
├── parsers/
│   ├── __init__.py
│   ├── base.py               # Parser interface and registry
│   ├── apple_health.py       # Apple Health XML parser
│   ├── fitbod.py             # Fitbod CSV parser
│   └── utils.py              # Common parsing utilities
├── processing/
│   ├── __init__.py
│   ├── processor.py          # Main data processor
│   ├── daily_metrics.py      # Daily aggregation logic
│   ├── transformations.py    # Individual metric transformations
│   └── schema.py             # Data structure definitions
├── visualization/
│   ├── __init__.py
│   ├── engine.py             # Visualization engine
│   ├── theme.py              # Styling and theme configuration
│   └── utils.py              # Common plotting utilities
├── reporting/
│   ├── __init__.py
│   ├── generator.py          # Report generator and section registry
│   ├── sections/
│   │   ├── __init__.py
│   │   ├── base.py           # Section interface
│   │   ├── recovery.py       # Recovery dashboard section
│   │   ├── sleep.py          # Sleep analysis section
│   │   ├── training.py       # Training load section
│   │   ├── body_comp.py      # Body composition section
│   │   ├── strength.py       # Strength progression section
│   │   ├── correlations.py   # Correlations section
│   │   ├── running.py        # Running form section
│   │   ├── wellness.py       # Wellness section
│   │   └── workout.py        # Workout deep dive section
│   ├── insights.py           # Insights generation
│   └── pdf_builder.py        # PDF assembly
└── utils/
    ├── __init__.py
    ├── logging.py            # Logging configuration
    └── errors.py             # Custom exceptions
```

### Dependency Graph

The module dependency graph forms a directed acyclic graph (DAG):

```
cli → config → parsers → processing → visualization → reporting → pdf_builder
                  ↓                        ↓              ↓
                utils                    utils          utils
```

No module imports from modules to its right in the graph, ensuring no circular dependencies.

## Components and Interfaces

### 1. Parser Interface

**Purpose**: Standardize data ingestion from various sources.

**Interface Definition**:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

@dataclass
class ParsedRecord:
    """Standardized record from any data source."""
    timestamp: datetime
    metric_name: str
    value: float
    unit: str
    metadata: Dict[str, any] = None

@dataclass
class ParsedSleepRecord:
    """Sleep-specific record."""
    start_time: datetime
    end_time: datetime
    stage: str  # 'rem', 'core', 'deep', 'awake', 'inbed'
    duration_min: float

@dataclass
class ParsedWorkout:
    """Workout-specific record."""
    start_time: datetime
    workout_type: str
    duration_min: float
    calories: float
    distance_km: Optional[float] = None
    stats: Dict[str, float] = None

class DataParser(ABC):
    """Base interface for all data source parsers."""
    
    @abstractmethod
    def parse(self, source_path: str, start_date: datetime, end_date: datetime) -> Dict[str, List]:
        """
        Parse data from source file.
        
        Returns:
            Dict with keys:
                - 'records': List[ParsedRecord]
                - 'sleep': List[ParsedSleepRecord]
                - 'workouts': List[ParsedWorkout]
        """
        pass
    
    @abstractmethod
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """
        Validate that source file is readable and in expected format.
        
        Returns:
            (is_valid, error_message)
        """
        pass
    
    @property
    @abstractmethod
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide."""
        pass
```

**Parser Registry**:

```python
class ParserRegistry:
    """Registry for data source parsers."""
    
    def __init__(self):
        self._parsers: Dict[str, DataParser] = {}
    
    def register(self, name: str, parser: DataParser):
        """Register a parser with a unique name."""
        self._parsers[name] = parser
    
    def get(self, name: str) -> Optional[DataParser]:
        """Retrieve a registered parser."""
        return self._parsers.get(name)
    
    def list_parsers(self) -> List[str]:
        """List all registered parser names."""
        return list(self._parsers.keys())
```

### 2. Data Processor

**Purpose**: Transform parsed data into daily aggregates and computed metrics.

**Interface Definition**:

```python
from dataclasses import dataclass
import pandas as pd

@dataclass
class DailyMetrics:
    """Container for daily aggregated metrics."""
    data: pd.DataFrame  # Index: date, Columns: metric names
    
    def to_csv(self, path: str):
        """Export to CSV file."""
        self.data.to_csv(path)
    
    def get_metric(self, name: str) -> pd.Series:
        """Get a specific metric series."""
        return self.data.get(name, pd.Series(dtype=float))

class DataProcessor:
    """Processes parsed data into daily metrics."""
    
    def __init__(self, start_date: datetime, end_date: datetime):
        self.start_date = start_date
        self.end_date = end_date
    
    def process(self, parsed_data: Dict[str, List]) -> DailyMetrics:
        """
        Process parsed data into daily aggregates.
        
        Args:
            parsed_data: Dict with 'records', 'sleep', 'workouts' keys
            
        Returns:
            DailyMetrics object with aggregated data
        """
        # Build daily dataframe
        daily_df = self._build_daily_dataframe()
        
        # Aggregate quantity records
        daily_df = self._aggregate_records(daily_df, parsed_data['records'])
        
        # Aggregate sleep data
        daily_df = self._aggregate_sleep(daily_df, parsed_data['sleep'])
        
        # Aggregate workout data
        daily_df = self._aggregate_workouts(daily_df, parsed_data['workouts'])
        
        # Compute derived metrics
        daily_df = self._compute_derived_metrics(daily_df)
        
        # Compute rolling averages
        daily_df = self._compute_rolling_averages(daily_df)
        
        return DailyMetrics(data=daily_df)
    
    def _build_daily_dataframe(self) -> pd.DataFrame:
        """Create empty dataframe with daily date index."""
        pass
    
    def _aggregate_records(self, df: pd.DataFrame, records: List[ParsedRecord]) -> pd.DataFrame:
        """Aggregate quantity records by day."""
        pass
    
    def _aggregate_sleep(self, df: pd.DataFrame, sleep: List[ParsedSleepRecord]) -> pd.DataFrame:
        """Aggregate sleep records by day."""
        pass
    
    def _aggregate_workouts(self, df: pd.DataFrame, workouts: List[ParsedWorkout]) -> pd.DataFrame:
        """Aggregate workout records by day."""
        pass
    
    def _compute_derived_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute derived metrics (e.g., lean mass, ACWR, running form score)."""
        pass
    
    def _compute_rolling_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute 7-day rolling averages for specified metrics."""
        pass
```

### 3. Visualization Engine

**Purpose**: Generate charts and plots from processed data.

**Interface Definition**:

```python
from pathlib import Path
from typing import Optional
import matplotlib.pyplot as plt

@dataclass
class VisualizationConfig:
    """Configuration for visualization styling."""
    dpi: int = 150
    figure_width: float = 11.0
    figure_height: float = 8.5
    color_scheme: Dict[str, str] = None
    font_family: str = "sans-serif"
    
class VisualizationEngine:
    """Generates visualizations from processed data."""
    
    def __init__(self, config: VisualizationConfig = None):
        self.config = config or VisualizationConfig()
        self._apply_theme()
    
    def _apply_theme(self):
        """Apply consistent styling to matplotlib."""
        pass
    
    def create_figure(self, title: str, subtitle: str = "") -> tuple[plt.Figure, plt.Axes]:
        """Create a new figure with standard styling."""
        pass
    
    def save_figure(self, fig: plt.Figure, output_path: Path) -> Path:
        """Save figure to file."""
        pass
    
    def scatter_line(self, ax: plt.Axes, data: pd.Series, color: str, label: str = ""):
        """Plot scatter with trend line."""
        pass
    
    def annotate_trend(self, ax: plt.Axes, data: pd.Series, color: str, unit: str = ""):
        """Add trend annotation to plot."""
        pass
```

### 4. Report Section Interface

**Purpose**: Define modular report sections that can be independently developed and tested.

**Interface Definition**:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path

@dataclass
class SectionMetadata:
    """Metadata for a report section."""
    name: str
    title: str
    order: int
    required_metrics: List[str]
    optional_metrics: List[str] = None

class ReportSection(ABC):
    """Base interface for report sections."""
    
    @property
    @abstractmethod
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        pass
    
    @abstractmethod
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """Check if section can be generated with available data."""
        pass
    
    @abstractmethod
    def generate(self, daily_metrics: DailyMetrics, viz_engine: VisualizationEngine, 
                 output_dir: Path, **kwargs) -> Optional[Path]:
        """
        Generate section visualization.
        
        Returns:
            Path to generated image file, or None if generation failed
        """
        pass

class SectionRegistry:
    """Registry for report sections."""
    
    def __init__(self):
        self._sections: Dict[str, ReportSection] = {}
    
    def register(self, section: ReportSection):
        """Register a report section."""
        self._sections[section.metadata.name] = section
    
    def get(self, name: str) -> Optional[ReportSection]:
        """Get a registered section."""
        return self._sections.get(name)
    
    def list_sections(self) -> List[ReportSection]:
        """List all sections in order."""
        return sorted(self._sections.values(), key=lambda s: s.metadata.order)
```

### 5. Report Generator

**Purpose**: Orchestrate section generation and PDF assembly.

**Interface Definition**:

```python
class ReportGenerator:
    """Orchestrates report generation."""
    
    def __init__(self, section_registry: SectionRegistry, viz_engine: VisualizationEngine):
        self.section_registry = section_registry
        self.viz_engine = viz_engine
    
    def generate(self, daily_metrics: DailyMetrics, output_dir: Path, 
                 config: Dict, **kwargs) -> Path:
        """
        Generate complete report.
        
        Returns:
            Path to generated PDF file
        """
        section_paths = []
        failed_sections = []
        
        for section in self.section_registry.list_sections():
            if not section.can_generate(daily_metrics, **kwargs):
                logging.warning(f"Skipping section {section.metadata.name}: missing required data")
                continue
            
            try:
                path = section.generate(daily_metrics, self.viz_engine, output_dir, **kwargs)
                if path:
                    section_paths.append(path)
            except Exception as e:
                logging.error(f"Failed to generate section {section.metadata.name}: {e}")
                failed_sections.append((section.metadata.name, str(e)))
        
        # Generate insights
        insights = self._generate_insights(daily_metrics, **kwargs)
        
        # Build PDF
        pdf_path = self._build_pdf(section_paths, insights, output_dir, config)
        
        if failed_sections:
            logging.warning(f"Report completed with {len(failed_sections)} failed sections")
        
        return pdf_path
    
    def _generate_insights(self, daily_metrics: DailyMetrics, **kwargs) -> str:
        """Generate text insights from data."""
        pass
    
    def _build_pdf(self, section_paths: List[Path], insights: str, 
                   output_dir: Path, config: Dict) -> Path:
        """Assemble sections into PDF."""
        pass
```

### 6. Configuration Manager

**Purpose**: Load and validate user configuration.

**Configuration Schema**:

```yaml
# config.yaml
data_sources:
  apple_health:
    enabled: true
    path: "data/export.xml"
    # or: zip_path: "data/export.zip"
  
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
  compatibility_mode: false  # Set to true for byte-identical output

logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  file: null  # Optional log file path
```

**Configuration Manager**:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import yaml

@dataclass
class DataSourceConfig:
    enabled: bool
    path: Optional[str] = None
    zip_path: Optional[str] = None

@dataclass
class DateRangeConfig:
    start: str
    end: str

@dataclass
class OutputConfig:
    directory: str
    pdf_filename: str
    csv_exports: List[str]

@dataclass
class SectionsConfig:
    enabled: List[str]
    order: Dict[str, int]

@dataclass
class VisualizationConfig:
    dpi: int
    compatibility_mode: bool

@dataclass
class LoggingConfig:
    level: str
    file: Optional[str]

@dataclass
class Config:
    data_sources: Dict[str, DataSourceConfig]
    date_range: DateRangeConfig
    output: OutputConfig
    sections: SectionsConfig
    visualization: VisualizationConfig
    logging: LoggingConfig

class ConfigManager:
    """Manages configuration loading and validation."""
    
    @staticmethod
    def load(config_path: Optional[Path] = None) -> Config:
        """Load configuration from file or use defaults."""
        if config_path and config_path.exists():
            with open(config_path) as f:
                data = yaml.safe_load(f)
            return ConfigManager._parse_config(data)
        else:
            return ConfigManager._default_config()
    
    @staticmethod
    def _parse_config(data: Dict) -> Config:
        """Parse configuration dictionary into Config object."""
        pass
    
    @staticmethod
    def _default_config() -> Config:
        """Return default configuration matching current CLI behavior."""
        pass
    
    @staticmethod
    def validate(config: Config) -> tuple[bool, Optional[str]]:
        """Validate configuration."""
        # Check date format
        # Check file paths exist
        # Check section names are valid
        # Check log level is valid
        pass
```

## Data Models

### Parsed Data Structures

**ParsedRecord**: Represents a single quantity measurement
- `timestamp`: datetime - When the measurement was taken
- `metric_name`: str - Standardized metric name (e.g., "rhr", "hrv", "weight_kg")
- `value`: float - Numeric value
- `unit`: str - Unit of measurement
- `metadata`: Dict - Optional additional data

**ParsedSleepRecord**: Represents a sleep stage interval
- `start_time`: datetime - Sleep stage start
- `end_time`: datetime - Sleep stage end
- `stage`: str - One of: 'rem', 'core', 'deep', 'awake', 'inbed'
- `duration_min`: float - Duration in minutes

**ParsedWorkout**: Represents a workout session
- `start_time`: datetime - Workout start
- `workout_type`: str - Type of workout (e.g., "Running", "Strength Training")
- `duration_min`: float - Duration in minutes
- `calories`: float - Active calories burned
- `distance_km`: Optional[float] - Distance covered
- `stats`: Dict[str, float] - Additional statistics (HR, power, cadence, etc.)

### Daily Metrics Structure

The `DailyMetrics` object wraps a pandas DataFrame with:
- **Index**: Date (daily frequency)
- **Columns**: Metric names

**Core Metrics** (from Apple Health):
- `rhr`: Resting heart rate (bpm)
- `hrv`: Heart rate variability (ms)
- `vo2max`: VO2 max estimate (ml/kg/min)
- `wrist_temp_delta`: Wrist temperature delta (°C)
- `hr_recovery`: Heart rate recovery (bpm)
- `spo2`: Blood oxygen saturation (%)
- `resp_rate`: Respiratory rate (breaths/min)
- `weight_kg`: Body weight (kg)
- `body_fat_pct`: Body fat percentage (0-1)
- `lean_mass_kg`: Lean body mass (kg)
- `muscle_mass_kg`: Muscle mass (kg)
- `water_pct`: Body water percentage (0-1)
- `steps`: Daily step count
- `active_cal`: Active calories burned
- `distance_km`: Distance walked/run (km)
- `flights`: Flights climbed
- `noise_db`: Environmental noise exposure (dB)
- `daylight_min`: Daylight exposure (minutes)
- `mindful_min`: Mindfulness minutes

**Sleep Metrics**:
- `sleep_rem_min`: REM sleep duration (minutes)
- `sleep_core_min`: Core sleep duration (minutes)
- `sleep_deep_min`: Deep sleep duration (minutes)
- `sleep_awake_min`: Awake time in bed (minutes)
- `sleep_inbed_min`: Total time in bed (minutes)
- `sleep_total_min`: Total sleep time (minutes)
- `sleep_efficiency`: Sleep efficiency percentage

**Workout Metrics**:
- `workout_load`: Daily workout load (active calories)
- `acwr_acute`: Acute workload (7-day average)
- `acwr_chronic`: Chronic workload (28-day average)
- `acwr`: Acute:Chronic Workload Ratio

**Running Form Metrics** (Apple Watch Ultra 2):
- `run_power_w`: Running power (watts)
- `run_cadence_spm`: Running cadence (steps/min)
- `run_stride_m`: Stride length (meters)
- `run_vert_osc_cm`: Vertical oscillation (cm)
- `run_gct_ms`: Ground contact time (ms)
- `run_form_score`: Composite running form score (0-100)

**Walking Quality Metrics**:
- `walk_steadiness`: Walking steadiness score
- `walk_speed_mps`: Walking speed (m/s)
- `walk_asymmetry`: Walking asymmetry percentage
- `walk_dbl_support`: Double support time percentage

**Segmental Body Composition** (Withings):
- `seg_muscle_l_arm`: Left arm muscle mass (kg)
- `seg_muscle_r_arm`: Right arm muscle mass (kg)
- `seg_muscle_trunk`: Trunk muscle mass (kg)
- `seg_muscle_l_leg`: Left leg muscle mass (kg)
- `seg_muscle_r_leg`: Right leg muscle mass (kg)

**Rolling Averages**: Most metrics have a `_7d` suffix version for 7-day rolling average.

### Metric Aggregation Rules

**Sum Aggregation**: Metrics that should be summed across the day
- `steps`, `active_cal`, `distance_km`, `flights`, `daylight_min`, `mindful_min`

**Mean Aggregation**: Metrics that should be averaged across the day
- `rhr`, `hrv`, `vo2max`, `wrist_temp_delta`, `hr_recovery`, `spo2`, `resp_rate`
- `weight_kg`, `body_fat_pct`, `lean_mass_kg`, `muscle_mass_kg`, `water_pct`
- `noise_db`, `walk_steadiness`, `walk_speed_mps`, `walk_asymmetry`, `walk_dbl_support`
- All running form metrics and segmental body composition metrics

**Special Aggregation**:
- Sleep metrics: Assigned to the morning after (wake-up date)
- Workout metrics: Summed by day for load calculations
- Derived metrics: Computed after aggregation (lean mass, ACWR, running form score)


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Parser Round-Trip Preservation

*For any* valid parsed data structure (ParsedRecord, ParsedSleepRecord, or ParsedWorkout), serializing it to an intermediate format and then parsing it back should produce an equivalent data structure.

**Validates: Requirements 1.5**

### Property 2: Parser Error Handling

*For any* invalid input data (malformed XML, incorrect CSV format, missing required fields), the parser should return a descriptive error rather than crashing or producing incorrect data.

**Validates: Requirements 1.4**

### Property 3: Data Processor Idempotence

*For any* parsed data input, processing it multiple times should produce identical DailyMetrics output (same values for all metrics on all dates).

**Validates: Requirements 2.3**

### Property 4: Visualization Idempotence

*For any* DailyMetrics input, generating a visualization multiple times should produce identical output files (byte-for-byte identical images).

**Validates: Requirements 3.5**

### Property 5: Visualization Format Support

*For any* valid visualization, the engine should be able to generate it in all supported output formats (PNG, PDF, SVG) without errors.

**Validates: Requirements 3.3**

### Property 6: Section Execution Order

*For any* valid configuration specifying section order, the report generator should execute sections in exactly that order, as evidenced by the order of pages in the final PDF.

**Validates: Requirements 4.4**

### Property 7: Section Dependency Handling

*For any* report section with unmet data dependencies (missing required metrics in DailyMetrics), the report generator should skip that section, log a warning, and continue processing remaining sections.

**Validates: Requirements 4.5**

### Property 8: Metric Conflict Resolution

*For any* scenario where multiple data sources provide the same metric, the system should resolve conflicts according to the configured priority rules, ensuring only one value per metric per day in the final DailyMetrics.

**Validates: Requirements 5.4**

### Property 9: CSV Schema Compatibility

*For any* DailyMetrics output, the exported CSV file should have the same column names and data types as the current system's CSV export.

**Validates: Requirements 7.2**

### Property 10: Numerical Equivalence

*For any* input dataset, the refactored system should produce metric values that are numerically equivalent to the current system's output within floating-point precision (relative error < 1e-10).

**Validates: Requirements 7.3**

### Property 11: Configuration Validation

*For any* invalid configuration (malformed YAML, invalid date format, non-existent file paths, invalid section names), the configuration manager should return descriptive validation errors listing all issues found.

**Validates: Requirements 8.4**

### Property 12: Parser Error Messages

*For any* parsing error, the error message should include the specific file path and line number where the error occurred, enabling quick diagnosis.

**Validates: Requirements 11.1**

### Property 13: Processor Error Messages

*For any* data processing error, the error message should include the metric name being computed and the input values that caused the failure.

**Validates: Requirements 11.2**

### Property 14: Section Failure Isolation

*For any* report section that fails during generation, the report generator should continue processing all remaining sections and include an error summary in the final output.

**Validates: Requirements 11.3**

## Error Handling

### Error Categories

**Parse Errors**:
- Invalid XML structure
- Malformed CSV format
- Missing required fields
- Invalid data types
- Date parsing failures

**Processing Errors**:
- Missing required metrics for derived calculations
- Division by zero in metric computations
- Invalid date ranges
- Data type mismatches

**Visualization Errors**:
- Missing required data for plot
- Invalid plot parameters
- File I/O errors during save

**Configuration Errors**:
- Invalid YAML syntax
- Missing required fields
- Invalid date formats
- Non-existent file paths
- Invalid section names
- Invalid log levels

### Error Handling Strategy

**Fail Fast**: Configuration and parsing errors should fail immediately with clear error messages before processing begins.

**Graceful Degradation**: Report section failures should not prevent other sections from generating. The system should:
1. Log the error with full context
2. Continue processing remaining sections
3. Include an error summary in the final report
4. Return a non-zero exit code if any section failed

**Error Context**: All errors should include:
- Component where error occurred (parser, processor, visualizer, reporter)
- Specific operation being performed
- Input data that caused the error
- Suggested resolution steps

### Logging Strategy

**Log Levels**:
- **DEBUG**: Detailed execution flow, data structure contents
- **INFO**: Major milestones (parsing complete, processing started, section generated)
- **WARNING**: Non-fatal issues (missing optional data, skipped sections)
- **ERROR**: Fatal errors that prevent completion

**Log Format**:
```
[TIMESTAMP] [LEVEL] [COMPONENT] Message
```

Example:
```
[2024-01-15 10:23:45] [INFO] [Parser.AppleHealth] Parsed 1.2M records in 3.4s
[2024-01-15 10:23:50] [WARNING] [Section.Strength] Missing Fitbod data, skipping section
[2024-01-15 10:23:51] [ERROR] [Processor] Failed to compute ACWR: division by zero for date 2024-01-10
```

### Exception Hierarchy

```python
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
        super().__init__(f"Error computing {metric_name}: {message}\nInputs: {input_values}")

class VisualizationError(HealthReportError):
    """Error during visualization generation."""
    pass

class ConfigurationError(HealthReportError):
    """Error in configuration."""
    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__(f"Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors))

class SectionError(HealthReportError):
    """Error during report section generation."""
    def __init__(self, section_name: str, message: str):
        self.section_name = section_name
        super().__init__(f"Section '{section_name}' failed: {message}")
```

## Testing Strategy

### Dual Testing Approach

The system will employ both unit testing and property-based testing to ensure comprehensive coverage:

**Unit Tests**: Verify specific examples, edge cases, and error conditions
- Specific input/output examples for each component
- Edge cases (empty data, single data point, boundary values)
- Error conditions (invalid inputs, missing data)
- Integration points between components

**Property Tests**: Verify universal properties across all inputs
- Round-trip properties (parsing/serialization)
- Idempotence properties (processing, visualization)
- Invariant properties (data structure consistency)
- Error handling properties (all invalid inputs produce errors)

Together, these approaches provide comprehensive coverage: unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across the input space.

### Property-Based Testing Framework

We'll use **Hypothesis** (Python's property-based testing library) for all property tests.

**Configuration**:
- Minimum 100 iterations per property test (to ensure adequate randomization coverage)
- Each test will be tagged with a comment referencing its design property
- Tag format: `# Feature: architecture-refactor, Property {number}: {property_text}`

**Example Property Test**:

```python
from hypothesis import given, strategies as st
import hypothesis

# Feature: architecture-refactor, Property 3: Data Processor Idempotence
@given(parsed_data=st.builds(generate_parsed_data))
@hypothesis.settings(max_examples=100)
def test_processor_idempotence(parsed_data):
    """For any parsed data, processing multiple times produces identical output."""
    processor = DataProcessor(start_date=date(2024, 1, 1), end_date=date(2024, 12, 31))
    
    result1 = processor.process(parsed_data)
    result2 = processor.process(parsed_data)
    
    # Check that all metrics are identical
    pd.testing.assert_frame_equal(result1.data, result2.data)
```

### Test Organization

```
tests/
├── unit/
│   ├── test_parsers.py
│   ├── test_processor.py
│   ├── test_visualization.py
│   ├── test_sections.py
│   ├── test_config.py
│   └── test_integration.py
├── property/
│   ├── test_parser_properties.py
│   ├── test_processor_properties.py
│   ├── test_visualization_properties.py
│   ├── test_section_properties.py
│   └── test_config_properties.py
├── fixtures/
│   ├── sample_data.py
│   ├── generators.py          # Hypothesis strategies
│   └── test_data/
│       ├── sample_export.xml
│       ├── sample_fitbod.csv
│       └── sample_config.yaml
└── conftest.py
```

### Test Coverage Goals

- **Overall**: 80% code coverage minimum
- **Core Components**: 90% coverage for parsers, processor, and configuration
- **Visualization**: 70% coverage (some matplotlib internals are hard to test)
- **Integration**: End-to-end tests for complete workflows

### Backward Compatibility Testing

**Regression Test Suite**:
1. Process a known dataset with the current system, save outputs
2. Process the same dataset with the refactored system
3. Compare outputs:
   - CSV files: column-by-column numerical comparison
   - PDF files: extract text and compare content
   - Metrics: assert numerical equivalence within tolerance

**Test Data**:
- Use anonymized real data from a full year
- Include edge cases: missing data, single-day ranges, leap years
- Test with and without optional data sources (Fitbod)

### Performance Testing

**Benchmarks**:
- Process 1 year of data (365 days, ~500K records)
- Measure: parsing time, processing time, visualization time, total time
- Compare against current system baseline
- Fail if refactored system exceeds 110% of baseline

**Memory Profiling**:
- Monitor peak memory usage during processing
- Ensure streaming processing keeps memory bounded
- Log warnings if memory exceeds 2GB

### Continuous Integration

**Pre-commit Hooks**:
- Run unit tests
- Run linting (ruff)
- Run type checking (mypy)

**CI Pipeline**:
- Run full test suite (unit + property tests)
- Run backward compatibility tests
- Run performance benchmarks
- Generate coverage report
- Build documentation

