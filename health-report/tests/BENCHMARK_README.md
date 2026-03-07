# Performance Benchmark Suite

This directory contains the performance benchmark suite for the Health Report System. The benchmark measures and compares the performance of the refactored modular system against baseline metrics.

## Overview

The benchmark suite tracks the following metrics:

- **Parsing Time**: Time to parse Apple Health XML and Fitbod CSV data
- **Processing Time**: Time to process parsed data into daily metrics
- **Visualization Time**: Time to generate visualizations and assemble the PDF report
- **Total Time**: End-to-end execution time
- **Peak Memory Usage**: Maximum memory consumption during execution

## Requirements Validation

This benchmark validates the following requirements:

- **Requirement 10.1**: Processing a full year of data within 110% of baseline runtime
- **Requirement 10.2**: Streaming data processing to avoid loading entire datasets into memory
- **Requirement 10.3**: Maintaining optimized implementations for performance-critical operations
- **Requirement 10.5**: Logging warnings when memory usage exceeds reasonable limits

## Usage

### Basic Benchmark Run

Run a benchmark with your data:

```bash
python tests/benchmark.py \
    --zip data/exportar.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31
```

### Save Baseline Results

To establish a baseline for future comparisons:

```bash
python tests/benchmark.py \
    --zip data/exportar.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --save-baseline baseline_results.json
```

### Compare Against Baseline

To compare current performance against a saved baseline:

```bash
python tests/benchmark.py \
    --zip data/exportar.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --baseline baseline_results.json
```

The benchmark will:
- Display both baseline and current results
- Calculate performance ratios for each metric
- Log warnings if any metric exceeds 110% of baseline
- Return exit code 1 if performance regression is detected

### Custom Output Directory

Specify a custom output directory for benchmark artifacts:

```bash
python tests/benchmark.py \
    --zip data/exportar.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --output ./output/my_benchmark
```

## Command-Line Options

| Option | Description | Required |
|--------|-------------|----------|
| `--zip` | Path to Apple Health export.zip file | Yes (or --xml) |
| `--xml` | Path to extracted Apple Health export.xml file | Yes (or --zip) |
| `--fitbod` | Path to Fitbod CSV export file | No |
| `--start` | Start date in YYYY-MM-DD format | Yes |
| `--end` | End date in YYYY-MM-DD format | Yes |
| `--output` | Output directory (default: ./output/benchmark) | No |
| `--baseline` | Path to baseline JSON file for comparison | No |
| `--save-baseline` | Save results as baseline to specified JSON file | No |

## Output

The benchmark produces:

1. **Console Output**: Detailed timing and memory metrics for each phase
2. **PDF Report**: Generated report in the output directory (for verification)
3. **Baseline JSON** (optional): Serialized results for future comparisons

### Example Output

```
================================================================================
                  HEALTH REPORT SYSTEM - PERFORMANCE BENCHMARK                  
================================================================================

Configuration:
  Data Source:   data/exportar.zip
  Fitbod:        data/WorkoutExport.csv
  Date Range:    2024-01-01 to 2024-12-31
  Output:        ./output/benchmark

[1/4] Parsing data sources...
  ✓ Parsed 1,234,567 records, 365 sleep intervals, 150 workouts
  ✓ Parsing completed in 12.345 seconds

[2/4] Processing data into daily metrics...
  ✓ Processed 365 days with 50 metrics
  ✓ Processing completed in 3.456 seconds

[3/4] Generating visualizations and report...
  ✓ Generated report: ./output/benchmark/benchmark_report.pdf
  ✓ Visualization completed in 23.456 seconds

[4/4] Finalizing benchmark...
  ✓ Total time: 39.257 seconds
  ✓ Peak memory: 512.34 MB

================================================================================
                          Current Benchmark Results                            
================================================================================
  Parsing Time:             12.345 seconds
  Processing Time:           3.456 seconds
  Visualization Time:       23.456 seconds
  Total Time:               39.257 seconds
  Peak Memory:             512.34 MB
--------------------------------------------------------------------------------
  Records Parsed:        1,234,567
  Sleep Intervals:             365
  Workouts:                    150
  Days Processed:              365
  Metrics Generated:            50
================================================================================
```

### Baseline Comparison Output

When comparing against a baseline:

```
================================================================================
                          PERFORMANCE COMPARISON                               
================================================================================

Parsing Time:
  Baseline:         12.000 seconds
  Current:          12.345 seconds
  Ratio:            102.88% ✓ PASS

Processing Time:
  Baseline:          3.200 seconds
  Current:           3.456 seconds
  Ratio:            108.00% ✓ PASS

Visualization Time:
  Baseline:         22.000 seconds
  Current:          23.456 seconds
  Ratio:            106.62% ✓ PASS

Total Time:
  Baseline:         37.200 seconds
  Current:          39.257 seconds
  Ratio:            105.53% ✓ PASS

Peak Memory:
  Baseline:        500.00 MB
  Current:         512.34 MB
  Ratio:            102.47% ✓ PASS

================================================================================
              ✓ ALL PERFORMANCE METRICS WITHIN ACCEPTABLE RANGE                
================================================================================
```

## Performance Thresholds

The benchmark uses a **110% threshold** for all metrics. If any metric exceeds 110% of the baseline:

- A warning is logged to the console
- The metric is marked as **✗ FAIL**
- The benchmark exits with code 1 (failure)

This ensures that performance regressions are caught early in the development process.

## Integration with CI/CD

The benchmark can be integrated into CI/CD pipelines:

```bash
# Run benchmark and compare against baseline
python tests/benchmark.py \
    --zip data/exportar.zip \
    --fitbod data/WorkoutExport.csv \
    --start 2024-01-01 \
    --end 2024-12-31 \
    --baseline baseline_results.json

# Exit code 0 = all metrics within threshold
# Exit code 1 = performance regression detected
```

## Unit Tests

The benchmark infrastructure has comprehensive unit tests:

```bash
# Run benchmark unit tests
python -m pytest tests/unit/test_benchmark.py -v
```

These tests verify:
- BenchmarkResults serialization/deserialization
- Baseline comparison logic
- Threshold detection
- Warning generation
- Edge cases (zero baselines, multiple failures)

## Memory Profiling

The benchmark uses Python's `tracemalloc` module to track peak memory usage. This provides accurate memory consumption metrics without external dependencies.

For more detailed memory profiling, consider using:

```bash
# Memory profiler (requires memory_profiler package)
python -m memory_profiler tests/benchmark.py --zip data/exportar.zip ...

# Or use system tools
/usr/bin/time -l python tests/benchmark.py --zip data/exportar.zip ...
```

## Troubleshooting

### Benchmark Takes Too Long

For faster iteration during development, use a smaller date range:

```bash
python tests/benchmark.py \
    --zip data/exportar.zip \
    --start 2024-12-01 \
    --end 2024-12-31
```

### Memory Warnings

If peak memory exceeds 2GB, the system logs warnings. To investigate:

1. Check the number of records being processed
2. Verify streaming processing is working correctly
3. Profile memory usage with detailed tools
4. Consider processing data in smaller chunks

### Baseline Comparison Fails

If baseline comparison consistently fails:

1. Verify you're using the same data and date range
2. Check for recent code changes that may affect performance
3. Profile the slow components to identify bottlenecks
4. Consider updating the baseline if intentional changes were made

## Best Practices

1. **Establish Baseline Early**: Create a baseline before making performance-critical changes
2. **Use Consistent Data**: Always use the same dataset for fair comparisons
3. **Run Multiple Times**: Performance can vary; run benchmarks multiple times for accuracy
4. **Monitor Trends**: Track performance over time to catch gradual regressions
5. **Document Changes**: When updating baselines, document why performance changed

## Related Files

- `tests/benchmark.py`: Main benchmark script
- `tests/unit/test_benchmark.py`: Unit tests for benchmark infrastructure
- `baseline_results.json`: Example baseline results file (not in repo)

## References

- Design Document: `.kiro/specs/architecture-refactor/design.md`
- Requirements: `.kiro/specs/architecture-refactor/requirements.md` (Section 10)
- Tasks: `.kiro/specs/architecture-refactor/tasks.md` (Task 21.1)
