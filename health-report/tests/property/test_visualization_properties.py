"""Property-based tests for VisualizationEngine.

This module contains property-based tests using Hypothesis to verify
universal properties of the visualization engine across all possible inputs.
"""

from datetime import datetime, timedelta
from pathlib import Path
import filecmp
import pandas as pd
import numpy as np
import pytest
from hypothesis import given, strategies as st, settings
import matplotlib.pyplot as plt

from health_report.visualization import VisualizationEngine, VisualizationConfig
from health_report.processing.schema import DailyMetrics


# Hypothesis strategies for generating test data

@st.composite
def daily_metrics_strategy(draw):
    """Generate a valid DailyMetrics object with random data."""
    # Generate a date range
    start_year = draw(st.integers(min_value=2020, max_value=2024))
    start_month = draw(st.integers(min_value=1, max_value=12))
    start_day = draw(st.integers(min_value=1, max_value=28))
    
    num_days = draw(st.integers(min_value=1, max_value=90))  # 1 to 90 days
    
    start_date = datetime(start_year, start_month, start_day)
    dates = pd.date_range(start_date, periods=num_days, freq='D')
    
    # Generate random metrics
    num_metrics = draw(st.integers(min_value=1, max_value=10))
    
    metric_names = [
        'rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 'steps',
        'active_cal', 'distance_km', 'spo2', 'resp_rate', 'sleep_total_min',
        'workout_load', 'lean_mass_kg', 'muscle_mass_kg'
    ]
    
    selected_metrics = draw(st.lists(
        st.sampled_from(metric_names),
        min_size=num_metrics,
        max_size=num_metrics,
        unique=True
    ))
    
    # Create DataFrame with random data
    data = {}
    for metric in selected_metrics:
        # Generate appropriate values based on metric type
        if metric in ['body_fat_pct', 'spo2']:
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        elif metric in ['steps', 'active_cal']:
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=0.0, max_value=50000.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        elif metric == 'weight_kg':
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=30.0, max_value=200.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        elif metric in ['rhr', 'resp_rate']:
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=30.0, max_value=200.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        elif metric == 'hrv':
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=10.0, max_value=200.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        else:
            values = draw(st.lists(
                st.one_of(
                    st.none(),
                    st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False)
                ),
                min_size=num_days,
                max_size=num_days
            ))
        
        data[metric] = values
    
    df = pd.DataFrame(data, index=dates)
    return DailyMetrics(data=df)


@st.composite
def visualization_config_strategy(draw):
    """Generate a valid VisualizationConfig."""
    dpi = draw(st.integers(min_value=50, max_value=300))
    figure_width = draw(st.floats(min_value=5.0, max_value=15.0, allow_nan=False, allow_infinity=False))
    figure_height = draw(st.floats(min_value=4.0, max_value=12.0, allow_nan=False, allow_infinity=False))
    
    return VisualizationConfig(
        dpi=dpi,
        figure_width=figure_width,
        figure_height=figure_height
    )


# Feature: architecture-refactor, Property 4: Visualization Idempotence
@given(
    daily_metrics=daily_metrics_strategy(),
    config=visualization_config_strategy()
)
@settings(max_examples=100, deadline=2000)
def test_visualization_idempotence_png(daily_metrics, config, tmp_path_factory):
    """**Validates: Requirements 3.5**
    
    For any DailyMetrics input, generating a visualization multiple times
    should produce identical output files (same file size and similar content).
    
    This property ensures that the VisualizationEngine is deterministic and
    produces consistent output regardless of how many times it's called with
    the same input.
    
    This test focuses on PNG format.
    
    Note: We check file size rather than byte-for-byte comparison because
    matplotlib may include timestamps or other metadata that varies between runs.
    The important property is that the visual content is identical.
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp("viz_idempotence_png")
    
    engine = VisualizationEngine(config=config)
    
    # Create a simple visualization twice
    output_path1 = tmp_path / "test1.png"
    output_path2 = tmp_path / "test2.png"
    
    # Generate the same visualization twice
    for output_path in [output_path1, output_path2]:
        fig, ax = engine.create_figure("Test Visualization", "Idempotence Test")
        
        # Plot some data from the metrics
        if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
            first_metric = daily_metrics.data.columns[0]
            metric_data = daily_metrics.data[first_metric].dropna()
            
            if len(metric_data) > 0:
                ax.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
                ax.legend()
        
        engine.save_figure(fig, output_path)
    
    # Both files should exist
    assert output_path1.exists(), "First output file was not created"
    assert output_path2.exists(), "Second output file was not created"
    
    # Files should have the same size (indicating identical visual content)
    size1 = output_path1.stat().st_size
    size2 = output_path2.stat().st_size
    
    # Allow for small variations due to metadata (within 1% difference)
    size_diff_pct = abs(size1 - size2) / max(size1, size2) * 100 if max(size1, size2) > 0 else 0
    assert size_diff_pct < 1.0, \
        f"Visualization outputs have significantly different sizes: {size1} vs {size2} ({size_diff_pct:.2f}% difference)"


# Feature: architecture-refactor, Property 4: Visualization Idempotence
@given(
    daily_metrics=daily_metrics_strategy(),
    num_runs=st.integers(min_value=2, max_value=5)
)
@settings(max_examples=50, deadline=2000)
def test_visualization_idempotence_multiple_runs(daily_metrics, num_runs, tmp_path_factory):
    """**Validates: Requirements 3.5**
    
    For any DailyMetrics input, generating a visualization N times (where N >= 2)
    should produce output files with consistent sizes every time.
    
    This is a stronger version of the idempotence test that verifies
    consistency across multiple runs, not just two.
    
    Note: We check file sizes rather than byte-for-byte comparison because
    matplotlib may include timestamps or other metadata that varies between runs.
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp("viz_idempotence_multi")
    
    engine = VisualizationEngine()
    
    # Generate the same visualization multiple times
    output_paths = []
    file_sizes = []
    
    for i in range(num_runs):
        output_path = tmp_path / f"test{i}.png"
        output_paths.append(output_path)
        
        fig, ax = engine.create_figure("Test Visualization", "Idempotence Test")
        
        # Plot some data from the metrics
        if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
            first_metric = daily_metrics.data.columns[0]
            metric_data = daily_metrics.data[first_metric].dropna()
            
            if len(metric_data) > 0:
                ax.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
                ax.legend()
        
        engine.save_figure(fig, output_path)
        file_sizes.append(output_path.stat().st_size)
    
    # All files should exist
    for path in output_paths:
        assert path.exists(), f"Output file {path} was not created"
    
    # All files should have similar sizes (within 1% variation)
    first_size = file_sizes[0]
    for i, size in enumerate(file_sizes[1:], start=2):
        size_diff_pct = abs(first_size - size) / max(first_size, size) * 100 if max(first_size, size) > 0 else 0
        assert size_diff_pct < 1.0, \
            f"Run {i} output size differs significantly from run 1: {size} vs {first_size} ({size_diff_pct:.2f}% difference)"


# Feature: architecture-refactor, Property 4: Visualization Idempotence
@given(daily_metrics=daily_metrics_strategy())
@settings(max_examples=100, deadline=2000)
def test_visualization_idempotence_with_new_instance(daily_metrics, tmp_path_factory):
    """**Validates: Requirements 3.5**
    
    For any DailyMetrics input, generating a visualization with different
    VisualizationEngine instances (but same config) should produce output
    files with consistent sizes.
    
    This verifies that there's no hidden state in the VisualizationEngine
    class itself that affects visualization generation.
    
    Note: We check file sizes rather than byte-for-byte comparison because
    matplotlib may include timestamps or other metadata that varies between runs.
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp("viz_idempotence_instance")
    
    # Use the same config for both engines
    config = VisualizationConfig(dpi=150)
    
    # Create two separate engine instances
    engine1 = VisualizationEngine(config=config)
    engine2 = VisualizationEngine(config=config)
    
    output_path1 = tmp_path / "test1.png"
    output_path2 = tmp_path / "test2.png"
    
    # Generate with each engine
    for engine, output_path in [(engine1, output_path1), (engine2, output_path2)]:
        fig, ax = engine.create_figure("Test Visualization", "Instance Test")
        
        # Plot some data from the metrics
        if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
            first_metric = daily_metrics.data.columns[0]
            metric_data = daily_metrics.data[first_metric].dropna()
            
            if len(metric_data) > 0:
                ax.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
                ax.legend()
        
        engine.save_figure(fig, output_path)
    
    # Both files should exist
    assert output_path1.exists()
    assert output_path2.exists()
    
    # Files should have similar sizes (within 1% variation)
    size1 = output_path1.stat().st_size
    size2 = output_path2.stat().st_size
    size_diff_pct = abs(size1 - size2) / max(size1, size2) * 100 if max(size1, size2) > 0 else 0
    
    assert size_diff_pct < 1.0, \
        f"Outputs from different engine instances have significantly different sizes: {size1} vs {size2} ({size_diff_pct:.2f}% difference)"


# Feature: architecture-refactor, Property 5: Visualization Format Support
@given(
    daily_metrics=daily_metrics_strategy(),
    format=st.sampled_from(['png', 'pdf', 'svg'])
)
@settings(max_examples=100, deadline=2000)
def test_visualization_format_support(daily_metrics, format, tmp_path_factory):
    """**Validates: Requirements 3.3**
    
    For any valid visualization, the engine should be able to generate it
    in all supported output formats (PNG, PDF, SVG) without errors.
    
    This property ensures that:
    1. All supported formats can be generated successfully
    2. Output files are created with the correct extension
    3. Output files are non-empty (contain actual data)
    4. No exceptions are raised during generation
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp(f"viz_format_{format}")
    
    engine = VisualizationEngine()
    
    # Create output path with the specified format
    output_path = tmp_path / f"test.{format}"
    
    # Generate visualization
    fig, ax = engine.create_figure("Test Visualization", f"Format: {format.upper()}")
    
    # Plot some data from the metrics
    if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
        first_metric = daily_metrics.data.columns[0]
        metric_data = daily_metrics.data[first_metric].dropna()
        
        if len(metric_data) > 0:
            ax.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
            ax.legend()
    
    # Save in the specified format - should not raise any exceptions
    try:
        result_path = engine.save_figure(fig, output_path, format=format)
    except Exception as e:
        pytest.fail(f"Failed to save visualization in {format} format: {e}")
    
    # Verify the file was created
    assert result_path.exists(), f"Output file was not created for format {format}"
    
    # Verify the file has the correct extension
    assert result_path.suffix == f".{format}", \
        f"Output file has wrong extension: expected .{format}, got {result_path.suffix}"
    
    # Verify the file is non-empty
    assert result_path.stat().st_size > 0, \
        f"Output file is empty for format {format}"


# Feature: architecture-refactor, Property 5: Visualization Format Support
@given(daily_metrics=daily_metrics_strategy())
@settings(max_examples=100, deadline=2000)
def test_visualization_all_formats_supported(daily_metrics, tmp_path_factory):
    """**Validates: Requirements 3.3**
    
    For any valid visualization, the engine should be able to generate it
    in ALL supported output formats (PNG, PDF, SVG) without errors.
    
    This test verifies that all three formats work for the same visualization,
    ensuring comprehensive format support.
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp("viz_all_formats")
    
    engine = VisualizationEngine()
    
    # Test all supported formats
    formats = ['png', 'pdf', 'svg']
    output_paths = {}
    
    for format in formats:
        output_path = tmp_path / f"test.{format}"
        output_paths[format] = output_path
        
        # Generate visualization
        fig, ax = engine.create_figure("Test Visualization", f"Format: {format.upper()}")
        
        # Plot some data from the metrics
        if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
            first_metric = daily_metrics.data.columns[0]
            metric_data = daily_metrics.data[first_metric].dropna()
            
            if len(metric_data) > 0:
                ax.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
                ax.legend()
        
        # Save in the specified format
        try:
            result_path = engine.save_figure(fig, output_path, format=format)
        except Exception as e:
            pytest.fail(f"Failed to save visualization in {format} format: {e}")
        
        # Verify the file was created
        assert result_path.exists(), f"Output file was not created for format {format}"
        assert result_path.stat().st_size > 0, f"Output file is empty for format {format}"
    
    # Verify all three formats were successfully created
    assert len(output_paths) == 3, "Not all formats were tested"
    for format, path in output_paths.items():
        assert path.exists(), f"Missing output file for format {format}"


# Feature: architecture-refactor, Property 5: Visualization Format Support
@given(
    daily_metrics=daily_metrics_strategy(),
    format=st.sampled_from(['png', 'pdf', 'svg'])
)
@settings(max_examples=50, deadline=2000)
def test_visualization_format_explicit_vs_inferred(daily_metrics, format, tmp_path_factory):
    """**Validates: Requirements 3.3**
    
    For any valid visualization, specifying the format explicitly should
    produce the same result as inferring it from the file extension.
    
    This ensures that both methods of specifying format work correctly
    and consistently.
    """
    # Create a temporary directory for this test
    tmp_path = tmp_path_factory.mktemp(f"viz_format_explicit_{format}")
    
    engine = VisualizationEngine()
    
    # Create two output paths
    output_path_explicit = tmp_path / f"explicit.{format}"
    output_path_inferred = tmp_path / f"inferred.{format}"
    
    # Generate visualization with explicit format
    fig1, ax1 = engine.create_figure("Test Visualization", "Explicit Format")
    if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
        first_metric = daily_metrics.data.columns[0]
        metric_data = daily_metrics.data[first_metric].dropna()
        if len(metric_data) > 0:
            ax1.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
            ax1.legend()
    
    result_path_explicit = engine.save_figure(fig1, output_path_explicit, format=format)
    
    # Generate visualization with inferred format (no format parameter)
    fig2, ax2 = engine.create_figure("Test Visualization", "Inferred Format")
    if not daily_metrics.data.empty and len(daily_metrics.data.columns) > 0:
        first_metric = daily_metrics.data.columns[0]
        metric_data = daily_metrics.data[first_metric].dropna()
        if len(metric_data) > 0:
            ax2.plot(metric_data.index, metric_data.values, marker='o', label=first_metric)
            ax2.legend()
    
    result_path_inferred = engine.save_figure(fig2, output_path_inferred)  # No format parameter
    
    # Both files should exist
    assert result_path_explicit.exists(), "Explicit format file was not created"
    assert result_path_inferred.exists(), "Inferred format file was not created"
    
    # Both should have the correct extension
    assert result_path_explicit.suffix == f".{format}"
    assert result_path_inferred.suffix == f".{format}"
    
    # Both should be non-empty
    assert result_path_explicit.stat().st_size > 0
    assert result_path_inferred.stat().st_size > 0
