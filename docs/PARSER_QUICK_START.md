# Custom Parser Quick Start Guide

This is a condensed guide for quickly creating a custom parser. For detailed documentation, see [CUSTOM_PARSER_GUIDE.md](CUSTOM_PARSER_GUIDE.md).

## 5-Minute Quick Start

### 1. Create Your Parser File

```bash
# Create a new parser file
touch health_report/parsers/your_device.py
```

### 2. Copy This Template

```python
"""Your Device data parser."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import json  # or csv, xml, etc.

from health_report.parsers.base import (
    DataParser,
    ParsedRecord,
    ParsedSleepRecord,
    ParsedWorkout,
)
from health_report.parsers.utils import validate_numeric, validate_date_range
from health_report.utils.errors import ParseError
from health_report.utils.logging import get_logger

logger = get_logger("Parser.YourDevice")


class YourDeviceParser(DataParser):
    """Parser for Your Device export data."""
    
    def parse(self, source_path: str, start_date: datetime, end_date: datetime) -> Dict[str, List]:
        validate_date_range(start_date, end_date, source_path, 0)
        
        path = Path(source_path)
        if not path.exists():
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        
        # TODO: Load your data format
        # with open(source_path) as f:
        #     data = json.load(f)  # or csv.reader(f), etc.
        
        records = []
        sleep_records = []
        workouts = []
        
        # TODO: Parse your data and create ParsedRecord, ParsedSleepRecord, ParsedWorkout objects
        
        return {
            'records': records,
            'sleep': sleep_records,
            'workouts': workouts,
        }
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        path = Path(source_path)
        
        if not path.exists():
            return False, f"File not found: {source_path}"
        
        # TODO: Add format-specific validation
        
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        return ['rhr', 'hrv', 'steps', 'active_cal']  # TODO: List your metrics
```

### 3. Create ParsedRecord Objects

For quantity metrics (heart rate, steps, weight, etc.):

```python
record = ParsedRecord(
    timestamp=datetime(2024, 1, 15, 8, 30),
    metric_name='rhr',  # Use standardized names
    value=62.0,
    unit='bpm',
    metadata={'source': 'Your Device'}
)
records.append(record)
```

### 4. Create ParsedSleepRecord Objects

For sleep data:

```python
sleep_record = ParsedSleepRecord(
    start_time=datetime(2024, 1, 15, 23, 30),
    end_time=datetime(2024, 1, 16, 0, 45),
    stage='deep',  # 'rem', 'deep', 'core', 'awake', 'inbed'
    duration_min=75.0
)
sleep_records.append(sleep_record)
```

### 5. Create ParsedWorkout Objects

For workout sessions:

```python
workout = ParsedWorkout(
    start_time=datetime(2024, 1, 15, 6, 30),
    workout_type='Running',
    duration_min=45.0,
    calories=450.0,
    distance_km=8.5,
    stats={
        'hr_avg': 155.0,
        'hr_max': 172.0,
        'avg_pace_min_per_km': 5.29
    }
)
workouts.append(workout)
```

### 6. Register Your Parser

In `cli.py`, add:

```python
from health_report.parsers.your_device import YourDeviceParser

# In main():
parser_registry.register('your_device', YourDeviceParser())
```

### 7. Update Configuration

In `config.yaml`:

```yaml
data_sources:
  your_device:
    enabled: true
    path: "data/your_device_export.json"
```

## Standardized Metric Names

Use these standardized metric names in your `ParsedRecord` objects:

### Vitals
- `rhr` - Resting heart rate (bpm)
- `hrv` - Heart rate variability (ms)
- `vo2max` - VO2 max (ml/kg/min)
- `spo2` - Blood oxygen saturation (0-1, not 0-100)
- `resp_rate` - Respiratory rate (breaths/min)
- `wrist_temp_delta` - Wrist temperature delta (°C)
- `hr_recovery` - Heart rate recovery (bpm)

### Body Composition
- `weight_kg` - Body weight (kg, not lb)
- `body_fat_pct` - Body fat percentage (0-1, not 0-100)
- `lean_mass_kg` - Lean body mass (kg)
- `muscle_mass_kg` - Muscle mass (kg)
- `water_pct` - Body water percentage (0-1, not 0-100)
- `bmi` - Body mass index

### Activity
- `steps` - Daily step count
- `active_cal` - Active calories (kcal)
- `distance_km` - Distance (km, not miles)
- `flights` - Floors/flights climbed

### Sleep Stage Names
- `'rem'` - REM sleep
- `'deep'` - Deep sleep
- `'core'` or `'light'` - Light/core sleep
- `'awake'` - Awake periods
- `'inbed'` - In bed but not asleep

### Workout Types
- `'Running'`
- `'Cycling'`
- `'Swimming'`
- `'Strength Training'`
- `'HIIT'`
- `'Yoga'`
- `'Walking'`

## Common Patterns

### Date Parsing with Timezone Handling

```python
# Handle ISO format with timezone
if 'Z' in date_str or '+' in date_str:
    dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    dt = dt.replace(tzinfo=None)  # Remove timezone for consistency
else:
    dt = datetime.fromisoformat(date_str)
```

### Date Range Filtering

```python
if not (start_date <= timestamp <= end_date):
    continue  # Skip records outside range
```

### Unit Conversion

```python
# Percentage: convert from 0-100 to 0-1
if metric_name in ('body_fat_pct', 'spo2') and value > 1:
    value = value / 100.0

# Weight: convert pounds to kg
if unit == 'lb':
    value = value * 0.453592

# Distance: convert miles to km
if unit == 'mi':
    value = value * 1.60934
```

### Error Handling

```python
try:
    value = validate_numeric(
        raw_value,
        metric_name,
        source_file,
        line_number,
        allow_negative=False
    )
except (ValueError, TypeError):
    continue  # Skip invalid values
```

## Testing Your Parser

### Basic Test

```python
def test_your_parser():
    parser = YourDeviceParser()
    
    # Validate
    is_valid, error = parser.validate('test_data.json')
    assert is_valid, f"Validation failed: {error}"
    
    # Parse
    result = parser.parse(
        'test_data.json',
        datetime(2024, 1, 1),
        datetime(2024, 12, 31)
    )
    
    # Check results
    assert len(result['records']) > 0
    assert len(result['sleep']) > 0
    assert len(result['workouts']) > 0
```

### Run Tests

```bash
pytest tests/unit/test_parsers.py::test_your_parser -v
```

## Complete Example

See these files for a complete working example:

- **Implementation**: `health_report/parsers/garmin_example.py`
- **Documentation**: `docs/CUSTOM_PARSER_GUIDE.md`
- **Sample Data**: `docs/garmin_example_data.json`

## Common Issues

### Issue: "File not found"
**Solution**: Check that the file path in your configuration is correct.

### Issue: "Invalid date format"
**Solution**: Use `datetime.fromisoformat()` and handle timezones properly.

### Issue: "Percentage values are wrong"
**Solution**: Convert from 0-100 to 0-1 for body_fat_pct, spo2, water_pct.

### Issue: "Sleep stage validation error"
**Solution**: Use only these stage names: 'rem', 'deep', 'core', 'awake', 'inbed'.

### Issue: "Parser not found"
**Solution**: Make sure you registered your parser in `cli.py`.

## Next Steps

1. **Read the full guide**: [CUSTOM_PARSER_GUIDE.md](CUSTOM_PARSER_GUIDE.md)
2. **Study the example**: `health_report/parsers/garmin_example.py`
3. **Check existing parsers**: `health_report/parsers/apple_health.py` and `fitbod.py`
4. **Write tests**: Add tests to `tests/unit/test_parsers.py`
5. **Test with real data**: Use your actual device export files

## Getting Help

- Check the [API documentation](API.md)
- Review existing parser implementations
- Look at the test files for usage examples
- Open an issue if you encounter problems

---

**Remember**: The key to a good parser is:
1. Use standardized metric names
2. Convert to standard units (kg, km, 0-1 for percentages)
3. Handle errors gracefully
4. Filter by date range
5. Validate input data
