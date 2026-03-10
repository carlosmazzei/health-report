# Implementation Plan: Fitness Progress Analysis

## Current Status: Phase 3 - Core Analyzers & Orchestration Complete ✅

**Completed Components (Tasks 1-8):**
- ✅ Data schemas (13 dataclasses in `analysis_schema.py`)
- ✅ Analysis_Engine orchestrator (initialization and validation)
- ✅ Trend_Analyzer (fully functional with statistical analysis)
- ✅ Body_Comp_Analyzer (lean mass, recomposition, segmental analysis)
- ✅ Strength_Analyzer (volume, 1RM, progressive overload, muscle groups)
- ✅ Correlation_Analyzer (correlations, p-values, insights generation)
- ✅ Training_Load_Analyzer (ACWR, zone classification, recovery time)
- ✅ Fitness trend analysis (analyze_fitness_trends() method)
- ✅ Body composition analysis (analyze_body_composition() method)
- ✅ Strength progression analysis (analyze_strength_progression() method)
- ✅ Correlation analysis (analyze_correlations() method)
- ✅ Training load analysis (analyze_training_load() method)
- ✅ Comprehensive test suite (155+ tests, all passing)

**Files Created/Updated:**
- `health_report/processing/analysis_schema.py` (13 dataclasses)
- `health_report/processing/analysis_engine.py` (1850+ lines with all analyzers)
- `tests/unit/test_analysis_engine_phase1.py` (Phase 1 tests)
- `tests/unit/test_body_comp_analyzer.py` (Body composition tests)
- `tests/unit/test_strength_analyzer.py` (44 unit tests)
- `tests/unit/test_strength_analyzer_properties.py` (15 property tests)
- `tests/unit/test_correlation_analyzer.py` (11 unit tests)
- `tests/unit/test_correlation_insights.py` (9 insight tests)
- `tests/unit/test_correlation_analyzer_properties.py` (10 property tests)
- `tests/unit/test_analysis_schema_properties.py` (Property tests for schemas)
- `tests/unit/test_analysis_engine_orchestration_properties.py` (28 orchestration property tests)

**What Works:**
- Complete fitness trend analysis with composite scoring
- Body composition analysis with recomposition detection
- Strength progression analysis with progressive overload detection
- Correlation analysis with actionable insights generation
- Training load analysis with ACWR calculation and zone classification
- Statistical trend detection with linear regression
- Rate of change calculation (per month)
- Baseline vs. current comparisons
- Significant improvement detection (≥5% for fitness, ≥10% for strength)
- Sleep-recovery correlation insights
- Top 3 fitness factors identification
- Muscle group progression tracking
- Top 5 exercises by frequency
- Conditional data extraction (optional Fitbod/Workout data)
- Input validation with range checking
- Comprehensive error messages for validation failures

**Next: Phase 4** - Time period comparison, data quality, progress summary, and visualization (tasks 9-17)

---

## Overview

This implementation plan breaks down the Fitness Progress Analysis feature into discrete coding tasks. The feature analyzes fitness trends, body composition changes, and strength progression by synthesizing data from Apple Health and Fitbod. The implementation follows a modular architecture with specialized analyzers coordinated by a central Analysis_Engine.

## Tasks

- [x] 1. Set up project structure and data schemas
  - Create `health_report/processing/analysis_schema.py` with all dataclass schemas
  - Define TrendInfo, FitnessTrendResult, BodyCompResult, ExerciseProgression, StrengthResult, CorrelationPair, CorrelationResult, TrainingLoadResult, PeriodStats, PeriodComparison, MetricQuality, DataQualityReport, ProgressSummary
  - Add type hints and docstrings for all dataclasses
  - _Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1_
  - **✅ COMPLETED - Phase 1**: Created analysis_schema.py with 13 dataclasses (300 lines)

- [x] 1.1 Write property tests for data schema validation
  - **Property 7: Composite Fitness Score Range**
  - **Property 15: Correlation Coefficient Calculation**
  - **Property 19: Overall Progress Score Weighting**
  - **Validates: Requirements 1.1, 4.1, 6.3**

- [x] 2. Implement Trend_Analyzer component
  - [x] 2.1 Create Trend_Analyzer class in `health_report/processing/analysis_engine.py`
    - Implement `detect_trend()` method with linear regression
    - Calculate slope, R², p-value using scipy.stats.linregress
    - Classify trend direction based on slope and significance (p < 0.05)
    - _Requirements: 1.2, 2.2_
    - **✅ COMPLETED - Phase 1**: Full implementation with analyze_metric() method
  
  - [x] 2.2 Implement rate of change calculation
    - Calculate rate per month by multiplying slope by 30.44
    - Handle edge cases (flat series, insufficient data)
    - _Requirements: 1.3_
    - **✅ COMPLETED - Phase 1**: Implemented in analyze_metric()
  
  - [x] 2.3 Implement baseline comparison logic
    - Calculate baseline as mean of first 30 days
    - Compute percentage change from baseline to current
    - _Requirements: 1.6_
    - **✅ COMPLETED - Phase 1**: Implemented in analyze_metric()
  
  - [x] 2.4 Write property tests for Trend_Analyzer
    - **Property 5: Trend Direction Classification**
    - **Property 6: Rate of Change Calculation**
    - **Property 8: Baseline Comparison Accuracy**
    - **Validates: Requirements 1.2, 1.3, 1.6**
    - **✅ COMPLETED - Phase 1**: 6 unit tests covering all trend analysis (test_analysis_engine_phase1.py)

- [x] 3. Implement Body_Comp_Analyzer component
  - [x] 3.1 Create Body_Comp_Analyzer class in `health_report/processing/analysis_engine.py`
    - Implement `calculate_lean_mass()` method: weight_kg × (1 - body_fat_pct)
    - Apply 7-day rolling averages for smoothing
    - _Requirements: 2.1_
  
  - [x] 3.2 Implement body recomposition detection
    - Check if lean mass trend is improving AND body fat trend is declining/stable
    - Calculate lean mass ratio: (lean_mass_end - lean_mass_start) / (weight_end - weight_start)
    - Handle zero weight change edge case
    - _Requirements: 2.4, 2.5_
  
  - [x] 3.3 Implement segmental muscle analysis
    - Extract segmental muscle mass data (seg_muscle_*)
    - Calculate trends for each body segment
    - _Requirements: 2.6_
  
  - [x] 3.4 Write property tests for Body_Comp_Analyzer
    - **Property 1: Lean Mass Calculation Correctness**
    - **Property 10: Body Recomposition Detection**
    - **Property 11: Lean Mass Ratio Calculation**
    - **Validates: Requirements 2.1, 2.4, 2.5**

- [x] 4. Implement Strength_Analyzer component
  - [x] 4.1 Create Strength_Analyzer class in `health_report/processing/analysis_engine.py`
    - Implement `calculate_training_volume()`: sets × reps × weight
    - Group by date and exercise, sum volumes
    - _Requirements: 3.1_
  
  - [x] 4.2 Implement 1RM estimation and progressive overload detection
    - Implement Epley formula: weight × (1 + reps/30)
    - Detect progressive overload: volume trend improving with ≥10% increase
    - _Requirements: 3.2, 3.3_
  
  - [x] 4.3 Implement muscle group aggregation
    - Map exercises to muscle groups
    - Calculate total volume per muscle group
    - Identify strongest progression and groups needing attention
    - _Requirements: 3.5, 3.6_
  
  - [x] 4.4 Implement top exercises selection
    - Rank exercises by training frequency
    - Select top 5 exercises
    - _Requirements: 3.4_
  
  - [x] 4.5 Write property tests for Strength_Analyzer
    - **Property 2: Training Volume Calculation Correctness**
    - **Property 3: Epley 1RM Formula Correctness**
    - **Property 12: Progressive Overload Detection**
    - **Property 13: Top Exercises Selection**
    - **Property 14: Muscle Group Volume Aggregation**
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

- [x] 5. Checkpoint - Ensure all analyzer tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Implement Correlation_Analyzer component
  - [x] 6.1 Create Correlation_Analyzer class in `health_report/processing/analysis_engine.py`
    - Implement `compute_correlations()` using pandas.DataFrame.corr()
    - Calculate Pearson correlation coefficients
    - Compute p-values using scipy.stats.pearsonr
    - _Requirements: 4.1, 4.2_
  
  - [x] 6.2 Implement correlation insights generation
    - Identify top 3 factors correlated with fitness level
    - Generate actionable insights from correlation patterns
    - Detect sleep-recovery correlations
    - _Requirements: 4.4, 4.5, 4.6_
  
  - [x] 6.3 Write property tests for Correlation_Analyzer
    - **Property 16: Statistical Significance Identification**
    - **Property 17: Top Correlation Factors Selection**
    - **Property 37: Insight Generation from Correlations**
    - **Validates: Requirements 4.2, 4.4, 4.5, 4.6**

- [x] 7. Implement Training_Load_Analyzer component
  - [x] 7.1 Create Training_Load_Analyzer class in `health_report/processing/analysis_engine.py`
    - Implement `calculate_acwr()`: 7-day rolling avg / 28-day rolling avg
    - Calculate acute and chronic training loads
    - _Requirements: 5.1, 5.2_
  
  - [x] 7.2 Implement ACWR zone classification
    - Classify zones: undertraining (<0.8), optimal (0.8-1.3), elevated (1.3-1.5), injury risk (>1.5)
    - Count days in each zone
    - _Requirements: 5.3_
  
  - [x] 7.3 Implement recovery time analysis
    - Identify high-intensity workouts (>80th percentile)
    - Calculate average time between workouts where RHR/HRV normalize
    - Detect effective load management patterns
    - _Requirements: 5.4, 5.5, 5.6_
  
  - [x] 7.4 Write property tests for Training_Load_Analyzer
    - **Property 4: ACWR Calculation Correctness**
    - **Property 18: ACWR Zone Classification**
    - **Property 38: Recovery Time Calculation**
    - **Property 39: Effective Load Management Identification**
    - **Validates: Requirements 5.2, 5.3, 5.5, 5.6**

- [x] 8. Implement Analysis_Engine orchestrator
  - [x] 8.1 Create Analysis_Engine class in `health_report/processing/analysis_engine.py`
    - Initialize with DailyMetrics, optional Fitbod/Workout DataFrames
    - Implement input validation with range checking
    - Validate body_fat_pct (0-1.0), weight_kg (>0), VO2 max (10-100), RHR (30-200), HRV (0-300)
    - _Requirements: 10.1, 10.5, 10.6_
    - **✅ COMPLETED**: Full initialization with validation
  
  - [x] 8.2 Implement fitness trends analysis method
    - Orchestrate Trend_Analyzer for VO2 max, RHR, HRV, HR recovery
    - Compute composite fitness score (weighted average)
    - Identify significant improvements (≥5% change)
    - Return FitnessTrendResult
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_
    - **✅ COMPLETED**: analyze_fitness_trends() fully implemented with composite scoring
  
  - [x] 8.3 Implement body composition analysis method
    - Orchestrate Body_Comp_Analyzer
    - Calculate lean mass trends
    - Detect recomposition patterns
    - Return BodyCompResult
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_
    - **✅ COMPLETED**: analyze_body_composition() fully implemented
  
  - [x] 8.4 Implement strength progression analysis method
    - Orchestrate Strength_Analyzer
    - Extract Fitbod data if available
    - Calculate volume trends and 1RM estimates
    - Return StrengthResult
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 10.2_
  
  - [x] 8.5 Implement correlation analysis method
    - Orchestrate Correlation_Analyzer
    - Build correlation matrix for all available metrics
    - Identify significant correlations
    - Return CorrelationResult
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_
    - **✅ COMPLETED**: analyze_correlations() fully implemented with insights
  
  - [x] 8.6 Implement training load analysis method
    - Orchestrate Training_Load_Analyzer
    - Extract workout data if available
    - Calculate ACWR and zone distribution
    - Return TrainingLoadResult
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 10.3_
  
  - [x] 8.7 Write property tests for Analysis_Engine orchestration
    - **Property 32: Conditional Data Extraction**
    - **Property 33: Input Validation Range Checking**
    - **Property 34: Validation Error Message Completeness**
    - **Validates: Requirements 10.2, 10.3, 10.4, 10.5, 10.6**

- [x] 9. Implement time period comparison and data quality
  - [x] 9.1 Implement time period comparison method
    - Divide analysis period into equal segments (month/quarter)
    - Calculate average values for each period
    - Compute percentage changes between consecutive periods
    - Identify consistent improvements
    - Compare recent 3 months to earliest 3 months (if ≥6 months data)
    - Return PeriodComparison
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_
  
  - [x] 9.2 Implement data quality validation method
    - Calculate completeness percentage for each metric
    - Identify gaps exceeding 7 days
    - Flag metrics with <50% completeness
    - Handle multiple data sources with prioritization
    - Generate recommendations for improving data collection
    - Return DataQualityReport
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_
  
  - [x] 9.3 Write property tests for time period and data quality
    - **Property 20: Time Period Segmentation**
    - **Property 21: Period Average Calculation**
    - **Property 22: Percentage Change Between Periods**
    - **Property 23: Consistent Improvement Detection**
    - **Property 24: Data Completeness Calculation**
    - **Property 25: Insufficient Data Exclusion**
    - **Property 26: Gap Detection**
    - **Property 27: Data Source Prioritization**
    - **Property 43: Baseline Period Comparison**
    - **Validates: Requirements 7.1, 7.2, 7.4, 7.5, 7.6, 8.1, 8.2, 8.4, 8.6**

- [x] 10. Implement progress summary generation
  - [x] 10.1 Implement progress summary method in Analysis_Engine
    - Aggregate all analysis results
    - Assign progress ratings (excellent/good/moderate/minimal/declining)
    - Calculate overall score: fitness × 0.4 + body_comp × 0.3 + strength × 0.3
    - Identify most improved and needs attention metrics
    - Generate month-over-month comparisons for last 3 months
    - Generate 3-5 data-driven recommendations
    - Return ProgressSummary
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_
  
  - [x] 10.2 Write property tests for progress summary
    - **Property 9: Significance Threshold Detection**
    - **Property 40: Progress Rating Assignment**
    - **Property 41: Most Improved Metric Selection**
    - **Property 42: Recommendation Generation from Gaps**
    - **Validates: Requirements 1.5, 3.7, 6.2, 6.5, 6.6, 8.5**

- [x] 11. Checkpoint - Ensure all Analysis_Engine tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Implement CSV export functionality
  - [x] 12.1 Implement CSV export method in Analysis_Engine
    - Create export_to_csv() method
    - Include columns: metric_name, baseline_value, current_value, change_percentage, trend_direction, statistical_significance
    - Export all calculated metrics, trends, and correlations
    - Handle file I/O errors gracefully
    - _Requirements: 9.5, 9.6_
  
  - [x] 12.2 Write property tests for CSV export
    - **Property 30: CSV Export Schema Completeness**
    - **Validates: Requirements 9.5, 9.6**

- [x] 13. Implement Progress_Report_Section
  - [x] 13.1 Create ProgressReportSection class in `health_report/reporting/sections/progress.py`
    - Inherit from ReportSection base class
    - Implement metadata property with section info
    - Define required_metrics: ["rhr", "hrv"]
    - Define optional_metrics: all other fitness/body comp/strength metrics
    - Set order=11 (after existing sections)
    - _Requirements: 10.1_
  
  - [x] 13.2 Implement can_generate() method
    - Check if required metrics have sufficient data (≥50% completeness)
    - Return True if minimum data available for basic analysis
    - _Requirements: 8.2, 10.4_
  
  - [x] 13.3 Implement generate() method skeleton
    - Accept DailyMetrics, VisualizationEngine, output_dir, and kwargs
    - Initialize Analysis_Engine with input data
    - Call all analysis methods
    - Handle missing data gracefully (partial analysis)
    - Return Path to generated PNG or None if insufficient data
    - _Requirements: 10.1, 10.4_

- [x] 14. Implement visualization panels
  - [x] 14.1 Create executive summary panel
    - Display overall progress score (0-100)
    - Show fitness, body comp, strength ratings
    - Highlight most improved and needs attention metrics
    - Use consistent color coding (green=improving, red=declining, gray=stable)
    - _Requirements: 6.1, 6.2, 6.5, 9.2_
  
  - [x] 14.2 Create fitness trends panel
    - Plot VO2 max, RHR, HRV, HR recovery time series
    - Add trend lines with confidence intervals
    - Annotate with rate of change values
    - Highlight significant improvements (≥5%)
    - _Requirements: 1.4, 1.5, 9.2, 9.3_
  
  - [x] 14.3 Create body composition panel
    - Plot weight, body fat %, lean mass with 7-day rolling averages
    - Add trend lines
    - Highlight recomposition patterns
    - Include segmental muscle distribution if data available
    - _Requirements: 2.3, 2.6, 9.2, 9.3_
  
  - [x] 14.4 Create strength progression panel
    - Plot volume trends for top 5 exercises
    - Show 1RM estimates
    - Highlight exercises with ≥10% volume increase
    - Display muscle group progression summary
    - _Requirements: 3.4, 3.6, 3.7, 9.2, 9.3_
  
  - [x] 14.5 Create correlation matrix panel
    - Generate heatmap of correlation coefficients
    - Use color coding for correlation strength
    - Annotate significant correlations (p < 0.05)
    - _Requirements: 4.3, 9.2_
  
  - [x] 14.6 Create training load panel
    - Plot ACWR over time
    - Add zone shading (undertraining/optimal/injury risk)
    - Highlight periods exceeding safe thresholds
    - _Requirements: 5.3, 5.4, 9.2, 9.3_
  
  - [x] 14.7 Create time comparison panel
    - Display side-by-side comparison of time periods
    - Show percentage changes between periods
    - Highlight consistent improvements
    - Include baseline vs. recent comparison
    - _Requirements: 7.3, 7.5, 7.6, 9.2_
  
  - [x] 14.8 Write property tests for visualization
    - **Property 28: Visualization Color Consistency**
    - **Property 35: Visualization Panel Completeness**
    - **Property 36: Segmental Muscle Display Conditional**
    - **Validates: Requirements 9.1, 9.2, 1.4, 2.3, 2.6, 3.4, 4.3, 5.3, 7.3**

- [x] 15. Implement visualization generation and export
  - [x] 15.1 Complete generate() method in ProgressReportSection
    - Create multi-panel figure (11" × 14")
    - Generate all panels using VisualizationEngine
    - Arrange panels in logical layout
    - Handle empty panels for missing data categories
    - _Requirements: 9.1_
  
  - [x] 15.2 Implement PNG export
    - Save figure as PNG at 150 DPI
    - Handle file I/O errors
    - Return Path to saved file
    - _Requirements: 9.4_
  
  - [x] 15.3 Write property tests for export
    - **Property 29: PNG Export Format**
    - **Property 31: DailyMetrics Input Compatibility**
    - **Validates: Requirements 9.4, 10.1**

- [x] 16. Integration and registration
  - [x] 16.1 Register ProgressReportSection in section registry
    - Import ProgressReportSection in appropriate registry module
    - Register section with SectionRegistry
    - Verify section appears in report generation
    - _Requirements: 10.1_
  
  - [x] 16.2 Add CSV export to report generation workflow
    - Call Analysis_Engine.export_to_csv() during report generation
    - Save CSV to output directory
    - _Requirements: 9.5, 9.6_
  
  - [x] 16.3 Write integration tests
    - Test end-to-end report generation with sample data
    - Verify PNG and CSV outputs created
    - Test with missing optional data sources
    - Test error handling for invalid data

- [x] 17. Final checkpoint - Ensure all tests pass
  - Run full test suite including all property tests (100 iterations minimum)
  - Verify line coverage ≥90% for Analysis_Engine and analyzers
  - Verify branch coverage ≥85% for conditional logic
  - Ensure all 43 correctness properties have passing tests
  - Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property tests validate universal correctness properties using hypothesis library
- Unit tests validate specific examples and edge cases
- The implementation follows a modular architecture with specialized analyzers
- All components handle missing data gracefully through partial analysis
- Visualization uses consistent color coding across all panels
