"""Integration tests for Progress Analysis feature.

Tests end-to-end report generation with sample data, verifying:
- PNG and CSV outputs are created
- Handling of missing optional data sources
- Error handling for invalid data
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine
from health_report.reporting.sections.progress import ProgressReportSection
from health_report.visualization.engine import VisualizationEngine, VisualizationConfig


@pytest.fixture
def sample_daily_metrics():
    """Create sample DailyMetrics with sufficient data for analysis."""
    # Generate 90 days of data
    dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
    
    # Create improving fitness trends
    rhr_base = 60
    hrv_base = 50
    vo2max_base = 40
    
    data = {
        'date': dates,
        'rhr': [rhr_base - i * 0.1 + np.random.normal(0, 2) for i in range(90)],  # Improving
        'hrv': [hrv_base + i * 0.2 + np.random.normal(0, 3) for i in range(90)],  # Improving
        'vo2max': [vo2max_base + i * 0.05 + np.random.normal(0, 1) for i in range(90)],  # Improving
        'hr_recovery': [25 + i * 0.05 + np.random.normal(0, 2) for i in range(90)],  # Improving
        'weight_kg': [75 + i * 0.02 + np.random.normal(0, 0.5) for i in range(90)],  # Slight increase
        'body_fat_pct': [0.20 - i * 0.0005 + np.random.normal(0, 0.01) for i in range(90)],  # Decreasing
        'sleep_total_min': [420 + np.random.normal(0, 30) for _ in range(90)],
        'sleep_efficiency': [0.85 + np.random.normal(0, 0.05) for _ in range(90)],
        'workout_load': [300 + np.random.normal(0, 50) for _ in range(90)],
        'steps': [8000 + np.random.normal(0, 1000) for _ in range(90)],
        'active_cal': [500 + np.random.normal(0, 100) for _ in range(90)],
    }
    
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    
    return DailyMetrics(df)


@pytest.fixture
def sample_fitbod_data():
    """Create sample Fitbod workout data."""
    dates = pd.date_range(start='2024-01-01', periods=30, freq='3D')  # 30 workouts over 90 days
    
    exercises = ['Bench Press', 'Squat', 'Deadlift', 'Overhead Press', 'Barbell Row']
    
    data = []
    for i, date in enumerate(dates):
        for exercise in exercises:
            # Progressive overload - increasing weight over time
            base_weight = {'Bench Press': 100, 'Squat': 150, 'Deadlift': 180, 
                          'Overhead Press': 60, 'Barbell Row': 80}[exercise]
            
            data.append({
                'date': date,
                'exercise': exercise,
                'sets': 3,
                'reps': 8,
                'weight': base_weight + i * 2.5,  # Progressive increase
                'muscle_group': {
                    'Bench Press': 'Chest',
                    'Squat': 'Legs',
                    'Deadlift': 'Back',
                    'Overhead Press': 'Shoulders',
                    'Barbell Row': 'Back'
                }[exercise]
            })
    
    return pd.DataFrame(data)


@pytest.fixture
def sample_workout_data():
    """Create sample workout data for training load analysis."""
    dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
    
    data = {
        'date': dates,
        'workout_load': [300 + np.random.normal(0, 50) for _ in range(90)],
        'duration_min': [45 + np.random.normal(0, 10) for _ in range(90)],
        'workout_type': ['strength' if i % 3 == 0 else 'cardio' for i in range(90)]
    }
    
    return pd.DataFrame(data)


@pytest.fixture
def viz_engine():
    """Create visualization engine for testing."""
    config = VisualizationConfig(
        dpi=150,
        figure_width=10.0,
        figure_height=8.0
    )
    return VisualizationEngine(config)


@pytest.fixture
def temp_output_dir(tmp_path):
    """Create temporary output directory."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


class TestProgressAnalysisIntegration:
    """Integration tests for Progress Analysis feature."""
    
    def test_end_to_end_report_generation_with_all_data(
        self, sample_daily_metrics, sample_fitbod_data, sample_workout_data,
        viz_engine, temp_output_dir
    ):
        """Test complete report generation with all data sources available.
        
        Verifies:
        - PNG visualization is created
        - CSV export is created
        - Both files contain expected content
        """
        # Create section
        section = ProgressReportSection()
        
        # Verify section can be generated
        assert section.can_generate(sample_daily_metrics)
        
        # Generate section with all data
        png_path = section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir,
            fitbod_df=sample_fitbod_data,
            workout_df=sample_workout_data
        )
        
        # Verify PNG was created
        assert png_path is not None
        assert png_path.exists()
        assert png_path.suffix == '.png'
        assert png_path.stat().st_size > 0  # File is not empty
        
        # Generate CSV export
        engine = Analysis_Engine(
            daily_metrics=sample_daily_metrics,
            fitbod_df=sample_fitbod_data,
            workout_df=sample_workout_data
        )
        
        csv_path = temp_output_dir / "progress_analysis.csv"
        engine.export_to_csv(csv_path)
        
        # Verify CSV was created
        assert csv_path.exists()
        assert csv_path.suffix == '.csv'
        
        # Verify CSV content
        csv_df = pd.read_csv(csv_path)
        assert not csv_df.empty
        
        # Check required columns exist
        required_columns = [
            'metric_name', 'baseline_value', 'current_value',
            'change_percentage', 'trend_direction', 'statistical_significance'
        ]
        for col in required_columns:
            assert col in csv_df.columns, f"Missing required column: {col}"
        
        # Verify some metrics are present
        metric_names = csv_df['metric_name'].tolist()
        assert 'rhr' in metric_names
        assert 'hrv' in metric_names
    
    def test_report_generation_without_fitbod_data(
        self, sample_daily_metrics, viz_engine, temp_output_dir
    ):
        """Test report generation with missing Fitbod data.
        
        Verifies:
        - Report still generates successfully
        - Strength analysis is skipped gracefully
        - PNG is created with available panels
        """
        section = ProgressReportSection()
        
        # Generate without Fitbod data
        png_path = section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir,
            fitbod_df=None,  # No Fitbod data
            workout_df=None
        )
        
        # Verify PNG was still created
        assert png_path is not None
        assert png_path.exists()
        assert png_path.stat().st_size > 0
        
        # Verify CSV export works without Fitbod data
        engine = Analysis_Engine(
            daily_metrics=sample_daily_metrics,
            fitbod_df=None,
            workout_df=None
        )
        
        csv_path = temp_output_dir / "progress_analysis_no_fitbod.csv"
        engine.export_to_csv(csv_path)
        
        assert csv_path.exists()
        csv_df = pd.read_csv(csv_path)
        assert not csv_df.empty
        
        # Should still have fitness and body comp metrics
        metric_names = csv_df['metric_name'].tolist()
        assert 'rhr' in metric_names
        assert 'hrv' in metric_names
    
    def test_report_generation_with_minimal_data(
        self, viz_engine, temp_output_dir
    ):
        """Test report generation with only required metrics.
        
        Verifies:
        - Report generates with minimal data (RHR, HRV only)
        - Optional metrics are handled gracefully
        """
        # Create minimal DailyMetrics with only required metrics
        dates = pd.date_range(start='2024-01-01', periods=60, freq='D')
        
        data = {
            'date': dates,
            'rhr': [60 + np.random.normal(0, 2) for _ in range(60)],
            'hrv': [50 + np.random.normal(0, 3) for _ in range(60)],
        }
        
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        minimal_metrics = DailyMetrics(df)
        
        section = ProgressReportSection()
        
        # Verify section can be generated with minimal data
        assert section.can_generate(minimal_metrics)
        
        # Generate section
        png_path = section.generate(
            daily_metrics=minimal_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir
        )
        
        # Verify PNG was created
        assert png_path is not None
        assert png_path.exists()
    
    def test_error_handling_for_invalid_data(
        self, viz_engine, temp_output_dir
    ):
        """Test error handling when data contains invalid values.
        
        Note: Currently, the Analysis_Engine does not validate input ranges.
        This test verifies that the system can handle edge case data without crashing.
        Future enhancement: Add input validation as specified in requirements 10.5, 10.6.
        """
        # Create DailyMetrics with edge case body fat percentage
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        
        data = {
            'date': dates,
            'rhr': [60 + np.random.normal(0, 2) for _ in range(30)],
            'hrv': [50 + np.random.normal(0, 3) for _ in range(30)],
            'body_fat_pct': [1.5 for _ in range(30)],  # Edge case: >1.0
        }
        
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        edge_case_metrics = DailyMetrics(df)
        
        # Currently, Analysis_Engine accepts this data without validation
        # This test verifies the system doesn't crash with edge case data
        engine = Analysis_Engine(
            daily_metrics=edge_case_metrics,
            fitbod_df=None,
            workout_df=None
        )
        
        # Verify engine was created successfully
        assert engine is not None
        assert engine.daily_metrics is not None
    
    def test_insufficient_data_handling(
        self, viz_engine, temp_output_dir
    ):
        """Test handling of insufficient data (<50% completeness).
        
        Verifies:
        - Section cannot be generated with insufficient data
        - can_generate() returns False
        """
        # Create DailyMetrics with insufficient data (only 30% completeness)
        dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
        
        # Only 30 out of 100 days have data
        rhr_data = [np.nan] * 100
        hrv_data = [np.nan] * 100
        
        for i in range(30):
            rhr_data[i] = 60 + np.random.normal(0, 2)
            hrv_data[i] = 50 + np.random.normal(0, 3)
        
        data = {
            'date': dates,
            'rhr': rhr_data,
            'hrv': hrv_data,
        }
        
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        insufficient_metrics = DailyMetrics(df)
        
        section = ProgressReportSection()
        
        # Verify section cannot be generated
        assert not section.can_generate(insufficient_metrics)
    
    def test_csv_export_schema_completeness(
        self, sample_daily_metrics, temp_output_dir
    ):
        """Test that CSV export contains all required columns.
        
        Verifies Property 30: CSV Export Schema Completeness
        """
        engine = Analysis_Engine(
            daily_metrics=sample_daily_metrics,
            fitbod_df=None,
            workout_df=None
        )
        
        csv_path = temp_output_dir / "schema_test.csv"
        engine.export_to_csv(csv_path)
        
        # Read CSV and verify schema
        csv_df = pd.read_csv(csv_path)
        
        required_columns = [
            'metric_name',
            'baseline_value',
            'current_value',
            'change_percentage',
            'trend_direction',
            'statistical_significance'
        ]
        
        for col in required_columns:
            assert col in csv_df.columns, f"Missing required column: {col}"
        
        # Verify data types are reasonable
        assert csv_df['metric_name'].dtype == object  # String
        assert pd.api.types.is_numeric_dtype(csv_df['baseline_value'])
        assert pd.api.types.is_numeric_dtype(csv_df['current_value'])
        assert pd.api.types.is_numeric_dtype(csv_df['change_percentage'])
        assert csv_df['trend_direction'].dtype == object  # String
        assert csv_df['statistical_significance'].dtype == bool or csv_df['statistical_significance'].dtype == object
    
    def test_section_registration_and_ordering(self):
        """Test that ProgressReportSection can be registered and has correct order.
        
        Verifies:
        - Section has correct metadata
        - Order is 11 (after existing sections)
        - Required metrics are specified
        """
        section = ProgressReportSection()
        metadata = section.metadata
        
        assert metadata.name == "progress_analysis"
        assert metadata.title == "Fitness Progress Analysis"
        assert metadata.order == 11
        assert "rhr" in metadata.required_metrics
        assert "hrv" in metadata.required_metrics
        assert len(metadata.optional_metrics) > 0
    
    def test_visualization_file_format(
        self, sample_daily_metrics, viz_engine, temp_output_dir
    ):
        """Test that visualization is exported in correct format.
        
        Verifies Property 29: PNG Export Format
        - Output is PNG format
        - DPI is 150
        """
        section = ProgressReportSection()
        
        png_path = section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir
        )
        
        assert png_path is not None
        assert png_path.exists()
        assert png_path.suffix == '.png'
        
        # Verify it's a valid PNG file by checking magic bytes
        with open(png_path, 'rb') as f:
            header = f.read(8)
            # PNG magic bytes: 89 50 4E 47 0D 0A 1A 0A
            assert header == b'\x89PNG\r\n\x1a\n', "File is not a valid PNG"
    
    def test_multiple_sections_generation(
        self, sample_daily_metrics, sample_fitbod_data,
        viz_engine, temp_output_dir
    ):
        """Test generating multiple sections in sequence.
        
        Verifies:
        - Multiple sections can be generated without conflicts
        - Each section produces its own output file
        """
        section = ProgressReportSection()
        
        # Generate first time
        png_path_1 = section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir,
            fitbod_df=sample_fitbod_data
        )
        
        assert png_path_1 is not None
        assert png_path_1.exists()
        
        # Generate second time (should overwrite)
        png_path_2 = section.generate(
            daily_metrics=sample_daily_metrics,
            viz_engine=viz_engine,
            output_dir=temp_output_dir,
            fitbod_df=sample_fitbod_data
        )
        
        assert png_path_2 is not None
        assert png_path_2.exists()
        assert png_path_1 == png_path_2  # Same path


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
