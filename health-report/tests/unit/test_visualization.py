"""Unit tests for visualization engine."""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

from health_report.visualization import (
    VisualizationEngine,
    VisualizationConfig,
    scatter_line,
    annotate_trend,
    format_date_axis,
    add_reference_line,
)


class TestVisualizationConfig:
    """Tests for VisualizationConfig."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = VisualizationConfig()
        
        assert config.dpi == 150
        assert config.figure_width == 11.0
        assert config.figure_height == 8.5
        assert config.font_family == "sans-serif"
        assert isinstance(config.color_scheme, dict)
        assert 'primary' in config.color_scheme
    
    def test_custom_config(self):
        """Test custom configuration values."""
        custom_colors = {'test': '#FF0000'}
        config = VisualizationConfig(
            dpi=300,
            figure_width=8.0,
            figure_height=6.0,
            color_scheme=custom_colors,
            font_family="serif"
        )
        
        assert config.dpi == 300
        assert config.figure_width == 8.0
        assert config.figure_height == 6.0
        assert config.color_scheme == custom_colors
        assert config.font_family == "serif"
    
    def test_get_color(self):
        """Test color retrieval."""
        config = VisualizationConfig()
        
        # Test known color
        assert config.get_color('rhr') == '#FF6B6B'
        
        # Test unknown color (should return primary)
        assert config.get_color('unknown_metric') == config.color_scheme['primary']
    
    def test_apply_theme(self):
        """Test theme application to matplotlib."""
        config = VisualizationConfig(dpi=200)
        config.apply_theme()
        
        # Check that rcParams were updated
        assert plt.rcParams['figure.dpi'] == 200
        assert plt.rcParams['axes.grid'] is True


class TestVisualizationEngine:
    """Tests for VisualizationEngine."""
    
    def test_init_default_config(self):
        """Test initialization with default config."""
        engine = VisualizationEngine()
        
        assert engine.config is not None
        assert isinstance(engine.config, VisualizationConfig)
    
    def test_init_custom_config(self):
        """Test initialization with custom config."""
        config = VisualizationConfig(dpi=300)
        engine = VisualizationEngine(config=config)
        
        assert engine.config.dpi == 300
    
    def test_create_figure_basic(self):
        """Test basic figure creation."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test Title")
        
        assert fig is not None
        assert ax is not None
        assert isinstance(fig, plt.Figure)
        assert isinstance(ax, plt.Axes)
        
        plt.close(fig)
    
    def test_create_figure_with_subtitle(self):
        """Test figure creation with subtitle."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Main Title", "Subtitle")
        
        assert fig is not None
        assert ax is not None
        
        plt.close(fig)
    
    def test_create_figure_custom_size(self):
        """Test figure creation with custom size."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test", figsize=(8, 6))
        
        assert fig.get_figwidth() == 8
        assert fig.get_figheight() == 6
        
        plt.close(fig)
    
    def test_save_figure_png(self, tmp_path):
        """Test saving figure as PNG."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test")
        
        output_path = tmp_path / "test.png"
        result_path = engine.save_figure(fig, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == '.png'
    
    def test_save_figure_pdf(self, tmp_path):
        """Test saving figure as PDF."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test")
        
        output_path = tmp_path / "test.pdf"
        result_path = engine.save_figure(fig, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == '.pdf'
    
    def test_save_figure_svg(self, tmp_path):
        """Test saving figure as SVG."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test")
        
        output_path = tmp_path / "test.svg"
        result_path = engine.save_figure(fig, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == '.svg'
    
    def test_save_figure_creates_directory(self, tmp_path):
        """Test that save_figure creates output directory if needed."""
        engine = VisualizationEngine()
        fig, ax = engine.create_figure("Test")
        
        output_path = tmp_path / "subdir" / "test.png"
        result_path = engine.save_figure(fig, output_path)
        
        assert result_path.exists()
        assert result_path.parent.exists()
    
    def test_save_figure_custom_dpi(self, tmp_path):
        """Test saving figure with custom DPI."""
        config = VisualizationConfig(dpi=300)
        engine = VisualizationEngine(config=config)
        fig, ax = engine.create_figure("Test")
        
        output_path = tmp_path / "test.png"
        result_path = engine.save_figure(fig, output_path)
        
        assert result_path.exists()


class TestPlottingUtilities:
    """Tests for plotting utility functions."""
    
    @pytest.fixture
    def sample_data(self):
        """Create sample time series data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        values = np.random.randn(30).cumsum() + 100
        return pd.Series(values, index=dates)
    
    @pytest.fixture
    def sample_axes(self):
        """Create sample matplotlib axes."""
        fig, ax = plt.subplots()
        yield ax
        plt.close(fig)
    
    def test_scatter_line_basic(self, sample_axes, sample_data):
        """Test basic scatter line plot."""
        scatter_line(sample_axes, sample_data, color='blue', label='Test')
        
        # Check that something was plotted
        assert len(sample_axes.collections) > 0  # Scatter points
    
    def test_scatter_line_with_trend(self, sample_axes, sample_data):
        """Test scatter line with trend line."""
        scatter_line(sample_axes, sample_data, color='blue', show_trend=True)
        
        # Check that both scatter and line were plotted
        assert len(sample_axes.collections) > 0  # Scatter points
        assert len(sample_axes.lines) > 0  # Trend line
    
    def test_scatter_line_without_trend(self, sample_axes, sample_data):
        """Test scatter line without trend line."""
        scatter_line(sample_axes, sample_data, color='blue', show_trend=False)
        
        # Check that only scatter was plotted
        assert len(sample_axes.collections) > 0  # Scatter points
        assert len(sample_axes.lines) == 0  # No trend line
    
    def test_scatter_line_empty_data(self, sample_axes):
        """Test scatter line with empty data."""
        empty_data = pd.Series([], dtype=float)
        scatter_line(sample_axes, empty_data, color='blue')
        
        # Should not crash, but nothing plotted
        assert len(sample_axes.collections) == 0
    
    def test_scatter_line_with_nans(self, sample_axes, sample_data):
        """Test scatter line with NaN values."""
        data_with_nans = sample_data.copy()
        data_with_nans.iloc[5:10] = np.nan
        
        scatter_line(sample_axes, data_with_nans, color='blue')
        
        # Should plot only non-NaN values
        assert len(sample_axes.collections) > 0
    
    def test_annotate_trend_basic(self, sample_axes, sample_data):
        """Test basic trend annotation."""
        annotate_trend(sample_axes, sample_data, color='red', unit='bpm')
        
        # Check that annotation was added
        assert len(sample_axes.texts) > 0
    
    def test_annotate_trend_positions(self, sample_axes, sample_data):
        """Test trend annotation at different positions."""
        positions = ['top-right', 'top-left', 'bottom-right', 'bottom-left']
        
        for position in positions:
            fig, ax = plt.subplots()
            annotate_trend(ax, sample_data, color='red', position=position)
            assert len(ax.texts) > 0
            plt.close(fig)
    
    def test_annotate_trend_empty_data(self, sample_axes):
        """Test trend annotation with empty data."""
        empty_data = pd.Series([], dtype=float)
        annotate_trend(sample_axes, empty_data, color='red')
        
        # Should not crash, but no annotation added
        assert len(sample_axes.texts) == 0
    
    def test_annotate_trend_single_point(self, sample_axes):
        """Test trend annotation with single data point."""
        single_point = pd.Series([100], index=[datetime(2024, 1, 1)])
        annotate_trend(sample_axes, single_point, color='red')
        
        # Should not crash, but no annotation added (need at least 2 points)
        assert len(sample_axes.texts) == 0
    
    def test_format_date_axis(self, sample_axes, sample_data):
        """Test date axis formatting."""
        format_date_axis(sample_axes, sample_data)
        
        # Check that formatter was applied
        assert sample_axes.xaxis.get_major_formatter() is not None
    
    def test_format_date_axis_empty_data(self, sample_axes):
        """Test date axis formatting with empty data."""
        empty_data = pd.Series([], dtype=float)
        format_date_axis(sample_axes, empty_data)
        
        # Should not crash
        assert True
    
    def test_add_reference_line(self, sample_axes):
        """Test adding reference line."""
        add_reference_line(sample_axes, value=100, label='Target', color='green')
        
        # Check that line was added
        assert len(sample_axes.lines) > 0
    
    def test_add_reference_line_custom_style(self, sample_axes):
        """Test adding reference line with custom style."""
        add_reference_line(
            sample_axes, 
            value=100, 
            label='Target',
            color='red',
            linestyle=':',
            alpha=0.8
        )
        
        assert len(sample_axes.lines) > 0
