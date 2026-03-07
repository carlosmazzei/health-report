# Requirements Document

## Introduction

The Fitness Progress Analysis feature provides comprehensive insights into fitness improvements, body composition changes, and strength progression by analyzing all available health and fitness data. This feature synthesizes data from Apple Health (vitals, body composition, workouts, sleep, running form) and Fitbod (strength training) to answer the key question: "Is my fitness level improving, and am I gaining lean mass and strength?"

The analysis goes beyond simple metric tracking by identifying trends, correlations, and providing actionable insights based on the relationships between different health metrics.

## Glossary

- **Analysis_Engine**: The component that performs statistical analysis, trend detection, and correlation calculations on health metrics
- **Progress_Report**: A comprehensive report section that presents fitness improvements, body composition changes, and strength gains with visualizations and insights
- **Fitness_Level**: A composite measure derived from cardio fitness indicators (VO2 max, RHR, HRV, HR recovery) and recovery metrics
- **Lean_Mass**: Body weight minus fat mass, calculated as weight_kg * (1 - body_fat_pct)
- **Strength_Progression**: Measurable improvements in exercise performance tracked through volume (sets × reps × weight), one-rep max estimates, and progressive overload
- **Trend_Analysis**: Statistical analysis that identifies improving, declining, or stable patterns in metrics over time using linear regression and moving averages
- **Correlation_Matrix**: A statistical representation showing relationships between different health metrics to identify which factors influence fitness improvements
- **Progressive_Overload**: The principle of gradually increasing training stress (weight, reps, or volume) to drive strength adaptations
- **Training_Volume**: Total work performed, calculated as sets × reps × weight for strength exercises, or total active calories for cardio
- **Recovery_Metrics**: Indicators of physiological recovery including RHR, HRV, wrist temperature delta, and sleep quality

## Requirements

### Requirement 1: Fitness Level Trend Analysis

**User Story:** As a user, I want to see if my overall fitness level is improving over time, so that I can validate my training program is effective

#### Acceptance Criteria

1. WHEN fitness data is available, THE Analysis_Engine SHALL compute a composite Fitness_Level score from VO2 max, RHR, HRV, and HR recovery metrics
2. THE Analysis_Engine SHALL calculate trend direction (improving/declining/stable) for each cardio fitness metric using linear regression over the analysis period
3. THE Analysis_Engine SHALL identify the rate of change for each fitness metric in appropriate units per month (e.g., VO2 max ml/kg/min per month, RHR bpm per month)
4. THE Progress_Report SHALL display fitness metric trends with visualization showing historical values, trend lines, and rate of change annotations
5. IF a fitness metric shows improvement of at least 5% over the analysis period, THEN THE Progress_Report SHALL highlight this as a significant improvement
6. THE Progress_Report SHALL compare current fitness metrics to baseline values (first 30 days of data) and display percentage changes

### Requirement 2: Body Composition Progress Tracking

**User Story:** As a user, I want to understand if I'm gaining lean mass while managing body fat, so that I can assess if my nutrition and training support muscle growth

#### Acceptance Criteria

1. WHEN body composition data is available, THE Analysis_Engine SHALL calculate Lean_Mass for each day using weight and body fat percentage
2. THE Analysis_Engine SHALL compute trend direction and rate of change for weight, body fat percentage, lean mass, and muscle mass over the analysis period
3. THE Progress_Report SHALL display body composition trends with separate visualizations for weight, body fat percentage, and lean mass showing 7-day rolling averages
4. IF lean mass increases while body fat percentage decreases or remains stable, THEN THE Progress_Report SHALL identify this as optimal body recomposition
5. THE Analysis_Engine SHALL calculate the ratio of lean mass gain to total weight gain over the analysis period
6. WHERE segmental muscle mass data is available, THE Progress_Report SHALL display muscle distribution across body segments (arms, legs, trunk) with trend analysis

### Requirement 3: Strength Progression Analysis

**User Story:** As a user, I want to see measurable strength improvements across exercises and muscle groups, so that I can confirm my strength training is producing results

#### Acceptance Criteria

1. WHEN Fitbod workout data is available, THE Analysis_Engine SHALL calculate training volume (sets × reps × weight) for each exercise over time
2. THE Analysis_Engine SHALL identify exercises with progressive overload patterns (increasing volume or weight over time)
3. THE Analysis_Engine SHALL compute estimated one-rep max (1RM) for primary compound exercises using the Epley formula
4. THE Progress_Report SHALL display strength progression for top 5 exercises by training frequency showing volume trends and 1RM estimates
5. THE Analysis_Engine SHALL group exercises by muscle group and calculate total volume per muscle group over time
6. THE Progress_Report SHALL identify which muscle groups show the strongest progression and which may need increased training focus
7. IF an exercise shows volume increase of at least 10% over the analysis period, THEN THE Progress_Report SHALL highlight this as significant strength gain

### Requirement 4: Correlation and Insight Discovery

**User Story:** As a user, I want to understand which factors correlate with my fitness improvements, so that I can optimize my training and recovery strategies

#### Acceptance Criteria

1. THE Analysis_Engine SHALL compute correlation coefficients between fitness metrics and potential influencing factors (sleep quality, training volume, recovery metrics)
2. THE Analysis_Engine SHALL identify statistically significant correlations (p-value < 0.05) between metrics
3. THE Progress_Report SHALL display a correlation matrix showing relationships between key metrics with color-coded strength indicators
4. THE Analysis_Engine SHALL identify the top 3 factors most strongly correlated with fitness level improvements
5. THE Progress_Report SHALL generate actionable insights based on correlation patterns (e.g., "Your VO2 max improvements correlate strongly with consistent sleep duration above 7 hours")
6. WHEN sleep efficiency correlates with recovery metrics, THE Progress_Report SHALL highlight the relationship between sleep quality and next-day performance

### Requirement 5: Training Load and Recovery Balance

**User Story:** As a user, I want to see if my training load is balanced with adequate recovery, so that I can avoid overtraining while maximizing progress

#### Acceptance Criteria

1. WHEN workout data is available, THE Analysis_Engine SHALL calculate acute (7-day) and chronic (28-day) training loads
2. THE Analysis_Engine SHALL compute the Acute:Chronic Workload Ratio (ACWR) for each day
3. THE Progress_Report SHALL display ACWR trends with zones indicating optimal training (0.8-1.3), undertraining (<0.8), and injury risk (>1.5)
4. THE Analysis_Engine SHALL identify periods where ACWR exceeded safe thresholds and correlate with recovery metric changes
5. THE Progress_Report SHALL calculate average recovery time between high-intensity workouts based on RHR and HRV normalization
6. IF ACWR consistently stays in the optimal zone while fitness metrics improve, THEN THE Progress_Report SHALL identify this as effective training load management

### Requirement 6: Comprehensive Progress Summary

**User Story:** As a user, I want a clear summary of my overall progress across all dimensions, so that I can quickly understand if I'm moving toward my fitness goals

#### Acceptance Criteria

1. THE Progress_Report SHALL generate an executive summary section displaying key progress indicators across fitness, body composition, and strength
2. THE Progress_Report SHALL assign progress ratings (excellent/good/moderate/minimal/declining) for each major category based on trend analysis
3. THE Progress_Report SHALL calculate an overall progress score (0-100) weighted across fitness level (40%), body composition (30%), and strength (30%)
4. THE Progress_Report SHALL display month-over-month progress comparisons for the most recent 3 months
5. THE Progress_Report SHALL identify the single most improved metric and the metric needing most attention
6. THE Progress_Report SHALL provide 3-5 specific, data-driven recommendations for continued progress based on identified patterns and gaps

### Requirement 7: Time Period Comparison

**User Story:** As a user, I want to compare my current performance to previous time periods, so that I can see concrete evidence of improvement

#### Acceptance Criteria

1. THE Analysis_Engine SHALL divide the analysis period into equal segments (e.g., quarters or months) for comparison
2. THE Analysis_Engine SHALL calculate average values for key metrics within each time segment
3. THE Progress_Report SHALL display side-by-side comparisons of metric averages across time periods
4. THE Analysis_Engine SHALL compute percentage changes between consecutive time periods for all key metrics
5. THE Progress_Report SHALL highlight metrics with consistent improvement across multiple time periods
6. WHERE data spans at least 6 months, THE Progress_Report SHALL compare the most recent 3 months to the earliest 3 months as a baseline comparison

### Requirement 8: Data Quality and Completeness Validation

**User Story:** As a user, I want to know if my data is sufficient for reliable analysis, so that I can trust the insights and identify gaps in my tracking

#### Acceptance Criteria

1. THE Analysis_Engine SHALL calculate data completeness percentage for each required metric over the analysis period
2. IF a metric has less than 50% data coverage, THEN THE Analysis_Engine SHALL exclude it from trend analysis and flag it as insufficient data
3. THE Progress_Report SHALL display a data quality summary showing completeness percentages for all metrics
4. THE Analysis_Engine SHALL identify gaps in data collection (consecutive days without data) exceeding 7 days
5. THE Progress_Report SHALL provide recommendations for improving data collection based on identified gaps
6. WHEN multiple data sources provide the same metric, THE Analysis_Engine SHALL use the higher-priority source and note any significant discrepancies

### Requirement 9: Visualization and Export

**User Story:** As a user, I want clear visualizations of my progress and the ability to export the analysis, so that I can share results with trainers or track long-term trends

#### Acceptance Criteria

1. THE Progress_Report SHALL generate a multi-panel visualization showing fitness, body composition, and strength trends on a single page
2. THE Progress_Report SHALL use consistent color coding across all visualizations (green for improvement, red for decline, gray for stable)
3. THE Progress_Report SHALL include trend lines with confidence intervals on all time-series visualizations
4. THE Progress_Report SHALL generate the visualization as a PNG file at 150 DPI for PDF inclusion
5. THE Analysis_Engine SHALL export detailed analysis results to a CSV file including all calculated metrics, trends, and correlations
6. THE CSV export SHALL include columns for metric name, baseline value, current value, change percentage, trend direction, and statistical significance

### Requirement 10: Parser and Data Integration

**User Story:** As a developer, I want the analysis to work seamlessly with existing data parsers, so that no additional data collection is required

#### Acceptance Criteria

1. THE Analysis_Engine SHALL accept DailyMetrics objects as input without requiring additional data formats
2. WHERE Fitbod data is available, THE Analysis_Engine SHALL extract exercise history from the parsed Fitbod records
3. WHERE workout data is available, THE Analysis_Engine SHALL extract workout statistics from ParsedWorkout records
4. THE Analysis_Engine SHALL handle missing data gracefully by computing partial analyses when complete data is unavailable
5. THE Analysis_Engine SHALL validate input data ranges and reject invalid values (e.g., body fat percentage > 100%, negative weights)
6. IF input validation fails, THEN THE Analysis_Engine SHALL return a descriptive error message identifying the invalid data and affected dates
