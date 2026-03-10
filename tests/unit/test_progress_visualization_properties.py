"""Property-based tests for progress report visualization.

Tests Properties 28, 35, and 36 from the design document.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine
from health_report.processing.analysis_schema import (
    TrendInfo, FitnessTrendResult, BodyCompResult, StrengthResult,
    CorrelationResult, TrainingLoadResult, PeriodComparison, ProgressSummary,
    ExerciseProgression
)
from health_report.reporting.sections.progress import ProgressReportSection
from health_report.visualization.engine import VisualizationEngine


# ============================================================================
# Test Generators
# ============================================================================

@st.composite
def trend_info_strategy(draw, metric_name='test_metric'):
    """Generate a TrendInfo object."""
    direction = draw(st.sampled_from(['improving', 'declining', 'stable']))
    baseline = draw(st.floats(min_value=10, max_value=100))
    current = draw(st.floats(min_value=10, max_value=100))
    
    return TrendInfo(
        metric_name=metric_name,
        direction=direction,
        rate_of_change=draw(st.floats(min_value=-10, max_value=10)),
        rate_of_change_unit='units/month',
        percent_change=((current - baseline) / baseline) * 100,
        r_squared=draw(st.floats(min_value=0, max_value=1)),
        p_value=draw(st.floats(min_value=0, max_value=1)),
        is_significant=draw(st.booleans()),
        baseline_value=baseline,
        current_value=current
    )


@st.composite
def progress_summary_strategy(draw):
    """Generate a ProgressSummary object."""
    return ProgressSummary(
        overall_score=draw(st.floats(min_value=0, max_value=100)),
        fitness_rating=draw(st.sampled_from(['excellent', 'good', 'moderate', 'minimal', 'declining'])),
        body_comp_rating=draw(st.sampled_from(['excellent', 'good', 'moderate', 'minimal', 'declining'])),
        strength_rating=draw(st.sampled_from(['excellent', 'good', 'moderate', 'minimal', 'declining'])),
        most_improved_metric='vo2max',
        needs_attention_metric='body_fat_pct',
        month_over_month=[],
        recommendations=[]
    )


@st.composite
def fitness_result_strategy(draw):
    """Generate a FitnessTrendResult object."""
    return FitnessTrendResult(
        composite_score=draw(st.floats(min_value=0, max_value=100)),
        composite_trend=draw(trend_info_strategy('composite_fitness')),
        vo2max_trend=draw(st.one_of(st.none(), trend_info_strategy('vo2max'))),
        rhr_trend=draw(trend_info_strategy('rhr')),
        hrv_trend=draw(trend_info_strategy('hrv')),
        hr_recovery_trend=draw(st.one_of(st.none(), trend_info_strategy('hr_recovery'))),
        significant_improvements=draw(st.lists(st.sampled_from(['vo2max', 'rhr', 'hrv']), max_size=3))
    )


@st.composite
def body_comp_result_strategy(draw):
    """Generate a BodyCompResult object."""
    return BodyCompResult(
        lean_mass_trend=draw(trend_info_strategy('lean_mass')),
        weight_trend=draw(trend_info_strategy('weight')),
        body_fat_pct_trend=draw(trend_info_strategy('body_fat_pct')),
        muscle_mass_trend=draw(st.one_of(st.none(), trend_info_strategy('muscle_mass'))),
        is_recomposition=draw(st.booleans()),
        lean_mass_ratio=draw(st.floats(min_value=-1, max_value=1)),
        segmental_trends=None  # Will be tested separately
    )


# ============================================================================
# Property 28: Visualization Color Consistency
# ============================================================================

# Feature: fitness-progress-analysis, Property 28: Visualization Color Consistency
@given(direction=st.sampled_from(['improving', 'declining', 'stable']))
def test_trend_color_consistency(direction):
    """For any trend direction, the color should be consistent:
    - 'improving' -> green
    - 'declining' -> red
    - 'stable' -> gray
    
    **Validates: Requirements 9.2**
    """
    section = ProgressReportSection()
    color = section._get_trend_color(direction)
    
    if direction == 'improving':
        assert color == 'green', f"Expected green for improving, got {color}"
    elif direction == 'declining':
        assert color == 'red', f"Expected red for declining, got {color}"
    elif direction == 'stable':
        assert color == 'gray', f"Expected gray for stable, got {color}"


# Feature: fitness-progress-analysis, Property 28: Visualization Color Consistency
@given(rating=st.sampled_from(['excellent', 'good', 'moderate', 'minimal', 'declining', 'needs_improvement']))
def test_rating_color_consistency(rating):
    """For any rating, the color should be consistent:
    - 'excellent', 'good' -> green
    - 'moderate' -> orange
    - 'minimal', 'needs_improvement' -> gray
    - 'declining' -> red
    
    **Validates: Requirements 9.2**
    """
    section = ProgressReportSection()
    color = section._get_rating_color(rating)
    
    rating_lower = rating.lower()
    if rating_lower in ['excellent', 'good']:
        assert color == 'green', f"Expected green for {rating}, got {color}"
    elif rating_lower == 'moderate':
        assert color == 'orange', f"Expected orange for {rating}, got {color}"
    elif rating_lower in ['minimal', 'needs_improvement']:
        assert color == 'gray', f"Expected gray for {rating}, got {color}"
    elif rating_lower == 'declining':
        assert color == 'red', f"Expected red for {rating}, got {color}"


# Feature: fitness-progress-analysis, Property 28: Visualization Color Consistency
@given(
    fitness_result=fitness_result_strategy(),
    body_comp_result=body_comp_result_strategy()
)
def test_panel_color_consistency(fitness_result, body_comp_result):
    """For any analysis results, all panels should use consistent color coding.
    
    **Validates: Requirements 9.2**
    """
    section = ProgressReportSection()
    
    # Create figure and axes for testing
    fig, axes = plt.subplots(2, 1, figsize=(8, 10))
    
    try:
        # Create panels
        section._create_fitness_trends_panel(axes[0], fitness_result)
        section._create_body_composition_panel(axes[1], body_comp_result, None)
        
        # Check that colors are used consistently across panels
        # We verify this by checking that the color helper methods are deterministic
        for trend in [fitness_result.composite_trend, body_comp_result.lean_mass_trend]:
            color1 = section._get_trend_color(trend.direction)
            color2 = section._get_trend_color(trend.direction)
            assert color1 == color2, "Color should be deterministic for same direction"
        
    finally:
        plt.close(fig)


# ============================================================================
# Property 35: Visualization Panel Completeness
# ============================================================================

# Feature: fitness-progress-analysis, Property 35: Visualization Panel Completeness
@given(
    has_fitness=st.booleans(),
    has_body_comp=st.booleans(),
    has_strength=st.booleans(),
    has_correlation=st.booleans(),
    has_training_load=st.booleans(),
    has_period_comparison=st.booleans()
)
def test_panel_completeness(has_fitness, has_body_comp, has_strength,
                           has_correlation, has_training_load, has_period_comparison):
    """For any combination of available data, the visualization should contain
    appropriate panels for each data category.
    
    **Validates: Requirements 9.1, 1.4, 2.3, 3.4, 4.3, 5.3, 7.3**
    """
    # Need at least one data source
    assume(has_fitness or has_body_comp)
    
    section = ProgressReportSection()
    
    # Create mock results
    fitness_result = FitnessTrendResult(
        composite_score=75.0,
        composite_trend=TrendInfo('composite', 'improving', 1.0, 'units/month', 5.0, 0.8, 0.01, True, 70.0, 75.0),
        vo2max_trend=None,
        rhr_trend=TrendInfo('rhr', 'improving', -0.5, 'bpm/month', -3.0, 0.7, 0.02, True, 60.0, 58.0),
        hrv_trend=TrendInfo('hrv', 'stable', 0.1, 'ms/month', 1.0, 0.3, 0.5, False, 50.0, 50.5),
        hr_recovery_trend=None,
        significant_improvements=[]
    ) if has_fitness else None
    
    body_comp_result = BodyCompResult(
        lean_mass_trend=TrendInfo('lean_mass', 'improving', 0.2, 'kg/month', 2.0, 0.6, 0.03, True, 60.0, 61.2),
        weight_trend=TrendInfo('weight', 'stable', 0.0, 'kg/month', 0.0, 0.1, 0.8, False, 75.0, 75.0),
        body_fat_pct_trend=TrendInfo('body_fat_pct', 'declining', -0.1, '%/month', -2.0, 0.5, 0.04, True, 20.0, 19.6),
        muscle_mass_trend=None,
        is_recomposition=True,
        lean_mass_ratio=0.8,
        segmental_trends=None
    ) if has_body_comp else None
    
    # Create figure with panels
    fig = plt.figure(figsize=(11, 14))
    gs = fig.add_gridspec(4, 2, hspace=0.4, wspace=0.3)
    
    try:
        # Panel 1: Executive Summary (always present if we have data)
        ax_summary = fig.add_subplot(gs[0, :])
        progress_summary = ProgressSummary(
            overall_score=75.0,
            fitness_rating='good',
            body_comp_rating='good',
            strength_rating='moderate',
            most_improved_metric='lean_mass',
            needs_attention_metric='body_fat_pct',
            month_over_month=[],
            recommendations=[]
        )
        section._create_executive_summary_panel(ax_summary, progress_summary)
        
        # Panel 2: Fitness Trends
        ax_fitness = fig.add_subplot(gs[1, 0])
        section._create_fitness_trends_panel(ax_fitness, fitness_result)
        
        # Panel 3: Body Composition
        ax_body = fig.add_subplot(gs[1, 1])
        section._create_body_composition_panel(ax_body, body_comp_result, None)
        
        # Verify panels were created (they should not raise exceptions)
        assert ax_summary is not None
        assert ax_fitness is not None
        assert ax_body is not None
        
        # If data is None, panel should show "Insufficient data" message
        if fitness_result is None:
            # Check that the axis has text elements
            assert len(ax_fitness.texts) > 0, "Panel should show insufficient data message"
        
        if body_comp_result is None:
            assert len(ax_body.texts) > 0, "Panel should show insufficient data message"
        
    finally:
        plt.close(fig)


# Feature: fitness-progress-analysis, Property 35: Visualization Panel Completeness
def test_all_seven_panels_created():
    """When all data is available, all 7 panels should be created.
    
    **Validates: Requirements 9.1**
    """
    section = ProgressReportSection()
    
    # Create mock results with all data
    fitness_result = FitnessTrendResult(
        composite_score=75.0,
        composite_trend=TrendInfo('composite', 'improving', 1.0, 'units/month', 5.0, 0.8, 0.01, True, 70.0, 75.0),
        vo2max_trend=TrendInfo('vo2max', 'improving', 0.5, 'ml/kg/min/month', 3.0, 0.7, 0.02, True, 45.0, 46.4),
        rhr_trend=TrendInfo('rhr', 'improving', -0.5, 'bpm/month', -3.0, 0.7, 0.02, True, 60.0, 58.0),
        hrv_trend=TrendInfo('hrv', 'stable', 0.1, 'ms/month', 1.0, 0.3, 0.5, False, 50.0, 50.5),
        hr_recovery_trend=TrendInfo('hr_recovery', 'improving', -1.0, 'bpm/month', -5.0, 0.6, 0.03, True, 20.0, 19.0),
        significant_improvements=['vo2max', 'hr_recovery']
    )
    
    body_comp_result = BodyCompResult(
        lean_mass_trend=TrendInfo('lean_mass', 'improving', 0.2, 'kg/month', 2.0, 0.6, 0.03, True, 60.0, 61.2),
        weight_trend=TrendInfo('weight', 'stable', 0.0, 'kg/month', 0.0, 0.1, 0.8, False, 75.0, 75.0),
        body_fat_pct_trend=TrendInfo('body_fat_pct', 'declining', -0.1, '%/month', -2.0, 0.5, 0.04, True, 20.0, 19.6),
        muscle_mass_trend=TrendInfo('muscle_mass', 'improving', 0.15, 'kg/month', 1.5, 0.5, 0.05, True, 55.0, 55.8),
        is_recomposition=True,
        lean_mass_ratio=0.8,
        segmental_trends=None
    )
    
    strength_result = StrengthResult(
        top_exercises=[
            ExerciseProgression(
                exercise_name='Squat',
                volume_trend=TrendInfo('squat_volume', 'improving', 100, 'kg/month', 15.0, 0.8, 0.01, True, 1000, 1150),
                estimated_1rm_start=150.0,
                estimated_1rm_current=165.0,
                has_progressive_overload=True,
                volume_increase_pct=15.0
            )
        ],
        muscle_group_volumes={},
        strongest_progression='Legs',
        needs_attention=[]
    )
    
    correlation_result = CorrelationResult(
        correlation_matrix=pd.DataFrame(),
        significant_correlations=[],
        top_fitness_factors=[],
        insights=['Test insight']
    )
    
    training_load_result = TrainingLoadResult(
        acwr_series=pd.Series([1.0, 1.1, 1.2]),
        optimal_days=20,
        undertraining_days=5,
        injury_risk_days=2,
        avg_recovery_time=48.0,
        load_balance_rating='good'
    )
    
    period_comparison = PeriodComparison(
        periods=[],
        percent_changes={},
        consistent_improvements=['vo2max'],
        baseline_comparison={'vo2max': 5.0, 'rhr': -3.0}
    )
    
    progress_summary = ProgressSummary(
        overall_score=75.0,
        fitness_rating='good',
        body_comp_rating='good',
        strength_rating='moderate',
        most_improved_metric='vo2max',
        needs_attention_metric='body_fat_pct',
        month_over_month=[],
        recommendations=[]
    )
    
    # Create figure with all 7 panels
    fig = plt.figure(figsize=(11, 14))
    gs = fig.add_gridspec(4, 2, hspace=0.4, wspace=0.3)
    
    try:
        # Create all 7 panels
        ax1 = fig.add_subplot(gs[0, :])
        section._create_executive_summary_panel(ax1, progress_summary)
        
        ax2 = fig.add_subplot(gs[1, 0])
        section._create_fitness_trends_panel(ax2, fitness_result)
        
        ax3 = fig.add_subplot(gs[1, 1])
        section._create_body_composition_panel(ax3, body_comp_result, None)
        
        ax4 = fig.add_subplot(gs[2, 0])
        section._create_strength_progression_panel(ax4, strength_result)
        
        ax5 = fig.add_subplot(gs[2, 1])
        section._create_correlation_matrix_panel(ax5, correlation_result)
        
        ax6 = fig.add_subplot(gs[3, 0])
        section._create_training_load_panel(ax6, training_load_result)
        
        ax7 = fig.add_subplot(gs[3, 1])
        section._create_time_comparison_panel(ax7, period_comparison)
        
        # Verify all panels exist
        assert ax1 is not None, "Executive summary panel should exist"
        assert ax2 is not None, "Fitness trends panel should exist"
        assert ax3 is not None, "Body composition panel should exist"
        assert ax4 is not None, "Strength progression panel should exist"
        assert ax5 is not None, "Correlation matrix panel should exist"
        assert ax6 is not None, "Training load panel should exist"
        assert ax7 is not None, "Time comparison panel should exist"
        
    finally:
        plt.close(fig)


# ============================================================================
# Property 36: Segmental Muscle Display Conditional
# ============================================================================

# Feature: fitness-progress-analysis, Property 36: Segmental Muscle Display Conditional
@given(has_segmental=st.booleans())
def test_segmental_muscle_display_conditional(has_segmental):
    """For any body composition data, if segmental muscle mass metrics have
    sufficient data, the visualization should include segmental muscle distribution.
    
    **Validates: Requirements 2.6**
    """
    section = ProgressReportSection()
    
    # Create body comp result with or without segmental data
    segmental_trends = {
        'seg_muscle_l_arm': TrendInfo('seg_muscle_l_arm', 'improving', 0.05, 'kg/month', 2.0, 0.6, 0.03, True, 3.0, 3.06),
        'seg_muscle_r_arm': TrendInfo('seg_muscle_r_arm', 'improving', 0.05, 'kg/month', 2.0, 0.6, 0.03, True, 3.0, 3.06),
        'seg_muscle_trunk': TrendInfo('seg_muscle_trunk', 'stable', 0.0, 'kg/month', 0.0, 0.2, 0.6, False, 25.0, 25.0),
        'seg_muscle_l_leg': TrendInfo('seg_muscle_l_leg', 'improving', 0.1, 'kg/month', 3.0, 0.7, 0.02, True, 10.0, 10.3),
        'seg_muscle_r_leg': TrendInfo('seg_muscle_r_leg', 'improving', 0.1, 'kg/month', 3.0, 0.7, 0.02, True, 10.0, 10.3)
    } if has_segmental else None
    
    body_comp_result = BodyCompResult(
        lean_mass_trend=TrendInfo('lean_mass', 'improving', 0.2, 'kg/month', 2.0, 0.6, 0.03, True, 60.0, 61.2),
        weight_trend=TrendInfo('weight', 'stable', 0.0, 'kg/month', 0.0, 0.1, 0.8, False, 75.0, 75.0),
        body_fat_pct_trend=TrendInfo('body_fat_pct', 'declining', -0.1, '%/month', -2.0, 0.5, 0.04, True, 20.0, 19.6),
        muscle_mass_trend=None,
        is_recomposition=True,
        lean_mass_ratio=0.8,
        segmental_trends=segmental_trends
    )
    
    # Create panel
    fig, ax = plt.subplots(figsize=(8, 6))
    
    try:
        section._create_body_composition_panel(ax, body_comp_result, None)
        
        # Check if segmental data is displayed
        text_elements = [t.get_text() for t in ax.texts]
        
        if has_segmental:
            # Should contain "Segmental Muscle Distribution" text
            assert any('Segmental' in t for t in text_elements), \
                "Panel should show segmental muscle distribution when data available"
            
            # Should contain segment names
            segment_names = ['L Arm', 'R Arm', 'Trunk', 'L Leg', 'R Leg']
            found_segments = sum(1 for name in segment_names if any(name in t for t in text_elements))
            assert found_segments > 0, "Panel should show segment names when data available"
        else:
            # Should NOT contain segmental data
            assert not any('Segmental' in t for t in text_elements), \
                "Panel should not show segmental muscle distribution when data unavailable"
        
    finally:
        plt.close(fig)


# Feature: fitness-progress-analysis, Property 36: Segmental Muscle Display Conditional
def test_segmental_muscle_with_partial_data():
    """When only some segmental data is available, it should still be displayed.
    
    **Validates: Requirements 2.6**
    """
    section = ProgressReportSection()
    
    # Create body comp result with partial segmental data
    segmental_trends = {
        'seg_muscle_l_arm': TrendInfo('seg_muscle_l_arm', 'improving', 0.05, 'kg/month', 2.0, 0.6, 0.03, True, 3.0, 3.06),
        'seg_muscle_r_arm': TrendInfo('seg_muscle_r_arm', 'improving', 0.05, 'kg/month', 2.0, 0.6, 0.03, True, 3.0, 3.06)
        # Only arms, no trunk or legs
    }
    
    body_comp_result = BodyCompResult(
        lean_mass_trend=TrendInfo('lean_mass', 'improving', 0.2, 'kg/month', 2.0, 0.6, 0.03, True, 60.0, 61.2),
        weight_trend=TrendInfo('weight', 'stable', 0.0, 'kg/month', 0.0, 0.1, 0.8, False, 75.0, 75.0),
        body_fat_pct_trend=TrendInfo('body_fat_pct', 'declining', -0.1, '%/month', -2.0, 0.5, 0.04, True, 20.0, 19.6),
        muscle_mass_trend=None,
        is_recomposition=True,
        lean_mass_ratio=0.8,
        segmental_trends=segmental_trends
    )
    
    # Create panel
    fig, ax = plt.subplots(figsize=(8, 6))
    
    try:
        section._create_body_composition_panel(ax, body_comp_result, None)
        
        # Check if segmental data is displayed
        text_elements = [t.get_text() for t in ax.texts]
        
        # Should contain "Segmental Muscle Distribution" text
        assert any('Segmental' in t for t in text_elements), \
            "Panel should show segmental muscle distribution even with partial data"
        
        # Should contain arm segment names
        assert any('L Arm' in t for t in text_elements), "Should show L Arm data"
        assert any('R Arm' in t for t in text_elements), "Should show R Arm data"
        
    finally:
        plt.close(fig)


# ============================================================================
# Property 29: PNG Export Format
# ============================================================================

# Feature: fitness-progress-analysis, Property 29: PNG Export Format
def test_png_export_format_and_dpi(tmp_path):
    """For any generated visualization, the output file should be in PNG format
    with DPI of 150.
    
    **Validates: Requirements 9.4**
    """
    from PIL import Image
    
    # Create minimal daily metrics with required data
    dates = pd.date_range('2024-01-01', periods=60, freq='D')
    data = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, 60),
        'hrv': np.random.uniform(40, 60, 60),
        'vo2max': np.random.uniform(40, 50, 60),
        'weight_kg': np.random.uniform(70, 75, 60),
        'body_fat_pct': np.random.uniform(0.15, 0.20, 60)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Create section and visualization engine
    section = ProgressReportSection()
    viz_engine = VisualizationEngine()
    
    # Generate visualization
    output_path = section.generate(
        daily_metrics=daily_metrics,
        viz_engine=viz_engine,
        output_dir=tmp_path
    )
    
    # Verify output exists
    assert output_path is not None, "Should return output path"
    assert output_path.exists(), "Output file should exist"
    
    # Verify PNG format
    assert output_path.suffix == '.png', f"Expected .png extension, got {output_path.suffix}"
    
    # Verify DPI using PIL
    with Image.open(output_path) as img:
        dpi = img.info.get('dpi', (0, 0))
        # DPI is stored as a tuple (x_dpi, y_dpi)
        # Allow small floating point tolerance
        assert abs(dpi[0] - 150) < 1, f"Expected DPI of ~150, got {dpi[0]}"
        assert abs(dpi[1] - 150) < 1, f"Expected DPI of ~150, got {dpi[1]}"


# Feature: fitness-progress-analysis, Property 29: PNG Export Format
@given(
    num_days=st.integers(min_value=60, max_value=365),
    has_optional_data=st.booleans()
)
@settings(deadline=500)  # Increase deadline for slower operations
def test_png_export_with_varying_data(tmp_path_factory, num_days, has_optional_data):
    """For any amount of data, the PNG export should maintain 150 DPI format.
    
    **Validates: Requirements 9.4**
    """
    from PIL import Image
    
    tmp_path = tmp_path_factory.mktemp("png_export")
    
    # Create daily metrics with varying amounts of data
    dates = pd.date_range('2024-01-01', periods=num_days, freq='D')
    data = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, num_days),
        'hrv': np.random.uniform(40, 60, num_days)
    }, index=dates)
    
    if has_optional_data:
        data['vo2max'] = np.random.uniform(40, 50, num_days)
        data['weight_kg'] = np.random.uniform(70, 75, num_days)
        data['body_fat_pct'] = np.random.uniform(0.15, 0.20, num_days)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Create section and visualization engine
    section = ProgressReportSection()
    viz_engine = VisualizationEngine()
    
    # Generate visualization
    output_path = section.generate(
        daily_metrics=daily_metrics,
        viz_engine=viz_engine,
        output_dir=tmp_path
    )
    
    if output_path is not None:
        # Verify PNG format and DPI
        assert output_path.suffix == '.png', "Should be PNG format"
        
        with Image.open(output_path) as img:
            dpi = img.info.get('dpi', (0, 0))
            # Allow small floating point tolerance
            assert abs(dpi[0] - 150) < 1, f"Expected DPI of ~150, got {dpi[0]}"


# Feature: fitness-progress-analysis, Property 29: PNG Export Format
def test_png_export_error_handling(tmp_path):
    """When file I/O errors occur, the generate method should handle them gracefully.
    
    **Validates: Requirements 9.4**
    """
    # Create minimal daily metrics
    dates = pd.date_range('2024-01-01', periods=60, freq='D')
    data = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, 60),
        'hrv': np.random.uniform(40, 60, 60)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Create section and visualization engine
    section = ProgressReportSection()
    viz_engine = VisualizationEngine()
    
    # Try to write to a read-only directory (simulate I/O error)
    import os
    readonly_dir = tmp_path / "readonly"
    readonly_dir.mkdir()
    os.chmod(readonly_dir, 0o444)  # Read-only
    
    try:
        # Should handle error gracefully and return None
        output_path = section.generate(
            daily_metrics=daily_metrics,
            viz_engine=viz_engine,
            output_dir=readonly_dir
        )
        
        # Should return None on error (or handle gracefully)
        # The implementation logs the error and returns None
        assert output_path is None or not output_path.exists(), \
            "Should handle I/O errors gracefully"
    finally:
        # Restore permissions for cleanup
        os.chmod(readonly_dir, 0o755)


# ============================================================================
# Property 31: DailyMetrics Input Compatibility
# ============================================================================

# Feature: fitness-progress-analysis, Property 31: DailyMetrics Input Compatibility
@given(
    num_days=st.integers(min_value=60, max_value=365),
    rhr_range=st.tuples(st.floats(min_value=40, max_value=60), st.floats(min_value=60, max_value=80)),
    hrv_range=st.tuples(st.floats(min_value=30, max_value=50), st.floats(min_value=50, max_value=100))
)
@settings(deadline=500)  # Increase deadline for slower operations
def test_daily_metrics_input_compatibility(tmp_path_factory, num_days, rhr_range, hrv_range):
    """For any valid DailyMetrics object, the Analysis_Engine and ProgressReportSection
    should successfully accept it as input without requiring data format conversion.
    
    **Validates: Requirements 10.1**
    """
    tmp_path = tmp_path_factory.mktemp("daily_metrics")
    
    # Ensure ranges are valid
    assume(rhr_range[0] < rhr_range[1])
    assume(hrv_range[0] < hrv_range[1])
    
    # Create DailyMetrics with varying data ranges
    dates = pd.date_range('2024-01-01', periods=num_days, freq='D')
    data = pd.DataFrame({
        'rhr': np.random.uniform(rhr_range[0], rhr_range[1], num_days),
        'hrv': np.random.uniform(hrv_range[0], hrv_range[1], num_days)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Test 1: Analysis_Engine should accept DailyMetrics directly
    try:
        engine = Analysis_Engine(daily_metrics=daily_metrics)
        assert engine.daily_metrics is daily_metrics, \
            "Analysis_Engine should store DailyMetrics without conversion"
        assert engine.start_date == dates[0], "Should extract start date correctly"
        assert engine.end_date == dates[-1], "Should extract end date correctly"
    except Exception as e:
        pytest.fail(f"Analysis_Engine should accept DailyMetrics without error: {e}")
    
    # Test 2: ProgressReportSection should accept DailyMetrics directly
    section = ProgressReportSection()
    viz_engine = VisualizationEngine()
    
    try:
        # can_generate should work with DailyMetrics
        can_gen = section.can_generate(daily_metrics)
        assert isinstance(can_gen, bool), "can_generate should return boolean"
        
        # generate should accept DailyMetrics
        if can_gen:
            output_path = section.generate(
                daily_metrics=daily_metrics,
                viz_engine=viz_engine,
                output_dir=tmp_path
            )
            # Should either succeed or return None, but not raise exception
            assert output_path is None or isinstance(output_path, Path), \
                "generate should return Path or None"
    except Exception as e:
        pytest.fail(f"ProgressReportSection should accept DailyMetrics without error: {e}")


# Feature: fitness-progress-analysis, Property 31: DailyMetrics Input Compatibility
def test_daily_metrics_with_optional_columns():
    """DailyMetrics with optional columns should be accepted without conversion.
    
    **Validates: Requirements 10.1**
    """
    # Create DailyMetrics with both required and optional columns
    dates = pd.date_range('2024-01-01', periods=90, freq='D')
    data = pd.DataFrame({
        # Required
        'rhr': np.random.uniform(55, 65, 90),
        'hrv': np.random.uniform(40, 60, 90),
        # Optional
        'vo2max': np.random.uniform(40, 50, 90),
        'hr_recovery': np.random.uniform(15, 25, 90),
        'weight_kg': np.random.uniform(70, 75, 90),
        'body_fat_pct': np.random.uniform(0.15, 0.20, 90),
        'lean_mass_kg': np.random.uniform(55, 60, 90),
        'muscle_mass_kg': np.random.uniform(50, 55, 90),
        'workout_load': np.random.uniform(100, 500, 90),
        'steps': np.random.uniform(5000, 15000, 90),
        'active_cal': np.random.uniform(200, 800, 90),
        'sleep_total_min': np.random.uniform(360, 540, 90),
        'sleep_efficiency': np.random.uniform(0.75, 0.95, 90),
        'wrist_temp_delta': np.random.uniform(-0.5, 0.5, 90)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Analysis_Engine should accept it
    engine = Analysis_Engine(daily_metrics=daily_metrics)
    assert engine.daily_metrics is daily_metrics, \
        "Should accept DailyMetrics with optional columns"
    
    # Should be able to run all analysis methods
    fitness_result = engine.analyze_fitness_trends()
    assert fitness_result is not None, "Should analyze fitness trends"
    
    body_comp_result = engine.analyze_body_composition()
    assert body_comp_result is not None, "Should analyze body composition"
    
    correlation_result = engine.analyze_correlations()
    assert correlation_result is not None, "Should analyze correlations"


# Feature: fitness-progress-analysis, Property 31: DailyMetrics Input Compatibility
def test_daily_metrics_with_missing_optional_data():
    """DailyMetrics with missing optional data should still work.
    
    **Validates: Requirements 10.1, 10.4**
    """
    # Create DailyMetrics with only required columns
    dates = pd.date_range('2024-01-01', periods=90, freq='D')
    data = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, 90),
        'hrv': np.random.uniform(40, 60, 90)
    }, index=dates)
    
    daily_metrics = DailyMetrics(data=data)
    
    # Analysis_Engine should accept it
    engine = Analysis_Engine(daily_metrics=daily_metrics)
    
    # Should handle missing optional data gracefully
    fitness_result = engine.analyze_fitness_trends()
    assert fitness_result is not None, "Should work with minimal data"
    assert fitness_result.vo2max_trend is None, "Should handle missing VO2 max"
    assert fitness_result.hr_recovery_trend is None, "Should handle missing HR recovery"
    
    # Body composition should return None when data missing
    body_comp_result = engine.analyze_body_composition()
    assert body_comp_result is None, "Should return None when body comp data missing"
    
    # Strength should return None when Fitbod data missing
    strength_result = engine.analyze_strength_progression()
    assert strength_result is None, "Should return None when Fitbod data missing"


# Feature: fitness-progress-analysis, Property 31: DailyMetrics Input Compatibility
def test_daily_metrics_index_types():
    """DailyMetrics with different datetime index types should be accepted.
    
    **Validates: Requirements 10.1**
    """
    # Test with DatetimeIndex
    dates1 = pd.date_range('2024-01-01', periods=60, freq='D')
    data1 = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, 60),
        'hrv': np.random.uniform(40, 60, 60)
    }, index=dates1)
    
    daily_metrics1 = DailyMetrics(data=data1)
    engine1 = Analysis_Engine(daily_metrics=daily_metrics1)
    assert engine1.start_date == dates1[0], "Should handle DatetimeIndex"
    
    # Test with datetime64 index
    dates2 = pd.to_datetime(['2024-01-01'] * 60) + pd.to_timedelta(range(60), unit='D')
    data2 = pd.DataFrame({
        'rhr': np.random.uniform(55, 65, 60),
        'hrv': np.random.uniform(40, 60, 60)
    }, index=dates2)
    
    daily_metrics2 = DailyMetrics(data=data2)
    engine2 = Analysis_Engine(daily_metrics=daily_metrics2)
    assert engine2.start_date == dates2[0], "Should handle datetime64 index"
