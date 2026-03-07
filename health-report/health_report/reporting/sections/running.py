"""Running Form section for health report.

This section generates visualizations showing running form metrics from
Apple Watch Ultra 2 or compatible devices:
- Running power (watts)
- Running cadence (steps per minute)
- Stride length (meters)
- Vertical oscillation (centimeters)
- Ground contact time (milliseconds)

These metrics help runners optimize their form, reduce injury risk, and
improve running efficiency.
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Running")


class RunningFormSection(ReportSection):
    """Running Form section showing running biomechanics metrics."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="running_form",
            title="Running Form",
            order=7,
            required_metrics=["run_power_w", "run_cadence_spm", "run_stride_m", 
                            "run_vert_osc_cm", "run_gct_ms"],
            optional_metrics=["run_power_w_7d", "run_cadence_spm_7d", "run_stride_m_7d",
                            "run_vert_osc_cm_7d", "run_gct_ms_7d", "run_form_score"]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Args:
            daily_metrics: The daily metrics data
            **kwargs: Additional context (unused)
            
        Returns:
            True if all required metrics are available, False otherwise
        """
        # Check that all required metrics exist and have at least some data
        for metric in self.metadata.required_metrics:
            series = daily_metrics.get_metric(metric)
            if series.empty or series.isna().all():
                return False
        return True
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """
        Generate running form visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating running form section")
        try:
            # Create figure with 5 subplots (one for each metric)
            fig, axes = plt.subplots(5, 1, figsize=(11, 14))
            fig.suptitle("Running Form Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get running form metrics
            run_power = daily_metrics.get_metric("run_power_w")
            run_cadence = daily_metrics.get_metric("run_cadence_spm")
            run_stride = daily_metrics.get_metric("run_stride_m")
            run_vert_osc = daily_metrics.get_metric("run_vert_osc_cm")
            run_gct = daily_metrics.get_metric("run_gct_ms")
            
            # Get rolling averages if available
            run_power_7d = daily_metrics.get_metric("run_power_w_7d")
            run_cadence_7d = daily_metrics.get_metric("run_cadence_spm_7d")
            run_stride_7d = daily_metrics.get_metric("run_stride_m_7d")
            run_vert_osc_7d = daily_metrics.get_metric("run_vert_osc_cm_7d")
            run_gct_7d = daily_metrics.get_metric("run_gct_ms_7d")
            
            # Plot 1: Running Power
            self._plot_metric(
                axes[0],
                run_power,
                run_power_7d,
                "Running Power (watts)",
                "Higher power indicates greater effort",
                "#E74C3C"
            )
            
            # Plot 2: Running Cadence
            self._plot_metric(
                axes[1],
                run_cadence,
                run_cadence_7d,
                "Running Cadence (steps/min)",
                "Optimal range: 170-180 spm",
                "#3498DB"
            )
            
            # Plot 3: Stride Length
            self._plot_metric(
                axes[2],
                run_stride,
                run_stride_7d,
                "Stride Length (meters)",
                "Longer strides at same cadence = faster pace",
                "#2ECC71"
            )
            
            # Plot 4: Vertical Oscillation
            self._plot_metric(
                axes[3],
                run_vert_osc,
                run_vert_osc_7d,
                "Vertical Oscillation (cm)",
                "Lower is better - less wasted energy",
                "#F39C12"
            )
            
            # Plot 5: Ground Contact Time
            self._plot_metric(
                axes[4],
                run_gct,
                run_gct_7d,
                "Ground Contact Time (ms)",
                "Lower is better - faster turnover",
                "#9B59B6"
            )
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "running_form.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Running form section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating running form section: {e}", exc_info=True)
            print(f"Error generating running form section: {e}")
            return None
    
    def _plot_metric(
        self,
        ax: plt.Axes,
        data: pd.Series,
        rolling_avg: pd.Series,
        title: str,
        subtitle: str,
        color: str
    ) -> None:
        """
        Plot a single running metric with optional rolling average.
        
        Args:
            ax: Matplotlib axes to plot on
            data: Daily metric data
            rolling_avg: 7-day rolling average (can be empty)
            title: Plot title
            subtitle: Plot subtitle
            color: Color for the plot
        """
        # Remove NaN values for plotting
        data_clean = data.dropna()
        
        if data_clean.empty:
            ax.text(0.5, 0.5, "No data available", 
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title(f"{title}\n{subtitle}", fontsize=10)
            return
        
        # Plot daily values as scatter
        ax.scatter(data_clean.index, data_clean.values, 
                  alpha=0.4, s=20, color=color, label="Daily")
        
        # Plot rolling average if available
        if not rolling_avg.empty:
            rolling_avg_clean = rolling_avg.dropna()
            if not rolling_avg_clean.empty:
                ax.plot(rolling_avg_clean.index, rolling_avg_clean.values,
                       color=color, linewidth=2, label="7-day avg")
        
        # Calculate and display trend
        if len(data_clean) > 1:
            # Simple linear trend using correlation
            x_numeric = (data_clean.index - data_clean.index[0]).days
            z = pd.Series(x_numeric).corr(data_clean)
            
            # Add trend annotation
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color=color, alpha=0.7)
        
        # Styling
        ax.set_title(f"{title}\n{subtitle}", fontsize=10, pad=5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
