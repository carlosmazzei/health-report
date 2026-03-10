#!/usr/bin/env python3
"""Performance benchmark suite for the Health Report System.

This script measures and compares the performance of the refactored modular
system against the baseline (original monolithic system). It tracks:
- Parsing time
- Processing time
- Visualization time
- Total execution time
- Peak memory usage

The benchmark logs warnings if the refactored system exceeds 110% of the
baseline performance.

Usage:
    python tests/benchmark.py --zip data/exportar.zip --fitbod data/WorkoutExport.csv --start 2024-01-01 --end 2024-12-31
    
    # With baseline comparison
    python tests/benchmark.py --zip data/exportar.zip --fitbod data/WorkoutExport.csv --start 2024-01-01 --end 2024-12-31 --baseline baseline_results.json
    
    # Save results for future comparison
    python tests/benchmark.py --zip data/exportar.zip --fitbod data/WorkoutExport.csv --start 2024-01-01 --end 2024-12-31 --save-baseline baseline_results.json

Validates: Requirements 10.1, 10.2, 10.3, 10.5
"""

import argparse
import json
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from health_report.config.manager import ConfigManager
from health_report.config.schema import Config, DataSourceConfig, DateRangeConfig, OutputConfig
from health_report.parsers.base import ParserRegistry
from health_report.parsers.apple_health import AppleHealthParser
from health_report.parsers.fitbod import FitbodParser
from health_report.processing.processor import DataProcessor
from health_report.visualization.engine import VisualizationEngine
from health_report.visualization.theme import VisualizationConfig
from health_report.reporting.generator import ReportGenerator, SectionRegistry
from health_report.reporting.sections.recovery import RecoveryDashboardSection
from health_report.reporting.sections.sleep import SleepAnalysisSection
from health_report.reporting.sections.training import TrainingLoadSection
from health_report.reporting.sections.body_comp import BodyCompositionSection
from health_report.reporting.sections.strength import StrengthProgressionSection
from health_report.reporting.sections.correlations import CorrelationsSection
from health_report.reporting.sections.running import RunningFormSection
from health_report.reporting.sections.wellness import WellnessSection
from health_report.reporting.sections.workout import WorkoutDeepDiveSection
from health_report.reporting.sections.progress import ProgressReportSection


class BenchmarkResults:
    """Container for benchmark timing and memory results."""
    
    def __init__(self):
        self.parsing_time: float = 0.0
        self.processing_time: float = 0.0
        self.visualization_time: float = 0.0
        self.total_time: float = 0.0
        self.peak_memory_mb: float = 0.0
        self.record_count: int = 0
        self.sleep_count: int = 0
        self.workout_count: int = 0
        self.days_processed: int = 0
        self.metrics_count: int = 0
    
    def to_dict(self) -> Dict:
        """Convert results to dictionary for JSON serialization."""
        return {
            'parsing_time': self.parsing_time,
            'processing_time': self.processing_time,
            'visualization_time': self.visualization_time,
            'total_time': self.total_time,
            'peak_memory_mb': self.peak_memory_mb,
            'record_count': self.record_count,
            'sleep_count': self.sleep_count,
            'workout_count': self.workout_count,
            'days_processed': self.days_processed,
            'metrics_count': self.metrics_count,
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'BenchmarkResults':
        """Create BenchmarkResults from dictionary."""
        results = cls()
        results.parsing_time = data.get('parsing_time', 0.0)
        results.processing_time = data.get('processing_time', 0.0)
        results.visualization_time = data.get('visualization_time', 0.0)
        results.total_time = data.get('total_time', 0.0)
        results.peak_memory_mb = data.get('peak_memory_mb', 0.0)
        results.record_count = data.get('record_count', 0)
        results.sleep_count = data.get('sleep_count', 0)
        results.workout_count = data.get('workout_count', 0)
        results.days_processed = data.get('days_processed', 0)
        results.metrics_count = data.get('metrics_count', 0)
        return results
    
    def print_summary(self, title: str = "Benchmark Results"):
        """Print formatted summary of results."""
        print(f"\n{'=' * 80}")
        print(f"{title:^80}")
        print(f"{'=' * 80}")
        print(f"  Parsing Time:        {self.parsing_time:>10.3f} seconds")
        print(f"  Processing Time:     {self.processing_time:>10.3f} seconds")
        print(f"  Visualization Time:  {self.visualization_time:>10.3f} seconds")
        print(f"  Total Time:          {self.total_time:>10.3f} seconds")
        print(f"  Peak Memory:         {self.peak_memory_mb:>10.2f} MB")
        print(f"{'-' * 80}")
        print(f"  Records Parsed:      {self.record_count:>10,}")
        print(f"  Sleep Intervals:     {self.sleep_count:>10,}")
        print(f"  Workouts:            {self.workout_count:>10,}")
        print(f"  Days Processed:      {self.days_processed:>10,}")
        print(f"  Metrics Generated:   {self.metrics_count:>10,}")
        print(f"{'=' * 80}\n")


def run_benchmark(
    zip_path: Optional[str],
    xml_path: Optional[str],
    fitbod_path: Optional[str],
    start_date: str,
    end_date: str,
    output_dir: str = "./output/benchmark"
) -> BenchmarkResults:
    """Run the complete benchmark suite.
    
    Args:
        zip_path: Path to Apple Health export.zip
        xml_path: Path to Apple Health export.xml
        fitbod_path: Path to Fitbod CSV export
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        output_dir: Output directory for benchmark results
    
    Returns:
        BenchmarkResults object with timing and memory metrics
    """
    results = BenchmarkResults()
    
    # Start memory tracking
    tracemalloc.start()
    
    # Start total time
    total_start = time.perf_counter()
    
    # Parse dates
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d')
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # ========================================================================
    # PHASE 1: PARSING
    # ========================================================================
    print("\n[1/4] Parsing data sources...")
    parsing_start = time.perf_counter()
    
    # Initialize parser registry
    parser_registry = ParserRegistry()
    parser_registry.register('apple_health', AppleHealthParser())
    parser_registry.register('fitbod', FitbodParser())
    
    # Parse Apple Health data
    parsed_sources = []
    
    if zip_path or xml_path:
        apple_parser = parser_registry.get('apple_health')
        source_path = zip_path or xml_path
        
        is_valid, error_msg = apple_parser.validate(source_path)
        if not is_valid:
            raise ValueError(f"Apple Health validation failed: {error_msg}")
        
        apple_data = apple_parser.parse(source_path, start_dt, end_dt)
        parsed_sources.append({
            'name': 'apple_health',
            'priority': 1,
            'data': apple_data
        })
        
        results.record_count += len(apple_data.get('records', []))
        results.sleep_count += len(apple_data.get('sleep', []))
        results.workout_count += len(apple_data.get('workouts', []))
    
    # Parse Fitbod data
    if fitbod_path:
        fitbod_parser = parser_registry.get('fitbod')
        
        is_valid, error_msg = fitbod_parser.validate(fitbod_path)
        if not is_valid:
            raise ValueError(f"Fitbod validation failed: {error_msg}")
        
        fitbod_data = fitbod_parser.parse(fitbod_path, start_dt, end_dt)
        parsed_sources.append({
            'name': 'fitbod',
            'priority': 2,
            'data': fitbod_data
        })
        
        results.workout_count += len(fitbod_data.get('workouts', []))
    
    parsing_end = time.perf_counter()
    results.parsing_time = parsing_end - parsing_start
    
    print(f"  ✓ Parsed {results.record_count:,} records, {results.sleep_count:,} sleep intervals, {results.workout_count:,} workouts")
    print(f"  ✓ Parsing completed in {results.parsing_time:.3f} seconds")
    
    # ========================================================================
    # PHASE 2: PROCESSING
    # ========================================================================
    print("\n[2/4] Processing data into daily metrics...")
    processing_start = time.perf_counter()
    
    processor = DataProcessor(start_dt, end_dt)
    
    if len(parsed_sources) == 1:
        daily_metrics = processor.process(parsed_sources[0]['data'])
    else:
        daily_metrics = processor.process_multi_source(parsed_sources)
    
    results.days_processed = len(daily_metrics.data)
    results.metrics_count = len(daily_metrics.data.columns)
    
    processing_end = time.perf_counter()
    results.processing_time = processing_end - processing_start
    
    print(f"  ✓ Processed {results.days_processed} days with {results.metrics_count} metrics")
    print(f"  ✓ Processing completed in {results.processing_time:.3f} seconds")
    
    # ========================================================================
    # PHASE 3: VISUALIZATION & REPORT GENERATION
    # ========================================================================
    print("\n[3/4] Generating visualizations and report...")
    visualization_start = time.perf_counter()
    
    # Initialize visualization engine
    viz_config = VisualizationConfig(dpi=150)
    viz_engine = VisualizationEngine(viz_config)
    
    # Initialize section registry
    section_registry = SectionRegistry()
    
    all_sections = [
        RecoveryDashboardSection(),
        SleepAnalysisSection(),
        TrainingLoadSection(),
        BodyCompositionSection(),
        StrengthProgressionSection(),
        CorrelationsSection(),
        RunningFormSection(),
        WellnessSection(),
        WorkoutDeepDiveSection(),
        ProgressReportSection(),
    ]
    
    for section in all_sections:
        section_registry.register(section)
    
    # Generate report
    report_generator = ReportGenerator(section_registry, viz_engine)
    
    # Prepare kwargs
    kwargs = {}
    for source in parsed_sources:
        if source['name'] == 'fitbod':
            kwargs['fitbod_workouts'] = source['data'].get('workouts', [])
    
    # Config dict
    config_dict = {
        'data_sources': {},
        'date_range': {'start': start_date, 'end': end_date},
        'output': {
            'directory': output_dir,
            'pdf_filename': 'benchmark_report.pdf',
            'csv_exports': [],
        },
        'sections': {
            'enabled': [s.metadata.name for s in all_sections],
            'order': {s.metadata.name: s.metadata.order for s in all_sections},
        },
        'visualization': {
            'dpi': 150,
            'compatibility_mode': False,
        },
        'logging': {
            'level': 'WARNING',
            'file': None,
        },
    }
    
    pdf_path = report_generator.generate(
        daily_metrics=daily_metrics,
        output_dir=output_path,
        config=config_dict,
        **kwargs
    )
    
    visualization_end = time.perf_counter()
    results.visualization_time = visualization_end - visualization_start
    
    print(f"  ✓ Generated report: {pdf_path}")
    print(f"  ✓ Visualization completed in {results.visualization_time:.3f} seconds")
    
    # ========================================================================
    # PHASE 4: FINALIZE
    # ========================================================================
    print("\n[4/4] Finalizing benchmark...")
    
    total_end = time.perf_counter()
    results.total_time = total_end - total_start
    
    # Get peak memory usage
    current, peak = tracemalloc.get_traced_memory()
    results.peak_memory_mb = peak / (1024 * 1024)  # Convert to MB
    tracemalloc.stop()
    
    print(f"  ✓ Total time: {results.total_time:.3f} seconds")
    print(f"  ✓ Peak memory: {results.peak_memory_mb:.2f} MB")
    
    return results


def compare_with_baseline(results: BenchmarkResults, baseline: BenchmarkResults) -> bool:
    """Compare benchmark results with baseline and log warnings.
    
    Logs warnings if the refactored system exceeds 110% of baseline performance.
    
    Args:
        results: Current benchmark results
        baseline: Baseline benchmark results
    
    Returns:
        True if all metrics are within acceptable range, False otherwise
    """
    print(f"\n{'=' * 80}")
    print(f"{'PERFORMANCE COMPARISON':^80}")
    print(f"{'=' * 80}")
    
    threshold = 1.10  # 110% threshold
    all_passed = True
    
    # Compare parsing time
    parsing_ratio = results.parsing_time / baseline.parsing_time if baseline.parsing_time > 0 else 0
    parsing_status = "✓ PASS" if parsing_ratio <= threshold else "✗ FAIL"
    if parsing_ratio > threshold:
        all_passed = False
    
    print(f"\nParsing Time:")
    print(f"  Baseline:    {baseline.parsing_time:>10.3f} seconds")
    print(f"  Current:     {results.parsing_time:>10.3f} seconds")
    print(f"  Ratio:       {parsing_ratio:>10.2%} {parsing_status}")
    if parsing_ratio > threshold:
        print(f"  ⚠️  WARNING: Parsing time exceeds 110% of baseline!")
    
    # Compare processing time
    processing_ratio = results.processing_time / baseline.processing_time if baseline.processing_time > 0 else 0
    processing_status = "✓ PASS" if processing_ratio <= threshold else "✗ FAIL"
    if processing_ratio > threshold:
        all_passed = False
    
    print(f"\nProcessing Time:")
    print(f"  Baseline:    {baseline.processing_time:>10.3f} seconds")
    print(f"  Current:     {results.processing_time:>10.3f} seconds")
    print(f"  Ratio:       {processing_ratio:>10.2%} {processing_status}")
    if processing_ratio > threshold:
        print(f"  ⚠️  WARNING: Processing time exceeds 110% of baseline!")
    
    # Compare visualization time
    visualization_ratio = results.visualization_time / baseline.visualization_time if baseline.visualization_time > 0 else 0
    visualization_status = "✓ PASS" if visualization_ratio <= threshold else "✗ FAIL"
    if visualization_ratio > threshold:
        all_passed = False
    
    print(f"\nVisualization Time:")
    print(f"  Baseline:    {baseline.visualization_time:>10.3f} seconds")
    print(f"  Current:     {results.visualization_time:>10.3f} seconds")
    print(f"  Ratio:       {visualization_ratio:>10.2%} {visualization_status}")
    if visualization_ratio > threshold:
        print(f"  ⚠️  WARNING: Visualization time exceeds 110% of baseline!")
    
    # Compare total time
    total_ratio = results.total_time / baseline.total_time if baseline.total_time > 0 else 0
    total_status = "✓ PASS" if total_ratio <= threshold else "✗ FAIL"
    if total_ratio > threshold:
        all_passed = False
    
    print(f"\nTotal Time:")
    print(f"  Baseline:    {baseline.total_time:>10.3f} seconds")
    print(f"  Current:     {results.total_time:>10.3f} seconds")
    print(f"  Ratio:       {total_ratio:>10.2%} {total_status}")
    if total_ratio > threshold:
        print(f"  ⚠️  WARNING: Total time exceeds 110% of baseline!")
    
    # Compare memory usage
    memory_ratio = results.peak_memory_mb / baseline.peak_memory_mb if baseline.peak_memory_mb > 0 else 0
    memory_status = "✓ PASS" if memory_ratio <= threshold else "✗ FAIL"
    if memory_ratio > threshold:
        all_passed = False
    
    print(f"\nPeak Memory:")
    print(f"  Baseline:    {baseline.peak_memory_mb:>10.2f} MB")
    print(f"  Current:     {results.peak_memory_mb:>10.2f} MB")
    print(f"  Ratio:       {memory_ratio:>10.2%} {memory_status}")
    if memory_ratio > threshold:
        print(f"  ⚠️  WARNING: Peak memory exceeds 110% of baseline!")
    
    print(f"\n{'=' * 80}")
    if all_passed:
        print(f"{'✓ ALL PERFORMANCE METRICS WITHIN ACCEPTABLE RANGE':^80}")
    else:
        print(f"{'✗ SOME PERFORMANCE METRICS EXCEED THRESHOLD':^80}")
    print(f"{'=' * 80}\n")
    
    return all_passed


def main():
    """Main entry point for the benchmark script."""
    parser = argparse.ArgumentParser(
        description='Performance benchmark suite for Health Report System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    # Data source arguments
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        '--zip',
        type=str,
        help='Apple Health export.zip file',
    )
    source_group.add_argument(
        '--xml',
        type=str,
        help='Extracted Apple Health export.xml file',
    )
    
    parser.add_argument(
        '--fitbod',
        type=str,
        help='Fitbod CSV export file (optional)',
    )
    
    # Date range arguments
    parser.add_argument(
        '--start',
        type=str,
        required=True,
        help='Start date in YYYY-MM-DD format',
    )
    parser.add_argument(
        '--end',
        type=str,
        required=True,
        help='End date in YYYY-MM-DD format',
    )
    
    # Output arguments
    parser.add_argument(
        '--output',
        type=str,
        default='./output/benchmark',
        help='Output directory (default: ./output/benchmark)',
    )
    
    # Baseline comparison
    parser.add_argument(
        '--baseline',
        type=str,
        help='Path to baseline results JSON file for comparison',
    )
    
    parser.add_argument(
        '--save-baseline',
        type=str,
        help='Save current results as baseline to specified JSON file',
    )
    
    args = parser.parse_args()
    
    try:
        # Run benchmark
        print(f"\n{'=' * 80}")
        print(f"{'HEALTH REPORT SYSTEM - PERFORMANCE BENCHMARK':^80}")
        print(f"{'=' * 80}")
        print(f"\nConfiguration:")
        print(f"  Data Source:   {args.zip or args.xml}")
        print(f"  Fitbod:        {args.fitbod or 'Not provided'}")
        print(f"  Date Range:    {args.start} to {args.end}")
        print(f"  Output:        {args.output}")
        
        results = run_benchmark(
            zip_path=args.zip,
            xml_path=args.xml,
            fitbod_path=args.fitbod,
            start_date=args.start,
            end_date=args.end,
            output_dir=args.output,
        )
        
        # Print results
        results.print_summary("Current Benchmark Results")
        
        # Compare with baseline if provided
        if args.baseline:
            baseline_path = Path(args.baseline)
            if not baseline_path.exists():
                print(f"⚠️  Baseline file not found: {args.baseline}")
            else:
                with open(baseline_path, 'r') as f:
                    baseline_data = json.load(f)
                baseline = BenchmarkResults.from_dict(baseline_data)
                
                baseline.print_summary("Baseline Results")
                all_passed = compare_with_baseline(results, baseline)
                
                if not all_passed:
                    return 1
        
        # Save as baseline if requested
        if args.save_baseline:
            save_path = Path(args.save_baseline)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(save_path, 'w') as f:
                json.dump(results.to_dict(), f, indent=2)
            
            print(f"✓ Saved baseline results to: {save_path}")
        
        print("\n✓ Benchmark completed successfully!")
        return 0
    
    except Exception as e:
        print(f"\n✗ Benchmark failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
