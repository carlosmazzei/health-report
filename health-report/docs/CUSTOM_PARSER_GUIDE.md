# Custom Parser Development Guide

This guide provides step-by-step instructions for adding new data source parsers to the Health Report System.

## Overview

The Health Report System uses a plugin-based architecture for data parsers. This allows you to add support for new wearable devices and health data sources without modifying the core system.

## Table of Contents

1. [Understanding the Parser Interface](#understanding-the-parser-interface)
2. [Step-by-Step Implementation Guide](#step-by-step-implementation-guide)
3. [Example: Garmin Connect Parser](#example-garmin-connect-parser)
4. [Testing Your Parser](#testing-your-parser)
5. [Registering Your Parser](#registering-your-parser)
6. [Best Practices](#best-practices)

## Understanding the Parser Interface

All data parsers must implement the `DataParser` abstract base class defined in `health_report/parsers/base.py`.

### Core Data Structures

The parser interface uses three standardized data structures:

#### ParsedRecord
Represents a single quantity measurement (e.g., heart rate, weight, steps).

```python
@dataclass
class ParsedRecord:
    timestamp: datetime        # When the measurement was taken
    metric_name: str          # Standardized metric name (e.g., "rhr", "hrv")
    value: float              # Numeric value
    unit: str                 # Unit of measurement
    metadata: Optional[Dict]  # Optional additional data
```

#### ParsedSleepRecord
Represents a sleep stage interval.

```python
@dataclass
class ParsedSleepRecord:
    start_time: datetime      # Sleep stage start
    end_time: datetime        # Sleep stage end
    stage: str               # One of: 'rem', 'core', 'deep', 'awake', 'inbed'
    duration_min: float      # Duration in minutes
```

#### ParsedWorkout
Represents a workout session.

```python
@dataclass
class ParsedWorkout:
    start_time: datetime           # Workout start
    workout_type: str             # Type (e.g., "Running", "Cycling")
    duration_min: float           # Duration in minutes
    calories: float               # Active calories burned
    distance_km: Optional[float]  # Distance (optional)
    stats: Dict[str, float]       # Additional statistics
```

### Required Methods

Your parser must implement three methods:

#### 1. parse()
```python
def parse(self, source_path: str, start_date: datetime, end_date: datetime) -> Dict[str, List]:
    """
    Parse data from source file.
    
    Returns:
        Dict with keys:
            - 'records': List[ParsedRecord]
            - 'sleep': List[ParsedSleepRecord]
            - 'workouts': List[ParsedWorkout]
    """
```

#### 2. validate()
```python
def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
    """
    Validate that source file is readable and in expected format.
    
    Returns:
        (is_valid, error_message)
    """
```

#### 3. supported_metrics property
```python
@property
def supported_metrics(self) -> List[str]:
    """Return list of metric names this parser can provide."""
```

## Step-by-Step Implementation Guide

### Step 1: Create Your Parser File

Create a new Python file in `health_report/parsers/` for your data source:

```bash
touch health_report/parsers/garmin.py
```

### Step 2: Import Required Modules

```python
"""Garmin Connect data parser."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import json  # or csv, xml, etc. depending on your data format

from health_report.parsers.base import (
    DataParser,
    ParsedRecord,
    ParsedSleepRecord,
    ParsedWorkout,
)
from health_report.parsers.utils import (
    validate_numeric,
    validate_date_range,
)
from health_report.utils.errors import ParseError
from health_report.utils.logging import get_logger

logger = get_logger("Parser.Garmin")
```

### Step 3: Define Metric Mappings

Create mappings from your data source's metric names to standardized names:

```python
# Map Garmin metric names to standardized names
GARMIN_METRIC_MAP = {
    'restingHeartRate': 'rhr',
    'heartRateVariability': 'hrv',
    'vo2Max': 'vo2max',
    'bodyWeight': 'weight_kg',
    'bodyFat': 'body_fat_pct',
    'steps': 'steps',
    'activeCalories': 'active_cal',
    # Add more mappings as needed
}
```

### Step 4: Implement the Parser Class

```python
class GarminParser(DataParser):
    """Parser for Garmin Connect export data."""
    
    def __init__(self):
        """Initialize the Garmin parser."""
        pass
    
    def parse(
        self,
        source_path: str,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, List]:
        """Parse Garmin data from JSON file."""
        # Validate date range
        validate_date_range(start_date, end_date, source_path, 0)
        
        # Check file exists
        path = Path(source_path)
        if not path.exists():
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        
        logger.info(f"Starting Garmin parsing from {path.name}")
        
        records = []
        sleep_records = []
        workouts = []
        
        # Parse your data format here
        # (See example implementation below)
        
        return {
            'records': records,
            'sleep': sleep_records,
            'workouts': workouts,
        }
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Validate that source file is readable and in expected format."""
        path = Path(source_path)
        
        if not path.exists():
            return False, f"File not found: {source_path}"
        
        # Add format-specific validation
        # (See example implementation below)
        
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide."""
        return list(GARMIN_METRIC_MAP.values())
```

### Step 5: Implement Parsing Logic

Parse your data format and convert to standardized structures:

```python
def _parse_daily_metrics(self, data: Dict, start_date: datetime, end_date: datetime) -> List[ParsedRecord]:
    """Parse daily health metrics."""
    records = []
    
    for entry in data.get('dailyMetrics', []):
        # Parse timestamp
        timestamp = datetime.fromisoformat(entry['date'])
        
        # Check date range
        if not (start_date <= timestamp <= end_date):
            continue
        
        # Parse each metric
        for garmin_name, std_name in GARMIN_METRIC_MAP.items():
            if garmin_name in entry:
                value = validate_numeric(
                    entry[garmin_name],
                    std_name,
                    'garmin_data.json',
                    0,
                    allow_negative=False
                )
                
                records.append(ParsedRecord(
                    timestamp=timestamp,
                    metric_name=std_name,
                    value=value,
                    unit=self._get_unit(std_name),
                    metadata={'source': 'Garmin Connect'}
                ))
    
    return records
```

### Step 6: Write Unit Tests

Create tests in `tests/unit/test_parsers.py`:

```python
def test_garmin_parser_valid_data():
    """Test Garmin parser with valid data."""
    parser = GarminParser()
    
    # Create test data file
    test_data = {
        'dailyMetrics': [
            {
                'date': '2024-01-15T00:00:00',
                'restingHeartRate': 62,
                'steps': 10523,
            }
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(test_data, f)
        temp_path = f.name
    
    try:
        result = parser.parse(
            temp_path,
            datetime(2024, 1, 1),
            datetime(2024, 12, 31)
        )
        
        assert len(result['records']) == 2
        assert result['records'][0].metric_name == 'rhr'
        assert result['records'][0].value == 62
    finally:
        os.unlink(temp_path)
```

### Step 7: Register Your Parser

Add your parser to the registry in `cli.py`:

```python
from health_report.parsers.garmin import GarminParser

# In the main() function:
parser_registry = ParserRegistry()
parser_registry.register('apple_health', AppleHealthParser())
parser_registry.register('fitbod', FitbodParser())
parser_registry.register('garmin', GarminParser())  # Add your parser
```

### Step 8: Update Configuration

Add your data source to the configuration file:

```yaml
data_sources:
  garmin:
    enabled: true
    path: "data/garmin_export.json"
```

## Example: Garmin Connect Parser

See `health_report/parsers/garmin_example.py` for a complete working example that demonstrates:

- Parsing JSON export data
- Handling multiple metric types
- Converting sleep data
- Processing workout sessions
- Error handling and validation
- Unit conversion

## Testing Your Parser

### Unit Tests

Test specific scenarios:

```python
def test_parser_date_filtering():
    """Test that parser correctly filters by date range."""
    parser = GarminParser()
    result = parser.parse(
        'test_data.json',
        datetime(2024, 6, 1),
        datetime(2024, 6, 30)
    )
    # Assert only June data is returned
```

### Integration Tests

Test with real data:

```python
def test_parser_with_real_export():
    """Test parser with actual Garmin export file."""
    parser = GarminParser()
    result = parser.parse(
        'data/garmin_export.json',
        datetime(2024, 1, 1),
        datetime(2024, 12, 31)
    )
    assert len(result['records']) > 0
```

### Property-Based Tests

Test universal properties:

```python
from hypothesis import given, strategies as st

@given(st.datetimes(), st.datetimes())
def test_parser_idempotence(start_date, end_date):
    """Test that parsing the same data twice produces identical results."""
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    
    parser = GarminParser()
    result1 = parser.parse('test_data.json', start_date, end_date)
    result2 = parser.parse('test_data.json', start_date, end_date)
    
    assert result1 == result2
```

## Registering Your Parser

### Option 1: Direct Registration (Simple)

Add to `cli.py`:

```python
parser_registry.register('garmin', GarminParser())
```

### Option 2: Configuration-Based (Advanced)

Modify the configuration system to dynamically load parsers:

```python
# In config/manager.py
def load_parser(parser_config: Dict) -> DataParser:
    """Dynamically load a parser from configuration."""
    parser_type = parser_config.get('type')
    
    if parser_type == 'garmin':
        from health_report.parsers.garmin import GarminParser
        return GarminParser()
    # Add more parser types as needed
```

## Best Practices

### 1. Standardize Metric Names

Use the standardized metric names defined in the system:

- `rhr` - Resting heart rate (bpm)
- `hrv` - Heart rate variability (ms)
- `vo2max` - VO2 max (ml/kg/min)
- `weight_kg` - Body weight (kg)
- `body_fat_pct` - Body fat percentage (0-1, not 0-100)
- `steps` - Daily step count
- `active_cal` - Active calories (kcal)
- `distance_km` - Distance (km)

See `health_report/processing/schema.py` for the complete list.

### 2. Handle Missing Data Gracefully

```python
# Don't crash on missing fields
value = entry.get('heartRate', None)
if value is not None:
    records.append(ParsedRecord(...))
```

### 3. Validate Numeric Values

Use the validation utilities:

```python
from health_report.parsers.utils import validate_numeric

value = validate_numeric(
    raw_value,
    metric_name='rhr',
    source_file=source_path,
    line_number=0,
    allow_negative=False
)
```

### 4. Normalize Units

Convert all values to standard units:

```python
# Convert pounds to kg
if unit == 'lb':
    value = value * 0.453592

# Convert percentage from 0-100 to 0-1
if metric_name == 'body_fat_pct' and value > 1:
    value = value / 100.0
```

### 5. Log Progress

Add logging for debugging and monitoring:

```python
logger.info(f"Parsed {len(records)} records from {source_path}")
logger.warning(f"Skipped {skipped_count} invalid records")
logger.error(f"Failed to parse {source_path}: {error}")
```

### 6. Handle Errors Properly

Use the custom exception types:

```python
from health_report.utils.errors import ParseError

if not valid:
    raise ParseError(
        source_path,
        line_number,
        f"Invalid data format: {error_message}"
    )
```

### 7. Document Your Parser

Add comprehensive docstrings:

```python
class GarminParser(DataParser):
    """Parser for Garmin Connect export data.
    
    Supports parsing from JSON export files downloaded from Garmin Connect.
    
    Extracts:
    - Daily health metrics (heart rate, steps, calories, etc.)
    - Sleep stage data with REM, deep, light, and awake stages
    - Workout sessions with detailed statistics
    
    Data Format:
        The parser expects JSON files in the format exported by Garmin Connect's
        "Export All Data" feature. The JSON should contain:
        - dailyMetrics: Array of daily health measurements
        - sleepData: Array of sleep sessions with stage breakdowns
        - activities: Array of workout/activity sessions
    
    Example Usage:
        >>> parser = GarminParser()
        >>> result = parser.parse(
        ...     'garmin_export.json',
        ...     datetime(2024, 1, 1),
        ...     datetime(2024, 12, 31)
        ... )
        >>> print(f"Parsed {len(result['records'])} records")
    """
```

## Common Pitfalls

### 1. Timezone Handling

Always remove timezone info for consistency:

```python
dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
dt = dt.replace(tzinfo=None)  # Remove timezone
```

### 2. Date Range Filtering

Remember to filter data by the date range:

```python
if not (start_date <= timestamp <= end_date):
    continue  # Skip records outside range
```

### 3. Unit Consistency

Ensure all values use standard units:

- Weight: kg (not lb)
- Distance: km (not miles)
- Percentage: 0-1 (not 0-100)
- Temperature: °C (not °F)

### 4. Sleep Stage Names

Use standardized sleep stage names:

- `'rem'` - REM sleep
- `'deep'` - Deep sleep
- `'core'` or `'light'` - Light/core sleep
- `'awake'` - Awake periods
- `'inbed'` - In bed but not asleep

### 5. Workout Types

Use descriptive workout type names:

- `'Running'`
- `'Cycling'`
- `'Swimming'`
- `'Strength Training'`
- `'HIIT'`
- `'Yoga'`

## Additional Resources

- **API Documentation**: See `docs/API.md` for complete API reference
- **Existing Parsers**: Study `health_report/parsers/apple_health.py` and `health_report/parsers/fitbod.py`
- **Data Structures**: See `health_report/parsers/base.py`
- **Utilities**: See `health_report/parsers/utils.py`
- **Error Handling**: See `health_report/utils/errors.py`

## Getting Help

If you encounter issues:

1. Check the existing parser implementations for examples
2. Review the test files for usage patterns
3. Consult the API documentation
4. Open an issue on the project repository

## Contributing

When contributing a new parser:

1. Follow the implementation guide above
2. Write comprehensive unit tests
3. Add documentation to this guide
4. Update the README with supported data sources
5. Submit a pull request with your changes

---

**Next Steps**: See `health_report/parsers/garmin_example.py` for a complete working implementation.
