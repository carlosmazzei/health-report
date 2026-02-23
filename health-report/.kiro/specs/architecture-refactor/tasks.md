# Implementation Plan: Health Report System Architecture Refactor

## Overview

This plan transforms the monolithic health-report.py system (~3,800 lines) into a modular, plugin-based architecture with clear separation of concerns. The implementation follows a bottom-up approach: building foundational components first (parsers, processors), then visualization and reporting layers, and finally integration and testing. Each task builds incrementally, with checkpoints to validate functionality before proceeding.

## Tasks

- [x] 1. Set up project structure and base infrastructure
  - Create modular package structure with health_report/ directory
  - Create all package directories: config/, parsers/, processing/, visualization/, reporting/, utils/
  - Create __init__.py files for all packages
  - Set up base exception hierarchy in utils/errors.py
  - Set up logging configuration in utils/logging.py
  - Create pyproject.toml or setup.py with dependencies (pandas, matplotlib, pyyaml, hypothesis, pytest)
  - _Requirements: 9.1, 9.5_

- [ ] 2. Implement configuration management system
  - [x] 2.1 Create configuration data classes and schema
    - Define all configuration dataclasses in config/schema.py (DataSourceConfig, DateRangeConfig, OutputConfig, SectionsConfig, VisualizationConfig, LoggingConfig, Config)
    - _Requirements: 8.1, 8.2, 8.3_
  
  - [x] 2.2 Implement configuration manager
    - Write ConfigManager class in config/manager.py with load(), _parse_config(), _default_config(), and validate() methods
    - Implement YAML parsing and validation logic
    - Implement default configuration matching current CLI behavior
    - _Requirements: 8.1, 8.4, 8.5_
  
  - [x] 2.3 Write unit tests for configuration manager
    - Test valid configuration loading
    - Test invalid configuration validation (malformed YAML, invalid dates, missing files)
    - Test default configuration generation
    - _Requirements: 8.4_
  
  - [x] 2.4 Write property test for configuration validation
    - **Property 11: Configuration Validation**
    - **Validates: Requirements 8.4**

- [ ] 3. Implement parser interfaces and base classes
  - [x] 3.1 Create parsed data structures
    - Define ParsedRecord, ParsedSleepRecord, ParsedWorkout dataclasses in parsers/base.py
    - _Requirements: 1.3_
  
  - [x] 3.2 Create DataParser interface and ParserRegistry
    - Define DataParser abstract base class with parse(), validate(), and supported_metrics property
    - Implement ParserRegistry class with register(), get(), and list_parsers() methods
    - _Requirements: 1.1, 5.1_
  
  - [x] 3.3 Create common parsing utilities
    - Write utility functions in parsers/utils.py for date parsing, unit conversion, and data validation
    - _Requirements: 1.4_
  
  - [x] 3.4 Write unit tests for parser base classes
    - Test ParserRegistry registration and retrieval
    - Test parsed data structure creation
    - _Requirements: 1.1_

- [ ] 4. Implement Apple Health parser
  - [x] 4.1 Implement Apple Health XML parser
    - Create AppleHealthParser class in parsers/apple_health.py
    - Implement parse() method to extract quantity records, sleep records, and workouts from XML
    - Implement validate() method to check XML structure
    - Implement supported_metrics property listing all Apple Health metrics
    - Handle both direct XML files and ZIP archives
    - _Requirements: 1.1, 1.2, 1.3, 1.4_
  
  - [~] 4.2 Write unit tests for Apple Health parser
    - Test parsing valid XML data
    - Test error handling for malformed XML
    - Test ZIP archive extraction
    - Test metric name standardization
    - _Requirements: 1.4, 6.1_
  
  - [~] 4.3 Write property test for Apple Health parser
    - **Property 1: Parser Round-Trip Preservation**
    - **Validates: Requirements 1.5**
  
  - [~] 4.4 Write property test for parser error handling
    - **Property 2: Parser Error Handling**
    - **Validates: Requirements 1.4**

- [ ] 5. Implement Fitbod parser
  - [~] 5.1 Implement Fitbod CSV parser
    - Create FitbodParser class in parsers/fitbod.py
    - Implement parse() method to extract workout records from CSV
    - Implement validate() method to check CSV format
    - Implement supported_metrics property
    - Map Fitbod exercise names to standardized workout types
    - _Requirements: 1.1, 1.2, 1.3, 1.4_
  
  - [~] 5.2 Write unit tests for Fitbod parser
    - Test parsing valid CSV data
    - Test error handling for malformed CSV
    - Test exercise name mapping
    - _Requirements: 1.4, 6.1_

- [~] 6. Checkpoint - Ensure parser tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Implement data processing layer
  - [~] 7.1 Create data structure definitions
    - Define DailyMetrics class in processing/schema.py with DataFrame wrapper
    - Implement to_csv() and get_metric() methods
    - Document all metric names and their meanings
    - _Requirements: 2.1, 12.4_
  
  - [~] 7.2 Implement daily metrics builder
    - Create DataProcessor class in processing/processor.py
    - Implement _build_daily_dataframe() to create date-indexed DataFrame
    - _Requirements: 2.1, 2.2_
  
  - [~] 7.3 Implement record aggregation
    - Implement _aggregate_records() method for quantity metrics
    - Apply sum aggregation for steps, calories, distance, etc.
    - Apply mean aggregation for heart rate, HRV, weight, etc.
    - _Requirements: 2.1, 2.5_
  
  - [~] 7.4 Implement sleep aggregation
    - Implement _aggregate_sleep() method
    - Assign sleep metrics to wake-up date (morning after)
    - Calculate sleep efficiency and total sleep time
    - _Requirements: 2.1, 2.5_
  
  - [~] 7.5 Implement workout aggregation
    - Implement _aggregate_workouts() method
    - Sum workout load by day
    - _Requirements: 2.1, 2.5_
  
  - [~] 7.6 Implement derived metrics computation
    - Implement _compute_derived_metrics() method
    - Calculate lean mass from weight and body fat percentage
    - Calculate ACWR (Acute:Chronic Workload Ratio)
    - Calculate running form score from running metrics
    - _Requirements: 2.4, 2.5_
  
  - [~] 7.7 Implement rolling averages
    - Implement _compute_rolling_averages() method
    - Calculate 7-day rolling averages for specified metrics
    - _Requirements: 2.5_
  
  - [~] 7.8 Wire processor components together
    - Implement main process() method that calls all aggregation and computation methods in sequence
    - _Requirements: 2.1, 2.2_
  
  - [~] 7.9 Write unit tests for data processor
    - Test daily dataframe creation
    - Test each aggregation method with sample data
    - Test derived metric calculations
    - Test rolling average calculations
    - _Requirements: 2.4, 6.2_
  
  - [~] 7.10 Write property test for processor idempotence
    - **Property 3: Data Processor Idempotence**
    - **Validates: Requirements 2.3**

- [ ] 8. Implement metric conflict resolution
  - [~] 8.1 Add multi-source metric merging
    - Extend DataProcessor to handle multiple parsed data sources
    - Implement priority-based conflict resolution for duplicate metrics
    - _Requirements: 5.4_
  
  - [~] 8.2 Write property test for metric conflict resolution
    - **Property 8: Metric Conflict Resolution**
    - **Validates: Requirements 5.4**

- [~] 9. Checkpoint - Ensure processing tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Implement visualization engine
  - [~] 10.1 Create visualization configuration and theme
    - Define VisualizationConfig dataclass in visualization/theme.py
    - Implement theme application with matplotlib rcParams
    - Define color schemes and styling constants
    - _Requirements: 3.4_
  
  - [~] 10.2 Implement visualization engine core
    - Create VisualizationEngine class in visualization/engine.py
    - Implement _apply_theme() method
    - Implement create_figure() method with standard styling
    - Implement save_figure() method supporting PNG, PDF, SVG formats
    - _Requirements: 3.1, 3.3_
  
  - [~] 10.3 Implement common plotting utilities
    - Create utility functions in visualization/utils.py
    - Implement scatter_line() for scatter plots with trend lines
    - Implement annotate_trend() for trend annotations
    - _Requirements: 3.1_
  
  - [~] 10.4 Write unit tests for visualization engine
    - Test figure creation with standard styling
    - Test saving in multiple formats
    - Test theme application
    - _Requirements: 6.3_
  
  - [~] 10.5 Write property test for visualization idempotence
    - **Property 4: Visualization Idempotence**
    - **Validates: Requirements 3.5**
  
  - [~] 10.6 Write property test for format support
    - **Property 5: Visualization Format Support**
    - **Validates: Requirements 3.3**

- [ ] 11. Implement report section interface and registry
  - [~] 11.1 Create report section base classes
    - Define SectionMetadata dataclass in reporting/sections/base.py
    - Define ReportSection abstract base class with metadata property, can_generate(), and generate() methods
    - _Requirements: 4.1, 4.3_
  
  - [~] 11.2 Create section registry
    - Implement SectionRegistry class in reporting/generator.py
    - Implement register(), get(), and list_sections() methods
    - _Requirements: 4.1, 4.4_
  
  - [~] 11.3 Write unit tests for section registry
    - Test section registration and retrieval
    - Test section ordering
    - _Requirements: 4.1, 4.4_

- [ ] 12. Implement report sections (9 sections)
  - [~] 12.1 Implement Recovery Dashboard section
    - Create RecoveryDashboardSection class in reporting/sections/recovery.py
    - Generate multi-panel visualization with RHR, HRV, VO2max, wrist temp, HR recovery
    - Declare required metrics: rhr, hrv, vo2max, wrist_temp_delta, hr_recovery
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.2 Implement Sleep Analysis section
    - Create SleepAnalysisSection class in reporting/sections/sleep.py
    - Generate sleep stage breakdown and efficiency charts
    - Declare required metrics: sleep_rem_min, sleep_core_min, sleep_deep_min, sleep_efficiency
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.3 Implement Training Load section
    - Create TrainingLoadSection class in reporting/sections/training.py
    - Generate ACWR chart with acute/chronic workload
    - Declare required metrics: workout_load, acwr_acute, acwr_chronic, acwr
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.4 Implement Body Composition section
    - Create BodyCompositionSection class in reporting/sections/body_comp.py
    - Generate weight, body fat, lean mass, and segmental composition charts
    - Declare required metrics: weight_kg, body_fat_pct, lean_mass_kg, muscle_mass_kg
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.5 Implement Strength Progression section
    - Create StrengthProgressionSection class in reporting/sections/strength.py
    - Generate strength progression charts from Fitbod data
    - Declare required metrics: Fitbod workout data
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.6 Implement Correlations section
    - Create CorrelationsSection class in reporting/sections/correlations.py
    - Generate correlation matrix and scatter plots
    - Declare required metrics: multiple metrics for correlation analysis
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.7 Implement Running Form section
    - Create RunningFormSection class in reporting/sections/running.py
    - Generate running power, cadence, stride, vertical oscillation, GCT charts
    - Declare required metrics: run_power_w, run_cadence_spm, run_stride_m, run_vert_osc_cm, run_gct_ms
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.8 Implement Wellness section
    - Create WellnessSection class in reporting/sections/wellness.py
    - Generate charts for SpO2, respiratory rate, noise exposure, daylight, mindfulness
    - Declare required metrics: spo2, resp_rate, noise_db, daylight_min, mindful_min
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.9 Implement Workout Deep Dive section
    - Create WorkoutDeepDiveSection class in reporting/sections/workout.py
    - Generate detailed workout analysis charts
    - Declare required metrics: workout data with detailed statistics
    - _Requirements: 4.2, 4.3_
  
  - [~] 12.10 Write unit tests for report sections
    - Test can_generate() logic for each section
    - Test generate() with sample data
    - Test handling of missing optional metrics
    - _Requirements: 4.3, 4.5, 6.4_

- [~] 13. Checkpoint - Ensure section tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 14. Implement insights generation
  - [~] 14.1 Create insights generator
    - Implement insights generation logic in reporting/insights.py
    - Generate text insights from daily metrics (trends, anomalies, recommendations)
    - _Requirements: 4.2_
  
  - [~] 14.2 Write unit tests for insights generation
    - Test insight generation with various data patterns
    - Test handling of missing data
    - _Requirements: 6.4_

- [ ] 15. Implement PDF builder
  - [~] 15.1 Create PDF assembly logic
    - Implement PDF builder in reporting/pdf_builder.py
    - Assemble section images into multi-page PDF
    - Add title page, insights page, and section pages
    - Support compatibility mode for byte-identical output
    - _Requirements: 7.1, 7.5_
  
  - [~] 15.2 Write unit tests for PDF builder
    - Test PDF assembly with multiple sections
    - Test handling of missing sections
    - Test compatibility mode
    - _Requirements: 7.1, 7.5_

- [ ] 16. Implement report generator
  - [~] 16.1 Create report generator orchestration
    - Implement ReportGenerator class in reporting/generator.py
    - Implement generate() method that orchestrates section generation
    - Implement section dependency checking and skipping logic
    - Implement error handling with graceful degradation
    - Call insights generation and PDF building
    - _Requirements: 4.1, 4.4, 4.5, 11.3_
  
  - [~] 16.2 Write unit tests for report generator
    - Test section execution order
    - Test section skipping when dependencies not met
    - Test error handling and graceful degradation
    - _Requirements: 4.4, 4.5, 11.3_
  
  - [~] 16.3 Write property test for section execution order
    - **Property 6: Section Execution Order**
    - **Validates: Requirements 4.4**
  
  - [~] 16.4 Write property test for section dependency handling
    - **Property 7: Section Dependency Handling**
    - **Validates: Requirements 4.5**
  
  - [~] 16.5 Write property test for section failure isolation
    - **Property 14: Section Failure Isolation**
    - **Validates: Requirements 11.3**

- [ ] 17. Implement CLI interface
  - [~] 17.1 Create command-line interface
    - Implement CLI in cli.py using argparse
    - Support all current command-line arguments
    - Add --config option for configuration file
    - Maintain backward compatibility with current CLI
    - _Requirements: 7.4, 8.1_
  
  - [~] 17.2 Wire all components together in CLI
    - Load configuration
    - Initialize parser registry and register parsers
    - Parse data from all enabled sources
    - Process data into daily metrics
    - Export CSV files
    - Initialize visualization engine
    - Initialize section registry and register sections
    - Generate report
    - Handle errors and logging
    - _Requirements: 1.2, 2.1, 4.1, 7.4, 11.4_
  
  - [~] 17.3 Write integration tests for CLI
    - Test end-to-end execution with sample data
    - Test error handling for missing files
    - Test configuration file loading
    - _Requirements: 7.4_

- [~] 18. Checkpoint - Ensure integration tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 19. Implement error handling and logging
  - [~] 19.1 Enhance error messages with context
    - Update ParseError to include file path and line number
    - Update ProcessingError to include metric name and input values
    - Update SectionError to include section name
    - _Requirements: 11.1, 11.2, 11.3_
  
  - [~] 19.2 Implement logging throughout system
    - Add INFO logging for major milestones (parsing complete, processing started, section generated)
    - Add WARNING logging for non-fatal issues (missing optional data, skipped sections)
    - Add ERROR logging for fatal errors
    - Support configurable log levels from configuration
    - _Requirements: 11.4, 11.5_
  
  - [~] 19.3 Write property test for parser error messages
    - **Property 12: Parser Error Messages**
    - **Validates: Requirements 11.1**
  
  - [~] 19.4 Write property test for processor error messages
    - **Property 13: Processor Error Messages**
    - **Validates: Requirements 11.2**

- [ ] 20. Implement backward compatibility validation
  - [~] 20.1 Create backward compatibility test suite
    - Create regression test in tests/test_integration.py
    - Process known dataset with refactored system
    - Compare CSV outputs column-by-column with baseline
    - Compare PDF content with baseline
    - Assert numerical equivalence within tolerance
    - _Requirements: 7.1, 7.2, 7.3_
  
  - [~] 20.2 Write property test for CSV schema compatibility
    - **Property 9: CSV Schema Compatibility**
    - **Validates: Requirements 7.2**
  
  - [~] 20.3 Write property test for numerical equivalence
    - **Property 10: Numerical Equivalence**
    - **Validates: Requirements 7.3**

- [ ] 21. Implement performance benchmarking
  - [~] 21.1 Create performance benchmark suite
    - Create benchmark script in tests/benchmark.py
    - Measure parsing time, processing time, visualization time, total time
    - Compare against baseline (current system)
    - Log warnings if refactored system exceeds 110% of baseline
    - Monitor peak memory usage
    - _Requirements: 10.1, 10.2, 10.3, 10.5_
  
  - [~] 21.2 Add performance tests
    - Test processing 1 year of data (365 days, ~500K records)
    - Test memory usage stays under 2GB
    - _Requirements: 10.1, 10.2_

- [ ] 22. Create documentation
  - [~] 22.1 Write API documentation
    - Document all public interfaces with docstrings
    - Document DataParser interface with examples
    - Document ReportSection interface with examples
    - Document DailyMetrics schema
    - _Requirements: 12.1, 12.2, 12.3, 12.4_
  
  - [~] 22.2 Create example custom parser
    - Create example parser for a hypothetical data source (e.g., Garmin, Oura Ring)
    - Document step-by-step process for adding new parsers
    - _Requirements: 5.5, 12.2_
  
  - [~] 22.3 Create example custom report section
    - Create example report section with complete implementation
    - Document step-by-step process for adding new sections
    - _Requirements: 12.3_
  
  - [~] 22.4 Write migration guide
    - Document migration process from monolithic to modular architecture
    - Provide comparison of old vs new code organization
    - Document breaking changes and migration steps
    - _Requirements: 12.5_

- [~] 23. Final checkpoint - Ensure all tests pass
  - Run full test suite (unit tests + property tests)
  - Run backward compatibility tests
  - Run performance benchmarks
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation throughout implementation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The implementation follows a bottom-up approach: parsers → processing → visualization → reporting → integration
- All code should maintain backward compatibility with the current system
- Configuration management is implemented early to support all subsequent components
- Error handling and logging are integrated throughout, with dedicated enhancement tasks near the end
