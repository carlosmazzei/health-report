# Health Report System Documentation

Welcome to the Health Report System documentation. This directory contains comprehensive guides for using and extending the system.

## Documentation Index

### For Users

- **[User Guide](../README.md)** - Getting started with the Health Report System
- **[Configuration Guide](CONFIGURATION.md)** - How to configure data sources and report sections *(coming soon)*

### For Developers

#### Extending the System

- **[Custom Parser Quick Start](PARSER_QUICK_START.md)** - 5-minute guide to creating a custom data source parser
- **[Custom Parser Development Guide](CUSTOM_PARSER_GUIDE.md)** - Comprehensive guide with step-by-step instructions
- **[Custom Report Section Guide](CUSTOM_SECTION_GUIDE.md)** - How to add new report sections with visualizations

#### Reference

- **[API Documentation](API.md)** - Complete API reference for all public interfaces *(coming soon)*
- **[Data Schema](DATA_SCHEMA.md)** - Documentation of data structures and metric definitions *(coming soon)*
- **[Architecture Overview](ARCHITECTURE.md)** - System architecture and design decisions *(coming soon)*

#### Examples

- **[Garmin Parser Example](../health_report/parsers/garmin_example.py)** - Complete working example of a custom parser
- **[Hydration Section Example](../health_report/reporting/sections/hydration_example.py)** - Complete working example of a custom report section
- **[Sample Data](garmin_example_data.json)** - Example data file for the Garmin parser

## Quick Links

### Adding a New Data Source

1. Read the [Quick Start Guide](PARSER_QUICK_START.md) (5 minutes)
2. Study the [Garmin Example](../health_report/parsers/garmin_example.py)
3. Follow the [Development Guide](CUSTOM_PARSER_GUIDE.md) for detailed instructions
4. Test your parser with the provided test patterns

### Adding a New Report Section

1. Read the [Custom Section Guide](CUSTOM_SECTION_GUIDE.md)
2. Study the [Hydration Example](../health_report/reporting/sections/hydration_example.py)
3. Implement the `ReportSection` interface
4. Register your section in the report generator

### Understanding the System

The Health Report System uses a modular, plugin-based architecture:

```
Data Sources → Parsers → Processor → Visualizations → Report Generator → PDF
```

**Key Components:**

- **Parsers**: Convert raw data from various sources into standardized formats
- **Processor**: Aggregates data into daily metrics and computes derived values
- **Visualization Engine**: Generates charts and plots from processed data
- **Report Sections**: Modular components that create individual report pages
- **Report Generator**: Orchestrates section generation and assembles the final PDF

### Supported Data Sources

Out of the box, the system supports:

- **Apple Health** - XML/ZIP exports from Apple Health app
- **Fitbod** - CSV exports from Fitbod workout tracking app

You can add support for additional data sources by creating custom parsers:

- **Garmin Connect** - See the [example implementation](../health_report/parsers/garmin_example.py)
- **Oura Ring** - Follow the [parser development guide](CUSTOM_PARSER_GUIDE.md)
- **Whoop** - Use the same parser interface
- **Any other device** - The parser interface is flexible and extensible

## Getting Started with Custom Parsers

### Prerequisites

- Python 3.11+
- Basic understanding of the data format from your device
- Familiarity with Python dataclasses and type hints

### Step-by-Step Process

1. **Understand the Parser Interface**
   - Read about `DataParser`, `ParsedRecord`, `ParsedSleepRecord`, and `ParsedWorkout`
   - See [CUSTOM_PARSER_GUIDE.md](CUSTOM_PARSER_GUIDE.md#understanding-the-parser-interface)

2. **Create Your Parser File**
   ```bash
   touch health_report/parsers/your_device.py
   ```

3. **Implement the Three Required Methods**
   - `parse()` - Extract data from your source file
   - `validate()` - Check if the file is in the expected format
   - `supported_metrics` - List the metrics your parser provides

4. **Test Your Parser**
   - Write unit tests in `tests/unit/test_parsers.py`
   - Test with real data from your device

5. **Register Your Parser**
   - Add it to the parser registry in `cli.py`
   - Update your configuration file

### Example: Creating a Garmin Parser

```python
from health_report.parsers.base import DataParser, ParsedRecord
from datetime import datetime

class GarminParser(DataParser):
    def parse(self, source_path, start_date, end_date):
        records = []
        # Parse your data format
        # Create ParsedRecord objects
        return {'records': records, 'sleep': [], 'workouts': []}
    
    def validate(self, source_path):
        # Check file format
        return True, None
    
    @property
    def supported_metrics(self):
        return ['rhr', 'hrv', 'steps']
```

See the [complete example](../health_report/parsers/garmin_example.py) for a working implementation.

## Standardized Metric Names

When creating parsers, use these standardized metric names:

### Vitals
- `rhr` - Resting heart rate (bpm)
- `hrv` - Heart rate variability (ms)
- `vo2max` - VO2 max (ml/kg/min)
- `spo2` - Blood oxygen saturation (0-1)
- `resp_rate` - Respiratory rate (breaths/min)

### Body Composition
- `weight_kg` - Body weight (kg)
- `body_fat_pct` - Body fat percentage (0-1)
- `lean_mass_kg` - Lean body mass (kg)
- `muscle_mass_kg` - Muscle mass (kg)

### Activity
- `steps` - Daily step count
- `active_cal` - Active calories (kcal)
- `distance_km` - Distance (km)
- `flights` - Floors climbed

See the [full list](CUSTOM_PARSER_GUIDE.md#best-practices) in the parser guide.

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run parser tests only
pytest tests/unit/test_parsers.py -v

# Run property-based tests
pytest tests/property/ -v
```

### Writing Tests

```python
def test_your_parser():
    parser = YourDeviceParser()
    result = parser.parse('test_data.json', start_date, end_date)
    assert len(result['records']) > 0
```

## Best Practices

### For Parser Development

1. **Use standardized metric names** - Don't invent new names
2. **Convert to standard units** - kg not lb, km not miles, 0-1 not 0-100 for percentages
3. **Handle errors gracefully** - Skip invalid data, don't crash
4. **Filter by date range** - Only return data within the requested range
5. **Validate input** - Check file format before parsing
6. **Log progress** - Use the logging utilities for debugging
7. **Document your code** - Add docstrings and examples

### For Testing

1. **Test with real data** - Use actual exports from your device
2. **Test edge cases** - Empty files, missing fields, invalid dates
3. **Test date filtering** - Ensure only requested dates are returned
4. **Test unit conversion** - Verify values are in standard units
5. **Test error handling** - Ensure invalid data doesn't crash the parser

## Common Issues and Solutions

### Issue: Percentage values are incorrect
**Solution**: Convert from 0-100 to 0-1 for `body_fat_pct`, `spo2`, `water_pct`

```python
if metric_name in ('body_fat_pct', 'spo2') and value > 1:
    value = value / 100.0
```

### Issue: Sleep stage validation error
**Solution**: Use only these stage names: `'rem'`, `'deep'`, `'core'`, `'awake'`, `'inbed'`

### Issue: Timezone handling problems
**Solution**: Remove timezone info for consistency

```python
dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
dt = dt.replace(tzinfo=None)
```

### Issue: Parser not found
**Solution**: Register your parser in `cli.py`

```python
parser_registry.register('your_device', YourDeviceParser())
```

## Contributing

We welcome contributions! To add a new parser:

1. Follow the [development guide](CUSTOM_PARSER_GUIDE.md)
2. Write comprehensive tests
3. Add documentation
4. Submit a pull request

## Additional Resources

### External Documentation

- **Apple Health Export Format**: [Apple Health XML Schema](https://developer.apple.com/documentation/healthkit)
- **Fitbod Export Format**: CSV format with exercise, weight, reps, date columns
- **Garmin Connect**: JSON export format (see example)

### Related Projects

- **health-report.py** - Original monolithic implementation
- **hypothesis** - Property-based testing framework used in tests
- **matplotlib** - Visualization library used for charts

## Getting Help

If you need help:

1. Check the documentation in this directory
2. Review the example implementations
3. Look at the test files for usage patterns
4. Open an issue on the project repository

## License

See the main project LICENSE file for licensing information.

---

**Last Updated**: January 2024

**Maintainers**: Health Report System Development Team

**Version**: 2.0 (Modular Architecture)
