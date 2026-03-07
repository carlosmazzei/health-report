"""Unit tests for the benchmark suite.

These tests verify that the benchmark infrastructure works correctly
without running full benchmarks (which would be too slow for unit tests).
"""

import json
import tempfile
from pathlib import Path

import pytest

# Import benchmark module
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from benchmark import BenchmarkResults, compare_with_baseline


class TestBenchmarkResults:
    """Test BenchmarkResults class."""
    
    def test_initialization(self):
        """Test that BenchmarkResults initializes with zero values."""
        results = BenchmarkResults()
        
        assert results.parsing_time == 0.0
        assert results.processing_time == 0.0
        assert results.visualization_time == 0.0
        assert results.total_time == 0.0
        assert results.peak_memory_mb == 0.0
        assert results.record_count == 0
        assert results.sleep_count == 0
        assert results.workout_count == 0
        assert results.days_processed == 0
        assert results.metrics_count == 0
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        results = BenchmarkResults()
        results.parsing_time = 1.5
        results.processing_time = 2.3
        results.visualization_time = 5.7
        results.total_time = 9.5
        results.peak_memory_mb = 512.5
        results.record_count = 10000
        results.sleep_count = 365
        results.workout_count = 150
        results.days_processed = 365
        results.metrics_count = 50
        
        data = results.to_dict()
        
        assert data['parsing_time'] == 1.5
        assert data['processing_time'] == 2.3
        assert data['visualization_time'] == 5.7
        assert data['total_time'] == 9.5
        assert data['peak_memory_mb'] == 512.5
        assert data['record_count'] == 10000
        assert data['sleep_count'] == 365
        assert data['workout_count'] == 150
        assert data['days_processed'] == 365
        assert data['metrics_count'] == 50
    
    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            'parsing_time': 1.5,
            'processing_time': 2.3,
            'visualization_time': 5.7,
            'total_time': 9.5,
            'peak_memory_mb': 512.5,
            'record_count': 10000,
            'sleep_count': 365,
            'workout_count': 150,
            'days_processed': 365,
            'metrics_count': 50,
        }
        
        results = BenchmarkResults.from_dict(data)
        
        assert results.parsing_time == 1.5
        assert results.processing_time == 2.3
        assert results.visualization_time == 5.7
        assert results.total_time == 9.5
        assert results.peak_memory_mb == 512.5
        assert results.record_count == 10000
        assert results.sleep_count == 365
        assert results.workout_count == 150
        assert results.days_processed == 365
        assert results.metrics_count == 50
    
    def test_round_trip_serialization(self):
        """Test that serialization and deserialization preserve data."""
        original = BenchmarkResults()
        original.parsing_time = 1.5
        original.processing_time = 2.3
        original.visualization_time = 5.7
        original.total_time = 9.5
        original.peak_memory_mb = 512.5
        original.record_count = 10000
        original.sleep_count = 365
        original.workout_count = 150
        original.days_processed = 365
        original.metrics_count = 50
        
        # Serialize to dict and back
        data = original.to_dict()
        restored = BenchmarkResults.from_dict(data)
        
        assert restored.parsing_time == original.parsing_time
        assert restored.processing_time == original.processing_time
        assert restored.visualization_time == original.visualization_time
        assert restored.total_time == original.total_time
        assert restored.peak_memory_mb == original.peak_memory_mb
        assert restored.record_count == original.record_count
        assert restored.sleep_count == original.sleep_count
        assert restored.workout_count == original.workout_count
        assert restored.days_processed == original.days_processed
        assert restored.metrics_count == original.metrics_count
    
    def test_json_serialization(self):
        """Test that results can be saved to and loaded from JSON."""
        results = BenchmarkResults()
        results.parsing_time = 1.5
        results.processing_time = 2.3
        results.total_time = 9.5
        results.peak_memory_mb = 512.5
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(results.to_dict(), f)
            temp_path = f.name
        
        try:
            with open(temp_path, 'r') as f:
                loaded_data = json.load(f)
            
            loaded_results = BenchmarkResults.from_dict(loaded_data)
            
            assert loaded_results.parsing_time == results.parsing_time
            assert loaded_results.processing_time == results.processing_time
            assert loaded_results.total_time == results.total_time
            assert loaded_results.peak_memory_mb == results.peak_memory_mb
        finally:
            Path(temp_path).unlink()
    
    def test_print_summary(self, capsys):
        """Test that print_summary produces output."""
        results = BenchmarkResults()
        results.parsing_time = 1.5
        results.processing_time = 2.3
        results.total_time = 9.5
        results.peak_memory_mb = 512.5
        results.record_count = 10000
        
        results.print_summary("Test Results")
        
        captured = capsys.readouterr()
        assert "Test Results" in captured.out
        assert "1.500" in captured.out  # parsing time
        assert "2.300" in captured.out  # processing time
        assert "9.500" in captured.out  # total time
        assert "512.50" in captured.out  # memory
        assert "10,000" in captured.out  # record count


class TestCompareWithBaseline:
    """Test baseline comparison functionality."""
    
    def test_all_metrics_within_threshold(self, capsys):
        """Test comparison when all metrics are within 110% threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.5  # 105% of baseline
        current.processing_time = 5.2  # 104% of baseline
        current.visualization_time = 15.5  # 103% of baseline
        current.total_time = 31.0  # 103% of baseline
        current.peak_memory_mb = 1050.0  # 105% of baseline
        
        result = compare_with_baseline(current, baseline)
        
        assert result is True
        captured = capsys.readouterr()
        assert "ALL PERFORMANCE METRICS WITHIN ACCEPTABLE RANGE" in captured.out
        assert "✓ PASS" in captured.out
    
    def test_parsing_exceeds_threshold(self, capsys):
        """Test comparison when parsing time exceeds threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 12.0  # 120% of baseline - exceeds threshold
        current.processing_time = 5.0
        current.visualization_time = 15.0
        current.total_time = 32.0
        current.peak_memory_mb = 1000.0
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "SOME PERFORMANCE METRICS EXCEED THRESHOLD" in captured.out
        assert "✗ FAIL" in captured.out
        assert "WARNING: Parsing time exceeds 110% of baseline" in captured.out
    
    def test_processing_exceeds_threshold(self, capsys):
        """Test comparison when processing time exceeds threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.0
        current.processing_time = 6.0  # 120% of baseline - exceeds threshold
        current.visualization_time = 15.0
        current.total_time = 31.0
        current.peak_memory_mb = 1000.0
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "WARNING: Processing time exceeds 110% of baseline" in captured.out
    
    def test_visualization_exceeds_threshold(self, capsys):
        """Test comparison when visualization time exceeds threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.0
        current.processing_time = 5.0
        current.visualization_time = 18.0  # 120% of baseline - exceeds threshold
        current.total_time = 33.0
        current.peak_memory_mb = 1000.0
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "WARNING: Visualization time exceeds 110% of baseline" in captured.out
    
    def test_total_time_exceeds_threshold(self, capsys):
        """Test comparison when total time exceeds threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.0
        current.processing_time = 5.0
        current.visualization_time = 15.0
        current.total_time = 35.0  # 117% of baseline - exceeds threshold
        current.peak_memory_mb = 1000.0
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "WARNING: Total time exceeds 110% of baseline" in captured.out
    
    def test_memory_exceeds_threshold(self, capsys):
        """Test comparison when memory usage exceeds threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.0
        current.processing_time = 5.0
        current.visualization_time = 15.0
        current.total_time = 30.0
        current.peak_memory_mb = 1200.0  # 120% of baseline - exceeds threshold
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "WARNING: Peak memory exceeds 110% of baseline" in captured.out
    
    def test_multiple_metrics_exceed_threshold(self, capsys):
        """Test comparison when multiple metrics exceed threshold."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 10.0
        baseline.processing_time = 5.0
        baseline.visualization_time = 15.0
        baseline.total_time = 30.0
        baseline.peak_memory_mb = 1000.0
        
        current = BenchmarkResults()
        current.parsing_time = 12.0  # 120% - exceeds
        current.processing_time = 6.0  # 120% - exceeds
        current.visualization_time = 15.0
        current.total_time = 33.0  # 110% - at threshold
        current.peak_memory_mb = 1000.0
        
        result = compare_with_baseline(current, baseline)
        
        assert result is False
        captured = capsys.readouterr()
        assert "WARNING: Parsing time exceeds 110% of baseline" in captured.out
        assert "WARNING: Processing time exceeds 110% of baseline" in captured.out
    
    def test_zero_baseline_handling(self, capsys):
        """Test that zero baseline values don't cause division by zero."""
        baseline = BenchmarkResults()
        baseline.parsing_time = 0.0
        baseline.processing_time = 0.0
        baseline.visualization_time = 0.0
        baseline.total_time = 0.0
        baseline.peak_memory_mb = 0.0
        
        current = BenchmarkResults()
        current.parsing_time = 10.0
        current.processing_time = 5.0
        current.visualization_time = 15.0
        current.total_time = 30.0
        current.peak_memory_mb = 1000.0
        
        # Should not raise an exception
        result = compare_with_baseline(current, baseline)
        
        captured = capsys.readouterr()
        assert "PERFORMANCE COMPARISON" in captured.out
