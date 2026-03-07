"""Correlations section for health report.

This section generates visualizations showing correlations between different health metrics:
- Correlation matrix heatmap
- Scatter plots for key metric relationships
"""

from pathlib import Path
from typing import List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Correlations")


class CorrelationsSection(ReportSection):
    """Correlations section showing relationships between health metrics."""
    
    # Define key metrics for correlation analysis
    CORRELATION_METRICS = [
        "rhr",
        "hrv",
        "vo2max",
        "sleep_total_min",
        "sleep_efficiency",
        "workout_load",
        "steps",
        "weight_kg",
        "body_fat_pct"
    ]
    
    # Define interesting scatter plot pairs (metric1, metric2, description)
    SCATTER_PAIRS = [
        ("hrv", "rhr", "HRV vs Resting Heart Rate"),
        ("sleep_total_min", "hrv", "Sleep Duration vs HRV"),
        ("workout_load", "rhr", "Workout Load vs RHR"),
        ("steps", "sleep_efficiency", "Steps vs Sleep Efficiency")
    ]
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="correlations",
            title="Metric Correlations",
            order=6,
            required_metrics=["rhr", "hrv"],  # Minimum required for meaningful analysis
            optional_metrics=[
                "vo2max", "sleep_total_min", "sleep_efficiency",
                "workout_load", "steps", "weight_kg", "body_fat_pct",
                "active_cal", "distance_km", "spo2", "resp_rate"
            ]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Args:
            daily_metrics: The daily metrics data
            **kwargs: Additional context (unused)
            
        Returns:
            True if minimum required metrics are available, False otherwise
        """
        # Check that required metrics exist and have at least some data
        for metric in self.metadata.required_metrics:
            series = daily_metrics.get_metric(metric)
            if series.empty or series.isna().all():
                return False
        
        # Count how many correlation metrics we have available
        available_count = 0
        for metric in self.CORRELATION_METRICS:
            series = daily_metrics.get_metric(metric)
            if not series.empty and not series.isna().all():
                available_count += 1
        
        # Need at least 3 metrics for meaningful correlation analysis
        return available_count >= 3
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """
        Generate correlations visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating correlations section")
        try:
            # Create figure with subplots: 1 correlation matrix + 4 scatter plots
            fig = plt.figure(figsize=(11, 14))
            gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
            
            fig.suptitle("Metric Correlations Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get available metrics for correlation
            available_metrics = self._get_available_metrics(daily_metrics)
            
            if len(available_metrics) < 3:
                # Not enough data for meaningful analysis
                return None
            
            # Plot 1: Correlation matrix (spans top row)
            ax_corr = fig.add_subplot(gs[0, :])
            self._plot_correlation_matrix(ax_corr, daily_metrics, available_metrics)
            
            # Plots 2-5: Scatter plots for key relationships
            scatter_axes = [
                fig.add_subplot(gs[1, 0]),
                fig.add_subplot(gs[1, 1]),
                fig.add_subplot(gs[2, 0]),
                fig.add_subplot(gs[2, 1])
            ]
            
            self._plot_scatter_relationships(
                scatter_axes,
                daily_metrics,
                available_metrics
            )
            
            # Save figure
            output_path = output_dir / "correlations.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Correlations section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating correlations section: {e}", exc_info=True)
            print(f"Error generating correlations section: {e}")
            return None
    
    def _get_available_metrics(self, daily_metrics: DailyMetrics) -> List[str]:
        """
        Get list of available metrics for correlation analysis.
        
        Args:
            daily_metrics: The daily metrics data
            
        Returns:
            List of metric names that have sufficient data
        """
        available = []
        
        for metric in self.CORRELATION_METRICS:
            series = daily_metrics.get_metric(metric)
            if not series.empty and not series.isna().all():
                # Check that we have at least 10 non-null values
                if series.notna().sum() >= 10:
                    available.append(metric)
        
        return available
    
    def _plot_correlation_matrix(
        self,
        ax: Axes,
        daily_metrics: DailyMetrics,
        metrics: List[str]
    ) -> None:
        """
        Plot correlation matrix heatmap.
        
        Args:
            ax: Matplotlib axes to plot on
            daily_metrics: The daily metrics data
            metrics: List of metric names to include
        """
        # Build DataFrame with selected metrics
        data_dict = {}
        for metric in metrics:
            series = daily_metrics.get_metric(metric)
            data_dict[metric] = series
        
        df = pd.DataFrame(data_dict)
        
        # Calculate correlation matrix
        corr_matrix = df.corr()
        
        # Create heatmap
        im = ax.imshow(corr_matrix, cmap='RdBu_r', aspect='auto', vmin=-1, vmax=1)
        
        # Set ticks and labels
        ax.set_xticks(np.arange(len(metrics)))
        ax.set_yticks(np.arange(len(metrics)))
        ax.set_xticklabels(metrics, rotation=45, ha='right', fontsize=8)
        ax.set_yticklabels(metrics, fontsize=8)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Correlation Coefficient', rotation=270, labelpad=15, fontsize=9)
        
        # Add correlation values as text
        for i in range(len(metrics)):
            for j in range(len(metrics)):
                value = corr_matrix.iloc[i, j]
                if not np.isnan(value):
                    # Choose text color based on background
                    text_color = 'white' if abs(value) > 0.5 else 'black'
                    ax.text(j, i, f'{value:.2f}',
                           ha='center', va='center',
                           color=text_color, fontsize=7)
        
        ax.set_title("Correlation Matrix\nRelationships between key health metrics",
                    fontsize=10, pad=10)
    
    def _plot_scatter_relationships(
        self,
        axes: List[Axes],
        daily_metrics: DailyMetrics,
        available_metrics: List[str]
    ) -> None:
        """
        Plot scatter plots for key metric relationships.
        
        Args:
            axes: List of matplotlib axes to plot on
            daily_metrics: The daily metrics data
            available_metrics: List of available metric names
        """
        # Filter scatter pairs to only include available metrics
        valid_pairs = []
        for metric1, metric2, description in self.SCATTER_PAIRS:
            if metric1 in available_metrics and metric2 in available_metrics:
                valid_pairs.append((metric1, metric2, description))
        
        # If we don't have enough predefined pairs, generate some
        if len(valid_pairs) < len(axes):
            # Add additional pairs from available metrics
            for i, metric1 in enumerate(available_metrics):
                for metric2 in available_metrics[i+1:]:
                    if len(valid_pairs) >= len(axes):
                        break
                    # Check if this pair is not already in valid_pairs
                    if not any(p[0] == metric1 and p[1] == metric2 for p in valid_pairs):
                        description = f"{metric1} vs {metric2}"
                        valid_pairs.append((metric1, metric2, description))
                if len(valid_pairs) >= len(axes):
                    break
        
        # Plot each scatter relationship
        for idx, ax in enumerate(axes):
            if idx < len(valid_pairs):
                metric1, metric2, description = valid_pairs[idx]
                self._plot_scatter(ax, daily_metrics, metric1, metric2, description)
            else:
                # No more pairs to plot
                ax.text(0.5, 0.5, "No additional relationships",
                       ha='center', va='center', transform=ax.transAxes,
                       fontsize=9, color='gray')
                ax.set_xticks([])
                ax.set_yticks([])
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                ax.spines['bottom'].set_visible(False)
                ax.spines['left'].set_visible(False)
    
    def _plot_scatter(
        self,
        ax: Axes,
        daily_metrics: DailyMetrics,
        metric1: str,
        metric2: str,
        description: str
    ) -> None:
        """
        Plot scatter plot for two metrics.
        
        Args:
            ax: Matplotlib axes to plot on
            daily_metrics: The daily metrics data
            metric1: First metric name (x-axis)
            metric2: Second metric name (y-axis)
            description: Description for the plot title
        """
        # Get data
        x_data = daily_metrics.get_metric(metric1)
        y_data = daily_metrics.get_metric(metric2)
        
        # Combine and drop NaN
        combined = pd.DataFrame({
            'x': x_data,
            'y': y_data
        }).dropna()
        
        if combined.empty or len(combined) < 3:
            ax.text(0.5, 0.5, "Insufficient data",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title(description, fontsize=9)
            return
        
        # Plot scatter
        ax.scatter(combined['x'], combined['y'],
                  alpha=0.5, s=30, color='#3498DB', edgecolors='white', linewidth=0.5)
        
        # Add trend line if we have enough points
        if len(combined) >= 5:
            try:
                # Calculate linear regression
                z = np.polyfit(combined['x'], combined['y'], 1)
                p = np.poly1d(z)
                
                # Plot trend line
                x_line = np.linspace(combined['x'].min(), combined['x'].max(), 100)
                ax.plot(x_line, p(x_line), 
                       color='#E74C3C', linewidth=2, linestyle='--', alpha=0.7)
                
                # Calculate correlation coefficient
                corr = combined['x'].corr(combined['y'])
                
                # Add correlation annotation
                ax.text(0.05, 0.95, f'r = {corr:.3f}',
                       transform=ax.transAxes,
                       fontsize=9, fontweight='bold',
                       verticalalignment='top',
                       bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            except Exception:
                # If trend line fails, just skip it
                pass
        
        # Styling
        ax.set_xlabel(metric1, fontsize=8)
        ax.set_ylabel(metric2, fontsize=8)
        ax.set_title(description, fontsize=9, pad=5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.tick_params(axis='both', labelsize=7)
