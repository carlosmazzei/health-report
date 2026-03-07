# Custom Report Section Development Guide

This guide provides step-by-step instructions for creating custom report sections for the Health Report System.

## Overview

The Health Report System uses a plugin-based architecture for report sections. This allows you to add new visualizations and analyses without modifying the core system. Each section is an independent module that declares its data dependencies and generates its own visualization.

## Table of Contents

1. [Understanding the Report Section Interface](#understanding-the-report-section-interface)
2. [Step-by-Step Implementation Guide](#step-by-step-implementation-guide)
3. [Example: Hydration Analysis Section](#example-hydration-analysis-section)
4. [Testing Your Section](#testing-your-section)
5. [Registering Your Section](#registering-your-section)
6. [Best Practices](#best-practices)

## Understanding the Report Section Interface

All report sections must implement the `ReportSection` abstract base class defined in `health_report/reporting/sections/base.py`.

### Core Data Structures

#### SectionMetadata
Defines the properties and dependencies of a report section.

```python
@dataclass
class SectionMetadata:
    name: str                      # Unique identifier (e.g., 'hydration_analysis')
    title: str                     # Human-readable title
    order: int                     # Display order (lower numbers first)
    required_metrics: List[str]    # Metrics that must be present
    optional_metrics: List[str]    # Metrics that enhance but aren't required
```

#### DailyMetrics
Container for daily aggregated metrics.

```python
@dataclass
class DailyMetrics:
    data: pd.DataFrame  # Index: date, Columns: metric names
    
    def get_metric(self, name: str) -> pd.Series:
        """Get a specific metric series."""
```

### Required Methods

Your section must implement three methods:

#### 1. metadata property
```python
@property
def metadata(self) -> SectionMetadata:
    """Return section metadata."""
```

#### 2. can_generate()
```python
def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
    """
    Check if section can be generated with available data.
    
    Returns:
        True if all required metrics are available, False otherwise
    """
```

#### 3. generate()
```python
def generate(
    self,
    daily_metrics: DailyMetrics,
    viz_engine: VisualizationEngine,
    output_dir: Path,
    **kwargs
) -> Optional[Path]:
    """
    Generate section visualization.
    
    Returns:
        Path to generated image file, or None if generation failed
    """
```

## Step-by-Step Implementation Guide

### Step 1: Create Your Section File

Create a new Python file in `health_report/reporting/sections/`:

```bash
touch health_report/reporting/sections/hydration.py
```

### Step 2: Import Required Modules

```python
"""Hydration Analysis section for health report."""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Hydration")
```

### Step 3: Define Your Section Class

```python
class HydrationAnalysisSection(ReportSection):
    """Hydration analysis section.
    
    Analyzes water intake patterns and correlates them with activity levels.
    """
    
    # Define any constants
    HYDRATION_GOAL_L = 3.0
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="hydration_analysis",
            title="Hydration Analysis",
            order=10,  # Display after standard sections
            required_metrics=["water_intake_l"],
            optional_metrics=["active_cal", "steps"]
        )
```

### Step 4: Implement can_generate()

Check if required data is available:

```python
def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
    """Check if section can be generated with available data."""
    # Check that all required metrics exist and have data
    missing_metrics = []
    for metric in self.metadata.required_metrics:
        series = daily_metrics.get_metric(metric)
        if series.empty or series.isna().all():
            missing_metrics.append(metric)
    
    if missing_metrics:
        logger.warning(
            f"Cannot generate hydration analysis: "
            f"missing {', '.join(missing_metrics)}"
        )
        return False
    
    # Check minimum data points (optional but recommended)
    water_intake = daily_metrics.get_metric("water_intake_l")
    valid_days = water_intake.notna().sum()
    
    if valid_days < 7:
        logger.warning(
            f"Cannot generate hydration analysis: only {valid_days} days "
            f"of data (minimum 7 required)"
        )
        return False
    
    return True
```

### Step 5: Implement generate()

Create your visualization:

```python
def generate(
    self,
    daily_metrics: DailyMetrics,
    viz_engine: VisualizationEngine,
    output_dir: Path,
    **kwargs
) -> Optional[Path]:
    """Generate hydration analysis visualization."""
    logger.info("Generating hydration analysis section")
    
    try:
        # Create figure with subplots
        fig, axes = plt.subplots(2, 1, figsize=(11, 8))
        fig.suptitle("Hydration Analysis", fontsize=16, 
                    fontweight='bold', y=0.995)
        
        # Get metrics
        water_intake = daily_metrics.get_metric("water_intake_l")
        active_cal = daily_metrics.get_metric("active_cal")
        
        # Plot 1: Daily water intake
        self._plot_daily_intake(axes[0], water_intake)
        
        # Plot 2: Hydration per calorie (if data available)
        if not active_cal.empty:
            self._plot_hydration_per_calorie(axes[1], water_intake, active_cal)
        else:
            self._plot_no_data(axes[1], "Hydration per Calorie", 
                             "Active calorie data not available")
        
        # Adjust layout
        plt.tight_layout()
        
        # Save figure
        output_path = output_dir / "hydration_analysis.png"
        saved_path = viz_engine.save_figure(fig, output_path)
        logger.info(f"Hydration analysis generated: {saved_path}")
        return saved_path
        
    except Exception as e:
        # Log error and return None to allow other sections to continue
        logger.error(f"Error generating hydration analysis: {e}", exc_info=True)
        return None
```

### Step 6: Implement Helper Methods

Create helper methods for individual plots:

```python
def _plot_daily_intake(self, ax: plt.Axes, water_intake: pd.Series) -> None:
    """Plot daily water intake with goal line."""
    # Remove NaN values
    data = water_intake.dropna()
    
    if data.empty:
        self._plot_no_data(ax, "Daily Water Intake", "No data available")
        return
    
    # Plot daily intake as bars
    ax.bar(data.index, data.values, alpha=0.6, color='#3498DB', 
          label='Daily intake')
    
    # Add goal line
    ax.axhline(y=self.HYDRATION_GOAL_L, color='#2ECC71', 
              linestyle='--', linewidth=2, 
              label=f'Goal ({self.HYDRATION_GOAL_L}L)')
    
    # Calculate statistics
    avg_intake = data.mean()
    goal_achievement = (data >= self.HYDRATION_GOAL_L).sum() / len(data) * 100
    
    # Add statistics text
    stats_text = f"Avg: {avg_intake:.1f}L | Goal: {goal_achievement:.0f}% of days"
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
           fontsize=9, va='top', ha='left',
           bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    # Styling
    ax.set_title("Daily Water Intake (Liters)", fontsize=11, 
                fontweight='bold', pad=10)
    ax.set_ylabel("Liters", fontsize=9)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
    ax.legend(loc='upper right', fontsize=8)
    ax.tick_params(axis='both', labelsize=8)
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

def _plot_no_data(self, ax: plt.Axes, title: str, message: str) -> None:
    """Plot a 'no data' message."""
    ax.text(0.5, 0.5, message, ha='center', va='center', 
           transform=ax.transAxes, fontsize=10, color='#7F8C8D')
    ax.set_title(title, fontsize=11, fontweight='bold', pad=10)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_visible(False)
    ax.spines['left'].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
```

### Step 7: Write Unit Tests

Create tests in `tests/unit/test_sections.py`:

```python
def test_hydration_section_can_generate():
    """Test hydration section data availability check."""
    section = HydrationAnalysisSection()
    
    # Create test data with required metrics
    dates = pd.date_range('2024-01-01', periods=30, freq='D')
    data = pd.DataFrame({
        'water_intake_l': np.random.uniform(2.0, 4.0, 30)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Should be able to generate
    assert section.can_generate(daily_metrics)

def test_hydration_section_missing_data():
    """Test hydration section with missing data."""
    section = HydrationAnalysisSection()
    
    # Create test data without required metrics
    dates = pd.date_range('2024-01-01', periods=30, freq='D')
    data = pd.DataFrame({
        'steps': np.random.randint(5000, 15000, 30)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Should not be able to generate
    assert not section.can_generate(daily_metrics)

def test_hydration_section_generate():
    """Test hydration section generation."""
    section = HydrationAnalysisSection()
    viz_engine = VisualizationEngine()
    
    # Create test data
    dates = pd.date_range('2024-01-01', periods=30, freq='D')
    data = pd.DataFrame({
        'water_intake_l': np.random.uniform(2.0, 4.0, 30),
        'active_cal': np.random.randint(300, 800, 30)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Generate section
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(daily_metrics, viz_engine, output_dir)
        
        # Should return a path
        assert result is not None
        assert result.exists()
        assert result.name == "hydration_analysis.png"
```

### Step 8: Register Your Section

Add your section to the registry in `cli.py`:

```python
from health_report.reporting.sections.hydration import HydrationAnalysisSection

# In the main() function, after creating section_registry:
section_registry.register(HydrationAnalysisSection())
```

### Step 9: Update Configuration

Add your section to the configuration file:

```yaml
sections:
  enabled:
    - recovery_dashboard
    - sleep_analysis
    - hydration_analysis  # Add your section
  
  order:
    recovery_dashboard: 1
    sleep_analysis: 2
    hydration_analysis: 10  # Set display order
```

## Example: Hydration Analysis Section

See `health_report/reporting/sections/hydration_example.py` for a complete working example that demonstrates:

- Implementing all required methods
- Creating multi-panel visualizations
- Handling optional metrics gracefully
- Adding trend analysis and statistics
- Error handling and logging
- Comprehensive documentation

## Testing Your Section

### Unit Tests

Test specific scenarios:

```python
def test_section_with_minimal_data():
    """Test section with minimum required data."""
    section = HydrationAnalysisSection()
    
    # Create minimal test data (7 days)
    dates = pd.date_range('2024-01-01', periods=7, freq='D')
    data = pd.DataFrame({
        'water_intake_l': [2.5, 3.0, 2.8, 3.2, 2.9, 3.1, 2.7]
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Should be able to generate
    assert section.can_generate(daily_metrics)
```

### Integration Tests

Test with real data:

```python
def test_section_in_report_generation():
    """Test section as part of full report generation."""
    # Load real data
    daily_metrics = load_test_data('test_data.csv')
    
    # Create section and generate
    section = HydrationAnalysisSection()
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = section.generate(daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
```

### Visual Inspection

Always visually inspect your generated sections:

```python
# Generate a test report
python -m health_report.cli \
    --apple-health data/export.xml \
    --start-date 2024-01-01 \
    --end-date 2024-12-31 \
    --output output/
```

## Registering Your Section

### Option 1: Direct Registration (Simple)

Add to `cli.py`:

```python
section_registry.register(HydrationAnalysisSection())
```

### Option 2: Configuration-Based (Advanced)

Modify the configuration system to dynamically load sections:

```python
# In reporting/generator.py
def load_section(section_config: Dict) -> ReportSection:
    """Dynamically load a section from configuration."""
    section_type = section_config.get('type')
    
    if section_type == 'hydration':
        from health_report.reporting.sections.hydration import HydrationAnalysisSection
        return HydrationAnalysisSection()
    # Add more section types as needed
```

## Best Practices

### 1. Declare Dependencies Clearly

Be explicit about required and optional metrics:

```python
required_metrics=["water_intake_l"]  # Must have
optional_metrics=["active_cal", "steps"]  # Nice to have
```

### 2. Handle Missing Data Gracefully

Always check for empty or NaN data:

```python
data = daily_metrics.get_metric("water_intake_l")
if data.empty or data.isna().all():
    logger.warning("No water intake data available")
    return False
```

### 3. Use Helper Methods

Break down complex visualizations into smaller methods:

```python
def generate(self, ...):
    self._plot_daily_intake(axes[0], water_intake)
    self._plot_weekly_trends(axes[1], water_intake)
    self._plot_correlations(axes[2], water_intake, steps)
```

### 4. Add Statistics and Insights

Enhance visualizations with calculated statistics:

```python
avg_intake = data.mean()
goal_achievement = (data >= goal).sum() / len(data) * 100
stats_text = f"Avg: {avg_intake:.1f}L | Goal: {goal_achievement:.0f}%"
```

### 5. Use Consistent Styling

Follow the visualization engine's theme:

```python
# Use standard colors
colors = {
    'primary': '#3498DB',
    'success': '#2ECC71',
    'warning': '#F39C12',
    'danger': '#E74C3C',
}

# Use standard styling
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
```

### 6. Log Progress and Errors

Add logging for debugging and monitoring:

```python
logger.info("Generating hydration analysis section")
logger.warning("Missing optional metric: active_cal")
logger.error(f"Failed to generate section: {error}", exc_info=True)
```

### 7. Handle Errors Gracefully

Return None on error to allow other sections to continue:

```python
try:
    # Generate visualization
    return saved_path
except Exception as e:
    logger.error(f"Error generating section: {e}", exc_info=True)
    return None  # Allow other sections to continue
```

### 8. Document Your Section

Add comprehensive docstrings:

```python
class HydrationAnalysisSection(ReportSection):
    """Hydration analysis section.
    
    Analyzes water intake patterns and correlates them with activity levels.
    
    Features:
    - Daily water intake tracking
    - Hydration per activity calorie ratio
    - Correlation with activity levels
    - Weekly trend analysis
    
    Required Metrics:
    - water_intake_l: Daily water intake in liters
    
    Optional Metrics:
    - active_cal: Active calories burned (enhances analysis)
    - steps: Daily step count (enables correlation analysis)
    
    Example Usage:
        >>> section = HydrationAnalysisSection()
        >>> if section.can_generate(daily_metrics):
        ...     path = section.generate(daily_metrics, viz_engine, output_dir)
    """
```

### 9. Consider Performance

For large datasets, optimize your calculations:

```python
# Use vectorized operations
data['ratio'] = (data['water'] * 1000) / data['cal']

# Avoid loops when possible
# BAD: for date in dates: ...
# GOOD: data.rolling(window=7).mean()
```

### 10. Test Edge Cases

Test with various data scenarios:

```python
# Test with minimal data
# Test with missing optional metrics
# Test with all NaN values
# Test with single data point
# Test with very large datasets
```

## Common Pitfalls

### 1. Not Checking for Empty Data

Always check before plotting:

```python
data = daily_metrics.get_metric("water_intake_l")
if data.empty or data.isna().all():
    self._plot_no_data(ax, "Title", "No data available")
    return
```

### 2. Forgetting to Close Figures

The visualization engine handles this, but if creating figures manually:

```python
try:
    fig, ax = plt.subplots()
    # ... plotting code ...
    return viz_engine.save_figure(fig, output_path)
finally:
    plt.close(fig)  # Clean up
```

### 3. Hardcoding Paths

Use the provided output_dir:

```python
# BAD: output_path = Path("output/hydration.png")
# GOOD: output_path = output_dir / "hydration_analysis.png"
```

### 4. Not Handling Optional Metrics

Check if optional metrics are available:

```python
active_cal = daily_metrics.get_metric("active_cal")
if not active_cal.empty:
    self._plot_with_calories(ax, water_intake, active_cal)
else:
    self._plot_without_calories(ax, water_intake)
```

### 5. Inconsistent Naming

Use consistent naming conventions:

```python
# Section name: lowercase with underscores
name="hydration_analysis"

# File name: matches section name
# hydration_analysis.py

# Class name: PascalCase with "Section" suffix
class HydrationAnalysisSection(ReportSection):
```

## Available Metrics

Common metrics available in DailyMetrics:

### Health Metrics
- `rhr` - Resting heart rate (bpm)
- `hrv` - Heart rate variability (ms)
- `vo2max` - VO2 max (ml/kg/min)
- `spo2` - Blood oxygen saturation (%)
- `resp_rate` - Respiratory rate (breaths/min)

### Body Composition
- `weight_kg` - Body weight (kg)
- `body_fat_pct` - Body fat percentage (0-1)
- `lean_mass_kg` - Lean body mass (kg)
- `muscle_mass_kg` - Muscle mass (kg)

### Activity
- `steps` - Daily step count
- `active_cal` - Active calories burned
- `distance_km` - Distance walked/run (km)
- `flights` - Flights climbed

### Sleep
- `sleep_total_min` - Total sleep time (minutes)
- `sleep_rem_min` - REM sleep (minutes)
- `sleep_deep_min` - Deep sleep (minutes)
- `sleep_core_min` - Core sleep (minutes)
- `sleep_efficiency` - Sleep efficiency (0-1)

### Workout
- `workout_load` - Daily workout load
- `acwr` - Acute:Chronic Workload Ratio

See `health_report/processing/schema.py` for the complete list.

## Additional Resources

- **API Documentation**: See `docs/API.md` for complete API reference
- **Existing Sections**: Study `health_report/reporting/sections/recovery.py` and other sections
- **Base Classes**: See `health_report/reporting/sections/base.py`
- **Visualization Engine**: See `health_report/visualization/engine.py`
- **Example Implementation**: See `health_report/reporting/sections/hydration_example.py`

## Getting Help

If you encounter issues:

1. Check the existing section implementations for examples
2. Review the test files for usage patterns
3. Consult the API documentation
4. Open an issue on the project repository

## Contributing

When contributing a new section:

1. Follow the implementation guide above
2. Write comprehensive unit tests
3. Add documentation to this guide
4. Update the README with new section description
5. Submit a pull request with your changes

---

**Next Steps**: See `health_report/reporting/sections/hydration_example.py` for a complete working implementation.
