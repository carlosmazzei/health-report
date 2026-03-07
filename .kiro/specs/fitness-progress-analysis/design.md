# Design Document: Fitness Progress Analysis

## Overview

The Fitness Progress Analysis feature provides comprehensive insights into fitness improvements by analyzing trends across cardio fitness, body composition, and strength metrics. This feature synthesizes data from multiple sources (Apple Health vitals, body composition, workouts, and Fitbod strength training) to answer: "Is my fitness level improving, and am I gaining lean mass and strength?"

### Key Capabilities

1. **Composite Fitness Scoring**: Aggregates VO2 max, RHR, HRV, and HR recovery into a unified fitness level metric
2. **Trend Detection**: Uses linear regression to identify improving, declining, or stable patterns with statistical significance
3. **Body Recomposition Analysis**: Tracks lean mass gains while monitoring body fat changes
4. **Strength Progression**: Analyzes training volume, progressive overload, and estimated 1RM across exercises
5. **Correlation Discovery**: Identifies relationships between metrics (e.g., sleep quality vs. HRV)
6. **Training Load Balance**: Monitors ACWR to ensure optimal training stimulus without overtraining
7. **Time Period Comparison**: Compares recent performance to baseline and historical periods
8. **Data Quality Validation**: Ensures sufficient data completeness for reliable analysis

### Design Principles

- **Modular Architecture**: Analysis_Engine as standalone component in processing layer
- **Statistical Rigor**: Use established statistical methods (linear regression, Pearson correlation, p-values)
- **Graceful Degradation**: Generate partial analyses when complete data unavailable
- **Visualization-First**: Multi-panel layouts showing trends, comparisons, and relationships
- **Integration-Friendly**: Works seamlessly with existing DailyMetrics and ReportSection interfaces

## Architecture

### Component Diagram

```mermaid
graph TB
    subgraph "Data Layer"
        DM[DailyMetrics]
        FD[Fitbod Data]
        WD[Workout Data]
    end
    
    subgraph "Processing Layer"
        AE[Analysis_Engine]
        TA[Trend_Analyzer]
        CA[Correlation_Analyzer]
        SA[Strength_Analyzer]
        BC[Body_Comp_Analyzer]
        TL[Training_Load_Analyzer]
    end
    
    subgraph "Reporting Layer"
        PRS[Progress_Report_Section]
        VE[Visualization_Engine]
    end
    
    subgraph "Output"
        PNG[Multi-panel PNG]
        CSV[Analysis CSV Export]
    end
    
    DM --> AE
    FD --> AE
    WD --> AE
    
    AE --> TA
    AE --> CA
    AE --> SA
    AE --> BC
    AE --> TL
    
    TA --> PRS
    CA --> PRS
    SA --> PRS
    BC --> PRS
    TL --> PRS
    
    PRS --> VE
    VE --> PNG
    AE --> CSV
```

### Data Flow

1. **Input**: DailyMetrics object (with optional Fitbod/Workout DataFrames)
2. **Analysis**: Analysis_Engine coordinates specialized analyzers
3. **Results**: Structured analysis results (trends, correlations, scores)
4. **Visualization**: Progress_Report_Section generates multi-panel visualization
5. **Export**: PNG for PDF inclusion, CSV for detailed data

### Integration Points

- **Existing**: Uses DailyMetrics schema, ReportSection interface, VisualizationEngine
- **New**: Analysis_Engine in `health_report/processing/analysis_engine.py`
- **New**: Progress_Report_Section in `health_report/reporting/sections/progress.py`
- **New**: Analysis result schemas in `health_report/processing/analysis_schema.py`

## Components and Interfaces

### Analysis_Engine

The main orchestrator for all progress analysis computations.

**Location**: `health_report/processing/analysis_engine.py`

**Class Structure**:

```python
class Analysis_Engine:
    """Orchestrates comprehensive fitness progress analysis."""
    
    def __init__(self, daily_metrics: DailyMetrics, 
                 fitbod_df: Optional[pd.DataFrame] = None,
                 workout_df: Optional[pd.DataFrame] = None):
        """Initialize with data sources."""
        
    def analyze_fitness_trends(self) -> FitnessTrendResult:
        """Analyze cardio fitness metric trends."""
        
    def analyze_body_composition(self) -> BodyCompResult:
        """Analyze body composition changes."""
        
    def analyze_strength_progression(self) -> StrengthResult:
        """Analyze strength training progression."""
        
    def analyze_correlations(self) -> CorrelationResult:
        """Discover metric correlations."""
        
    def analyze_training_load(self) -> TrainingLoadResult:
        """Analyze training load balance."""
        
    def generate_progress_summary(self) -> ProgressSummary:
        """Generate comprehensive progress summary."""
        
    def compare_time_periods(self, period_length: str = 'quarter') -> PeriodComparison:
        """Compare metrics across time periods."""
        
    def validate_data_quality(self) -> DataQualityReport:
        """Assess data completeness and quality."""
        
    def export_to_csv(self, output_path: Path) -> None:
        """Export detailed analysis to CSV."""
```

**Key Methods**:

- `analyze_fitness_trends()`: Computes composite fitness score, trend direction, and rate of change for VO2 max, RHR, HRV, HR recovery
- `analyze_body_composition()`: Calculates lean mass, identifies recomposition patterns, analyzes segmental muscle distribution
- `analyze_strength_progression()`: Computes training volume, identifies progressive overload, estimates 1RM, groups by muscle group
- `analyze_correlations()`: Calculates correlation matrix, identifies significant relationships (p < 0.05), generates insights
- `analyze_training_load()`: Computes ACWR, identifies optimal/risky zones, correlates with recovery metrics
- `generate_progress_summary()`: Aggregates all analyses into executive summary with overall score (0-100)
- `compare_time_periods()`: Divides analysis period into segments, compares averages and percentage changes
- `validate_data_quality()`: Calculates completeness percentages, identifies gaps, flags insufficient data

### Trend_Analyzer

Specialized component for statistical trend analysis.

**Location**: `health_report/processing/analysis_engine.py` (internal class)

**Responsibilities**:
- Linear regression for trend detection
- Rate of change calculation
- Significance testing
- Moving average computation

**Key Algorithm**:
```python
def detect_trend(self, series: pd.Series) -> TrendInfo:
    """
    Detect trend using linear regression.
    
    Returns:
        - direction: 'improving', 'declining', 'stable'
        - rate_of_change: change per month in metric units
        - r_squared: goodness of fit
        - p_value: statistical significance
    """
    # Convert dates to numeric (days since start)
    # Perform linear regression
    # Calculate slope, R², p-value
    # Classify as improving/declining/stable based on slope and p-value
```

### Correlation_Analyzer

Specialized component for correlation discovery.

**Location**: `health_report/processing/analysis_engine.py` (internal class)

**Responsibilities**:
- Pearson correlation coefficient calculation
- Statistical significance testing
- Insight generation from correlation patterns

**Key Algorithm**:
```python
def compute_correlations(self, metrics: List[str]) -> pd.DataFrame:
    """
    Compute correlation matrix with significance testing.
    
    Returns DataFrame with:
        - Correlation coefficients
        - P-values for each pair
        - Significance flags (p < 0.05)
    """
    # Build DataFrame with selected metrics
    # Compute Pearson correlation matrix
    # Calculate p-values for each correlation
    # Flag statistically significant relationships
```

### Strength_Analyzer

Specialized component for strength progression analysis.

**Location**: `health_report/processing/analysis_engine.py` (internal class)

**Responsibilities**:
- Training volume calculation (sets × reps × weight)
- Progressive overload detection
- 1RM estimation using Epley formula
- Muscle group aggregation

**Key Algorithms**:

```python
def calculate_training_volume(self, exercise: str) -> pd.Series:
    """Calculate daily training volume for an exercise."""
    # Group by date and exercise
    # Sum: sets × reps × weight
    
def estimate_1rm(self, weight: float, reps: int) -> float:
    """Estimate one-rep max using Epley formula."""
    # 1RM = weight × (1 + reps/30)
    
def detect_progressive_overload(self, exercise: str) -> bool:
    """Detect if exercise shows progressive overload pattern."""
    # Check if volume trend is increasing over time
    # Require at least 10% increase over analysis period
```

### Body_Comp_Analyzer

Specialized component for body composition analysis.

**Location**: `health_report/processing/analysis_engine.py` (internal class)

**Responsibilities**:
- Lean mass calculation
- Body recomposition detection
- Segmental muscle analysis

**Key Algorithms**:

```python
def calculate_lean_mass(self) -> pd.Series:
    """Calculate lean mass from weight and body fat percentage."""
    # lean_mass = weight_kg × (1 - body_fat_pct)
    
def detect_recomposition(self) -> bool:
    """Detect optimal body recomposition pattern."""
    # Check if lean mass increasing AND body fat % stable or decreasing
    # Use 7-day rolling averages to smooth noise
    
def calculate_lean_mass_ratio(self) -> float:
    """Calculate ratio of lean mass gain to total weight gain."""
    # (lean_mass_end - lean_mass_start) / (weight_end - weight_start)
```

### Training_Load_Analyzer

Specialized component for training load analysis.

**Location**: `health_report/processing/analysis_engine.py` (internal class)

**Responsibilities**:
- ACWR calculation
- Zone classification (optimal/undertraining/injury risk)
- Recovery time analysis

**Key Algorithms**:

```python
def calculate_acwr(self) -> pd.Series:
    """Calculate Acute:Chronic Workload Ratio."""
    # acute_load = 7-day rolling average of workout_load
    # chronic_load = 28-day rolling average of workout_load
    # acwr = acute_load / chronic_load
    
def classify_acwr_zone(self, acwr: float) -> str:
    """Classify ACWR into training zones."""
    # < 0.8: undertraining
    # 0.8 - 1.3: optimal
    # > 1.5: injury risk
```

### Progress_Report_Section

Report section that generates the progress analysis visualization.

**Location**: `health_report/reporting/sections/progress.py`

**Class Structure**:

```python
class ProgressReportSection(ReportSection):
    """Progress analysis report section."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="progress_analysis",
            title="Fitness Progress Analysis",
            order=11,  # After existing sections
            required_metrics=["rhr", "hrv"],  # Minimum for basic analysis
            optional_metrics=[
                "vo2max", "hr_recovery", "weight_kg", "body_fat_pct",
                "lean_mass_kg", "muscle_mass_kg", "workout_load",
                "steps", "active_cal", "sleep_total_min", "sleep_efficiency"
            ]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """Check if sufficient data available."""
        
    def generate(self, daily_metrics: DailyMetrics, 
                viz_engine: VisualizationEngine,
                output_dir: Path, **kwargs) -> Optional[Path]:
        """Generate progress analysis visualization."""
```

**Visualization Layout**:

Multi-panel figure (11" × 14") with:
1. **Executive Summary Panel** (top): Overall progress score, key metrics, ratings
2. **Fitness Trends Panel**: VO2 max, RHR, HRV with trend lines and annotations
3. **Body Composition Panel**: Weight, body fat %, lean mass with 7-day rolling averages
4. **Strength Progression Panel**: Top 5 exercises by volume with trend lines
5. **Correlation Matrix Panel**: Heatmap showing metric relationships
6. **Training Load Panel**: ACWR over time with zone shading
7. **Time Comparison Panel**: Side-by-side comparison of recent vs. baseline periods

## Data Models

### Analysis Result Schemas

**Location**: `health_report/processing/analysis_schema.py`

```python
from dataclasses import dataclass
from typing import List, Optional, Dict
import pandas as pd

@dataclass
class TrendInfo:
    """Information about a metric trend."""
    metric_name: str
    direction: str  # 'improving', 'declining', 'stable'
    rate_of_change: float  # Change per month in metric units
    rate_of_change_unit: str  # e.g., 'ml/kg/min per month', 'bpm per month'
    percent_change: float  # Percentage change over analysis period
    r_squared: float  # Goodness of fit (0-1)
    p_value: float  # Statistical significance
    is_significant: bool  # p < 0.05
    baseline_value: float  # Average of first 30 days
    current_value: float  # Average of last 30 days

@dataclass
class FitnessTrendResult:
    """Results of fitness trend analysis."""
    composite_score: float  # 0-100 composite fitness score
    composite_trend: TrendInfo
    vo2max_trend: Optional[TrendInfo]
    rhr_trend: TrendInfo
    hrv_trend: TrendInfo
    hr_recovery_trend: Optional[TrendInfo]
    significant_improvements: List[str]  # Metrics with ≥5% improvement

@dataclass
class BodyCompResult:
    """Results of body composition analysis."""
    lean_mass_trend: TrendInfo
    weight_trend: TrendInfo
    body_fat_pct_trend: TrendInfo
    muscle_mass_trend: Optional[TrendInfo]
    is_recomposition: bool  # Lean mass up, body fat stable/down
    lean_mass_ratio: float  # Lean gain / total weight gain
    segmental_trends: Optional[Dict[str, TrendInfo]]  # By body segment

@dataclass
class ExerciseProgression:
    """Progression data for a single exercise."""
    exercise_name: str
    volume_trend: TrendInfo
    estimated_1rm_start: float
    estimated_1rm_current: float
    has_progressive_overload: bool
    volume_increase_pct: float

@dataclass
class StrengthResult:
    """Results of strength progression analysis."""
    top_exercises: List[ExerciseProgression]  # Top 5 by frequency
    muscle_group_volumes: Dict[str, TrendInfo]  # Volume by muscle group
    strongest_progression: str  # Muscle group with best progress
    needs_attention: List[str]  # Muscle groups with declining/stable trends

@dataclass
class CorrelationPair:
    """Correlation between two metrics."""
    metric1: str
    metric2: str
    correlation: float  # -1 to 1
    p_value: float
    is_significant: bool  # p < 0.05
    strength: str  # 'strong', 'moderate', 'weak'

@dataclass
class CorrelationResult:
    """Results of correlation analysis."""
    correlation_matrix: pd.DataFrame  # Full correlation matrix
    significant_correlations: List[CorrelationPair]
    top_fitness_factors: List[CorrelationPair]  # Top 3 factors correlated with fitness
    insights: List[str]  # Generated actionable insights

@dataclass
class TrainingLoadResult:
    """Results of training load analysis."""
    acwr_series: pd.Series  # Daily ACWR values
    optimal_days: int  # Days in optimal zone (0.8-1.3)
    undertraining_days: int  # Days < 0.8
    injury_risk_days: int  # Days > 1.5
    avg_recovery_time: float  # Hours between high-intensity workouts
    load_balance_rating: str  # 'excellent', 'good', 'needs_improvement'

@dataclass
class PeriodStats:
    """Statistics for a time period."""
    period_name: str  # e.g., 'Q1 2024', 'Jan 2024'
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    metric_averages: Dict[str, float]

@dataclass
class PeriodComparison:
    """Comparison across time periods."""
    periods: List[PeriodStats]
    percent_changes: Dict[str, List[float]]  # Metric -> list of % changes
    consistent_improvements: List[str]  # Metrics improving across all periods
    baseline_comparison: Dict[str, float]  # Recent vs. earliest period % change

@dataclass
class MetricQuality:
    """Data quality info for a metric."""
    metric_name: str
    completeness_pct: float  # 0-100
    total_days: int
    available_days: int
    longest_gap_days: int
    is_sufficient: bool  # >= 50% completeness

@dataclass
class DataQualityReport:
    """Overall data quality assessment."""
    metric_quality: List[MetricQuality]
    overall_completeness: float  # Average across all metrics
    insufficient_metrics: List[str]  # Metrics with < 50% data
    gaps_over_7_days: List[tuple]  # (metric, start_date, end_date)
    recommendations: List[str]  # Suggestions for improving data collection

@dataclass
class ProgressSummary:
    """Executive summary of overall progress."""
    overall_score: float  # 0-100 weighted score
    fitness_rating: str  # 'excellent', 'good', 'moderate', 'minimal', 'declining'
    body_comp_rating: str
    strength_rating: str
    most_improved_metric: str
    needs_attention_metric: str
    month_over_month: List[Dict[str, float]]  # Last 3 months comparisons
    recommendations: List[str]  # 3-5 data-driven recommendations
```

### Metric Naming Conventions

All metrics follow the naming conventions established in DailyMetrics:

- **Cardio Fitness**: `vo2max`, `rhr`, `hrv`, `hr_recovery`
- **Body Composition**: `weight_kg`, `body_fat_pct`, `lean_mass_kg`, `muscle_mass_kg`
- **Segmental**: `seg_muscle_l_arm`, `seg_muscle_r_arm`, `seg_muscle_trunk`, `seg_muscle_l_leg`, `seg_muscle_r_leg`
- **Training**: `workout_load`, `acwr_acute`, `acwr_chronic`, `acwr`
- **Recovery**: `sleep_total_min`, `sleep_efficiency`, `wrist_temp_delta`
- **Activity**: `steps`, `active_cal`, `distance_km`

### Statistical Thresholds

- **Significance**: p-value < 0.05
- **Meaningful Improvement**: ≥ 5% change for fitness metrics, ≥ 10% for strength volume
- **Data Sufficiency**: ≥ 50% completeness over analysis period
- **Minimum Sample Size**: ≥ 10 data points for trend analysis, ≥ 30 for correlation
- **ACWR Zones**: Optimal (0.8-1.3), Undertraining (<0.8), Injury Risk (>1.5)
- **Correlation Strength**: Strong (|r| > 0.7), Moderate (0.4-0.7), Weak (<0.4)


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property Reflection

After analyzing all 56 acceptance criteria, several opportunities for consolidation emerged:

- **Trend Analysis Properties**: Criteria 1.2, 1.3, 2.2 all relate to trend detection and rate of change calculation. These can be consolidated into a single comprehensive trend analysis property.
- **Visualization Content Properties**: Criteria 1.4, 2.3, 3.4, 4.3, 5.3, 9.1 all verify visualization content. These can be consolidated into properties about visualization completeness.
- **Conditional Highlighting**: Criteria 1.5, 3.7 both test threshold-based highlighting. These can be combined into a single property about significance highlighting.
- **Data Extraction**: Criteria 10.2, 10.3 both test conditional data extraction and can be combined.
- **CSV Export Schema**: Criteria 9.5, 9.6 both verify CSV export structure and can be combined.

The following properties represent the unique, non-redundant validation requirements:

### Property 1: Lean Mass Calculation Correctness

For any valid weight and body fat percentage values, the calculated lean mass should equal weight × (1 - body_fat_pct).

**Validates: Requirements 2.1**

### Property 2: Training Volume Calculation Correctness

For any workout with sets, reps, and weight values, the calculated training volume should equal sets × reps × weight.

**Validates: Requirements 3.1**

### Property 3: Epley 1RM Formula Correctness

For any valid weight and rep count, the estimated 1RM should equal weight × (1 + reps/30).

**Validates: Requirements 3.3**

### Property 4: ACWR Calculation Correctness

For any time series of workout loads, the ACWR for a given day should equal the 7-day rolling average divided by the 28-day rolling average.

**Validates: Requirements 5.2**

### Property 5: Trend Direction Classification

For any time series with sufficient data points (≥10), if linear regression produces a positive slope with p < 0.05, the trend should be classified as 'improving'; if negative slope with p < 0.05, classified as 'declining'; otherwise classified as 'stable'.

**Validates: Requirements 1.2, 2.2**

### Property 6: Rate of Change Calculation

For any time series with trend analysis, the rate of change per month should equal the regression slope multiplied by 30.44 (average days per month).

**Validates: Requirements 1.3**

### Property 7: Composite Fitness Score Range

For any combination of fitness metrics (VO2 max, RHR, HRV, HR recovery), the computed composite fitness score should be within the range [0, 100].

**Validates: Requirements 1.1**

### Property 8: Baseline Comparison Accuracy

For any time series with at least 30 days of data, the baseline value should equal the mean of the first 30 days, and the percentage change should equal ((current - baseline) / baseline) × 100.

**Validates: Requirements 1.6**

### Property 9: Significance Threshold Detection

For any metric with a percentage change over the analysis period, if the absolute change is ≥ 5% for fitness metrics or ≥ 10% for strength metrics, it should be flagged as significant.

**Validates: Requirements 1.5, 3.7**

### Property 10: Body Recomposition Detection

For any body composition data, if lean mass trend is 'improving' AND body fat percentage trend is 'declining' or 'stable', then the system should classify this as optimal body recomposition.

**Validates: Requirements 2.4**

### Property 11: Lean Mass Ratio Calculation

For any body composition data with start and end values, the lean mass ratio should equal (lean_mass_end - lean_mass_start) / (weight_end - weight_start), handling the edge case where weight change is zero.

**Validates: Requirements 2.5**

### Property 12: Progressive Overload Detection

For any exercise time series, if the volume trend shows 'improving' direction with at least 10% increase over the analysis period, the system should identify this as progressive overload.

**Validates: Requirements 3.2**

### Property 13: Top Exercises Selection

For any collection of exercises with training frequency data, the top 5 exercises should be those with the highest frequency counts, sorted in descending order.

**Validates: Requirements 3.4**

### Property 14: Muscle Group Volume Aggregation

For any collection of exercises with muscle group assignments, the total volume for a muscle group should equal the sum of volumes for all exercises in that group.

**Validates: Requirements 3.5**

### Property 15: Correlation Coefficient Calculation

For any two time series with sufficient overlapping data points (≥30), the computed Pearson correlation coefficient should be in the range [-1, 1].

**Validates: Requirements 4.1**

### Property 16: Statistical Significance Identification

For any correlation with a p-value < 0.05, the system should flag it as statistically significant.

**Validates: Requirements 4.2**

### Property 17: Top Correlation Factors Selection

For any correlation matrix with fitness level as one metric, the top 3 factors should be the metrics with the three highest absolute correlation coefficients with fitness level (excluding fitness level itself).

**Validates: Requirements 4.4**

### Property 18: ACWR Zone Classification

For any ACWR value, it should be classified as: 'undertraining' if < 0.8, 'optimal' if 0.8 ≤ ACWR ≤ 1.3, 'injury_risk' if > 1.5, or 'elevated' if 1.3 < ACWR ≤ 1.5.

**Validates: Requirements 5.3**

### Property 19: Overall Progress Score Weighting

For any fitness, body composition, and strength scores, the overall progress score should equal (fitness × 0.4 + body_comp × 0.3 + strength × 0.3) and be within [0, 100].

**Validates: Requirements 6.3**

### Property 20: Time Period Segmentation

For any date range and segment length (month/quarter), the system should divide the range into equal-length segments where each segment's duration differs by at most 1 day from others.

**Validates: Requirements 7.1**

### Property 21: Period Average Calculation

For any time series and time period, the period average should equal the mean of all non-null values within that period's date range.

**Validates: Requirements 7.2**

### Property 22: Percentage Change Between Periods

For any two consecutive time periods with metric averages, the percentage change should equal ((period2_avg - period1_avg) / period1_avg) × 100.

**Validates: Requirements 7.4**

### Property 23: Consistent Improvement Detection

For any metric with values across N time periods, if all N-1 consecutive percentage changes are positive, the metric should be identified as having consistent improvement.

**Validates: Requirements 7.5**

### Property 24: Data Completeness Calculation

For any metric over an analysis period, the completeness percentage should equal (count of non-null days / total days in period) × 100.

**Validates: Requirements 8.1**

### Property 25: Insufficient Data Exclusion

For any metric with completeness < 50%, the system should exclude it from trend analysis and include it in the insufficient_metrics list.

**Validates: Requirements 8.2**

### Property 26: Gap Detection

For any time series, if there exists a sequence of consecutive days without data exceeding 7 days, the system should identify this as a gap with start and end dates.

**Validates: Requirements 8.4**

### Property 27: Data Source Prioritization

For any metric available from multiple sources with defined priorities, the system should use the value from the highest-priority source for each date.

**Validates: Requirements 8.6**

### Property 28: Visualization Color Consistency

For any trend with direction 'improving', visualizations should use green color; 'declining' should use red; 'stable' should use gray.

**Validates: Requirements 9.2**

### Property 29: PNG Export Format

For any generated visualization, the output file should be in PNG format with DPI of 150.

**Validates: Requirements 9.4**

### Property 30: CSV Export Schema Completeness

For any analysis results exported to CSV, the file should contain columns: metric_name, baseline_value, current_value, change_percentage, trend_direction, and statistical_significance.

**Validates: Requirements 9.5, 9.6**

### Property 31: DailyMetrics Input Compatibility

For any valid DailyMetrics object, the Analysis_Engine should successfully accept it as input without requiring data format conversion.

**Validates: Requirements 10.1**

### Property 32: Conditional Data Extraction

For any optional data source (Fitbod, Workout), if the data is provided and non-empty, the Analysis_Engine should extract and use it; if not provided or empty, the Analysis_Engine should proceed without error.

**Validates: Requirements 10.2, 10.3, 10.4**

### Property 33: Input Validation Range Checking

For any input data, if body_fat_pct > 1.0 or < 0, or if weight_kg < 0, or if any numeric metric is negative where it should be positive, the system should reject the value and raise a validation error.

**Validates: Requirements 10.5**

### Property 34: Validation Error Message Completeness

For any input validation failure, the error message should include: the metric name, the invalid value, and the date(s) where the invalid value occurred.

**Validates: Requirements 10.6**

### Property 35: Visualization Panel Completeness

For any generated progress report visualization, it should contain panels for: executive summary, fitness trends, body composition, strength progression, correlation matrix, training load, and time comparison (when data is available for each).

**Validates: Requirements 9.1, 1.4, 2.3, 3.4, 4.3, 5.3, 7.3**

### Property 36: Segmental Muscle Display Conditional

For any body composition data, if segmental muscle mass metrics (seg_muscle_*) have sufficient data (≥50% completeness), the visualization should include a segmental muscle distribution panel.

**Validates: Requirements 2.6**

### Property 37: Insight Generation from Correlations

For any significant correlation (p < 0.05) between sleep efficiency and HRV, the system should generate an insight highlighting the relationship between sleep quality and recovery.

**Validates: Requirements 4.5, 4.6**

### Property 38: Recovery Time Calculation

For any sequence of high-intensity workouts (workout_load > 80th percentile), the average recovery time should equal the mean time interval between consecutive high-intensity workouts where RHR and HRV return to baseline levels.

**Validates: Requirements 5.5**

### Property 39: Effective Load Management Identification

For any ACWR time series and fitness trend, if ≥80% of days have ACWR in optimal zone (0.8-1.3) AND fitness trend is 'improving', the system should identify this as effective training load management.

**Validates: Requirements 5.6**

### Property 40: Progress Rating Assignment

For any category (fitness/body_comp/strength) with trend analysis, the rating should be: 'excellent' if ≥3 metrics improving with ≥10% change, 'good' if ≥2 metrics improving with ≥5% change, 'moderate' if ≥1 metric improving, 'minimal' if all stable, 'declining' if any metric declining.

**Validates: Requirements 6.2**

### Property 41: Most Improved Metric Selection

For any collection of metrics with percentage changes, the most improved metric should be the one with the highest positive percentage change.

**Validates: Requirements 6.5**

### Property 42: Recommendation Generation from Gaps

For any metric with completeness < 70%, the system should generate a recommendation to improve data collection for that metric.

**Validates: Requirements 6.6, 8.5**

### Property 43: Baseline Period Comparison

For any time series spanning ≥6 months, the system should compare the most recent 3 months to the earliest 3 months and calculate percentage changes for all metrics.

**Validates: Requirements 7.6**

## Error Handling

### Input Validation Errors

The Analysis_Engine implements comprehensive input validation:

1. **Range Validation**:
   - Body fat percentage: 0 ≤ value ≤ 1.0
   - Weight: value > 0
   - VO2 max: 10 ≤ value ≤ 100 (ml/kg/min)
   - RHR: 30 ≤ value ≤ 200 (bpm)
   - HRV: 0 < value ≤ 300 (ms)
   - Training volume: value ≥ 0

2. **Error Messages**: Include metric name, invalid value, affected dates
3. **Error Handling**: Raise `ValueError` with descriptive message
4. **Partial Processing**: Continue analysis with valid data, exclude invalid metrics

### Missing Data Handling

The system implements graceful degradation:

1. **Insufficient Data**: Metrics with <50% completeness excluded from trend analysis
2. **Partial Analysis**: Generate analyses for available metrics only
3. **Warnings**: Log warnings for excluded metrics with reasons
4. **Quality Report**: Include data quality summary in output

### Statistical Edge Cases

1. **Division by Zero**: Handle zero denominators in ratio calculations (return None or NaN)
2. **Insufficient Sample Size**: Require minimum data points for statistical tests
3. **Perfect Correlation**: Handle correlation coefficient edge cases (±1.0)
4. **Flat Time Series**: Detect zero variance and classify as 'stable' trend

### Visualization Errors

1. **Empty Data**: Display "Insufficient data" message in panel
2. **Missing Panels**: Skip panels for unavailable data categories
3. **File I/O**: Catch and log file write errors, raise exception to caller
4. **Memory**: Use efficient plotting for large datasets (downsample if needed)

## Testing Strategy

### Dual Testing Approach

The feature requires both unit tests and property-based tests for comprehensive coverage:

- **Unit Tests**: Verify specific examples, edge cases, and integration points
- **Property Tests**: Verify universal properties across all inputs using randomized testing

### Property-Based Testing Configuration

- **Library**: Use `hypothesis` for Python property-based testing
- **Iterations**: Minimum 100 iterations per property test
- **Tagging**: Each test references its design property with format:
  ```python
  # Feature: fitness-progress-analysis, Property 1: Lean Mass Calculation Correctness
  ```

### Unit Testing Focus

Unit tests should cover:

1. **Specific Examples**:
   - Known fitness data with expected composite scores
   - Sample workout data with known volume calculations
   - Example correlation matrices with known relationships

2. **Edge Cases**:
   - Empty time series
   - Single data point
   - All missing data
   - Perfectly correlated metrics
   - Zero weight change (for lean mass ratio)

3. **Integration Points**:
   - DailyMetrics object creation and access
   - VisualizationEngine figure generation
   - CSV file export and format
   - ReportSection registration and generation

4. **Error Conditions**:
   - Invalid body fat percentage (>1.0, <0)
   - Negative weights
   - Insufficient data for analysis
   - Missing required metrics

### Property Testing Focus

Property tests should verify (minimum 100 iterations each):

1. **Mathematical Correctness** (Properties 1-4, 6, 8, 11, 15, 19, 21-22, 24):
   - Generate random valid inputs
   - Verify calculations match formulas exactly
   - Check output ranges are valid

2. **Classification Logic** (Properties 5, 9-10, 12, 18, 23, 25, 40):
   - Generate data with known patterns
   - Verify correct classification
   - Test boundary conditions

3. **Ranking and Selection** (Properties 13, 17, 41):
   - Generate random collections
   - Verify correct ordering
   - Test ties and edge cases

4. **Data Processing** (Properties 20, 26-27, 32):
   - Generate various data patterns
   - Verify correct handling
   - Test missing data scenarios

5. **Output Format** (Properties 28-30, 34-36):
   - Generate random analysis results
   - Verify output structure and content
   - Test required elements present

### Test Data Generation

For property-based tests, use these generators:

```python
from hypothesis import given, strategies as st
import pandas as pd

# Time series generator
@st.composite
def time_series(draw, min_length=10, max_length=365):
    length = draw(st.integers(min_value=min_length, max_value=max_length))
    dates = pd.date_range('2024-01-01', periods=length, freq='D')
    values = draw(st.lists(
        st.floats(min_value=0, max_value=100, allow_nan=False),
        min_size=length, max_size=length
    ))
    return pd.Series(values, index=dates)

# Body composition generator
@st.composite
def body_composition(draw):
    weight = draw(st.floats(min_value=40, max_value=200))
    body_fat_pct = draw(st.floats(min_value=0.05, max_value=0.50))
    return weight, body_fat_pct

# Workout generator
@st.composite
def workout(draw):
    sets = draw(st.integers(min_value=1, max_value=10))
    reps = draw(st.integers(min_value=1, max_value=30))
    weight = draw(st.floats(min_value=0, max_value=500))
    return sets, reps, weight
```

### Example Property Test

```python
from hypothesis import given, strategies as st
import pytest

# Feature: fitness-progress-analysis, Property 1: Lean Mass Calculation Correctness
@given(
    weight=st.floats(min_value=40, max_value=200, allow_nan=False),
    body_fat_pct=st.floats(min_value=0.05, max_value=0.50, allow_nan=False)
)
def test_lean_mass_calculation(weight, body_fat_pct):
    """For any valid weight and body fat percentage, lean mass = weight × (1 - body_fat_pct)."""
    from health_report.processing.analysis_engine import Body_Comp_Analyzer
    
    analyzer = Body_Comp_Analyzer(weight_series=None, body_fat_series=None)
    lean_mass = analyzer._calculate_lean_mass_value(weight, body_fat_pct)
    
    expected = weight * (1 - body_fat_pct)
    assert abs(lean_mass - expected) < 0.001, f"Expected {expected}, got {lean_mass}"
```

### Test Coverage Goals

- **Line Coverage**: ≥90% for Analysis_Engine and all analyzer components
- **Branch Coverage**: ≥85% for conditional logic
- **Property Coverage**: 100% of correctness properties implemented as tests
- **Integration Coverage**: All ReportSection interface methods tested

### Continuous Testing

- Run property tests on every commit (100 iterations)
- Run extended property tests nightly (1000 iterations)
- Monitor for flaky tests and investigate failures
- Track property test execution time and optimize slow tests
