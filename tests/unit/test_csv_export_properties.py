"""Property tests for CSV export functionality.

Tests Property 30: CSV Export Schema Completeness
Validates Requirements 9.5, 9.6
"""

import pytest
import pandas as pd
import csv
import tempfile
from pathlib import Path
from hypothesis import given, strategies as st, settings, HealthCheck
from datetime import datetime, timedelta

from health_report.processing.analysis_engine import Analysis_Engine
from health_report.processing.schema import DailyMetrics


# Strategy for generating valid daily metrics data
@st.composite
def daily_metrics_strategy(draw):
    """Generate valid DailyMetrics for testing."""
    num_days = draw(st.integers(min_value=60, max_value=180))
    start_date = datetime(2024, 1, 1)
    
    dates = [start_date + timedelta(days=i) for i in range(num_days)]
    
    # Generate fitness metrics with some variation
    rhr_base = draw(st.floats(min_value=50, max_value=70))
    hrv_base = draw(st.floats(min_value=40, max_value=80))
    
    data = {
        'date': dates,
        'rhr': [rhr_base + draw(st.floats(min_value=-5, max_value=5)) for _ in range(num_days)],
        'hrv': [hrv_base + draw(st.floats(min_value=-10, max_value=10)) for _ in range(num_days)],
        'weight_kg': [draw(st.floats(min_value=60, max_value=100)) for _ in range(num_days)],
        'body_fat_pct': [draw(st.floats(min_value=0.10, max_value=0.30)) for _ in range(num_days)],
    }
    
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    
    return DailyMetrics(df)


class TestCSVExportProperties:
    """Property-based tests for CSV export functionality."""
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_30_csv_export_schema_completeness(self, daily_metrics):
        """Property 30: CSV Export Schema Completeness.
        
        For any analysis results exported to CSV, the file should contain columns:
        metric_name, baseline_value, current_value, change_percentage, 
        trend_direction, and statistical_significance.
        
        Validates Requirements 9.5, 9.6
        """
        # Create Analysis_Engine
        engine = Analysis_Engine(daily_metrics)
        
        # Export to CSV using temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Verify file was created
            assert csv_path.exists(), "CSV file should be created"
            
            # Read CSV and verify schema
            with open(csv_path, 'r') as csvfile:
                reader = csv.DictReader(csvfile)
                fieldnames = reader.fieldnames
                
                # Required columns
                required_columns = [
                    'metric_name',
                    'baseline_value',
                    'current_value',
                    'change_percentage',
                    'trend_direction',
                    'statistical_significance'
                ]
                
                # Verify all required columns are present
                for col in required_columns:
                    assert col in fieldnames, f"Required column '{col}' missing from CSV"
                
                # Verify we have at least some data rows
                rows = list(reader)
                assert len(rows) > 0, "CSV should contain at least one data row"
                
                # Verify each row has all required columns
                for row in rows:
                    for col in required_columns:
                        assert col in row, f"Row missing required column '{col}'"
                        assert row[col] is not None, f"Column '{col}' should not be None"
        finally:
            # Clean up temporary file
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_includes_fitness_metrics(self, daily_metrics):
        """Verify CSV export includes fitness trend metrics."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Should include composite fitness score
            assert 'composite_fitness_score' in df['metric_name'].values, \
                "CSV should include composite_fitness_score"
            
            # Should include RHR and HRV (required metrics)
            metric_names = df['metric_name'].values
            assert any('rhr' in name for name in metric_names), "CSV should include RHR metric"
            assert any('hrv' in name for name in metric_names), "CSV should include HRV metric"
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_includes_body_composition_metrics(self, daily_metrics):
        """Verify CSV export includes body composition metrics."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Should include body composition metrics
            metric_names = df['metric_name'].values
            assert any('lean_mass' in name for name in metric_names), \
                "CSV should include lean_mass metric"
            assert any('weight_kg' in name for name in metric_names), \
                "CSV should include weight_kg metric"
            assert any('body_fat_pct' in name for name in metric_names), \
                "CSV should include body_fat_pct metric"
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_statistical_significance_values(self, daily_metrics):
        """Verify statistical_significance column contains valid values."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Verify statistical_significance values are 'yes' or 'no'
            valid_values = {'yes', 'no'}
            for value in df['statistical_significance'].values:
                assert value in valid_values, \
                    f"statistical_significance should be 'yes' or 'no', got '{value}'"
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_trend_direction_values(self, daily_metrics):
        """Verify trend_direction column contains valid values."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Verify trend_direction values are valid
            valid_directions = {'improving', 'declining', 'stable', 'needs_attention'}
            for value in df['trend_direction'].values:
                assert value in valid_directions, \
                    f"trend_direction should be one of {valid_directions}, got '{value}'"
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_numeric_values_are_valid(self, daily_metrics):
        """Verify numeric columns contain valid numeric values."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Verify numeric columns can be converted to float
            numeric_columns = ['baseline_value', 'current_value', 'change_percentage']
            for col in numeric_columns:
                try:
                    df[col].astype(float)
                except ValueError:
                    pytest.fail(f"Column '{col}' should contain valid numeric values")
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    def test_csv_export_raises_error_with_no_data(self):
        """Verify export raises ValueError when no analysis results available."""
        # Create DailyMetrics with data but no analyzable metrics
        df = pd.DataFrame({
            'date': pd.date_range('2024-01-01', periods=10),
            'steps': [1000] * 10,  # Add some data so it's not empty
        })
        df.set_index('date', inplace=True)
        daily_metrics = DailyMetrics(df)
        
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            # Should raise ValueError because no fitness/body comp metrics available
            with pytest.raises(ValueError, match="No analysis results available"):
                engine.export_to_csv(csv_path)
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=20, deadline=None)
    def test_csv_export_handles_io_errors_gracefully(self, daily_metrics):
        """Verify export raises IOError for invalid paths."""
        engine = Analysis_Engine(daily_metrics)
        
        # Try to write to an invalid path
        invalid_path = Path("/invalid/path/that/does/not/exist/export.csv")
        
        with pytest.raises(IOError, match="Failed to write CSV file"):
            engine.export_to_csv(invalid_path)
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_metric_names_are_unique(self, daily_metrics):
        """Verify each metric_name in CSV is unique."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Check for duplicate metric names
            metric_names = df['metric_name'].values
            unique_names = set(metric_names)
            
            assert len(metric_names) == len(unique_names), \
                f"Duplicate metric names found: {[name for name in metric_names if list(metric_names).count(name) > 1]}"
        finally:
            if csv_path.exists():
                csv_path.unlink()
    
    @given(daily_metrics=daily_metrics_strategy())
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_baseline_and_current_values_are_reasonable(self, daily_metrics):
        """Verify baseline and current values are within reasonable ranges."""
        engine = Analysis_Engine(daily_metrics)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            csv_path = Path(tmp.name)
        
        try:
            engine.export_to_csv(csv_path)
            
            # Read CSV
            df = pd.read_csv(csv_path)
            
            # Verify baseline and current values are not NaN or infinite
            for col in ['baseline_value', 'current_value']:
                values = df[col].astype(float)
                assert not values.isna().any(), f"Column '{col}' should not contain NaN values"
                assert not (values == float('inf')).any(), f"Column '{col}' should not contain infinite values"
                assert not (values == float('-inf')).any(), f"Column '{col}' should not contain negative infinite values"
        finally:
            if csv_path.exists():
                csv_path.unlink()
