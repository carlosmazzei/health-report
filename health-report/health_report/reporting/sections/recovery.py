"""Recovery Dashboard section for health report.

This section generates a multi-panel visualization showing key recovery metrics:
- Resting Heart Rate (RHR)
- Heart Rate Variability (HRV)
- VO2 Max
- Wrist Temperature Delta
- Heart Rate Recovery
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Recovery")


class RecoveryDashboardSection(ReportSection):
    """Recovery Dashboard section showing key recovery metrics."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="recovery_dashboard",
            title="Recovery Dashboard",
            order=1,
            required_metrics=["rhr", "hrv", "vo2max", "wrist_temp_delta", "hr_recovery"],
            optional_metrics=["rhr_7d", "hrv_7d", "vo2max_7d", "wrist_temp_delta_7d", "hr_recovery_7d"]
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
        missing_metrics = []
        for metric in self.metadata.required_metrics:
            series = daily_metrics.get_metric(metric)
            if series.empty or series.isna().all():
                missing_metrics.append(metric)
        
        if missing_metrics:
            logger.warning(f"Cannot generate recovery dashboard: missing {', '.join(missing_metrics)}")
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
        Generate recovery dashboard visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating recovery dashboard section")
        try:
            # Create figure with 5 subplots (one for each metric)
            fig, axes = plt.subplots(5, 1, figsize=(11, 14))
            fig.suptitle("Recovery Dashboard", fontsize=16, fontweight='bold', y=0.995)
            
            # Get metrics
            rhr = daily_metrics.get_metric("rhr")
            hrv = daily_metrics.get_metric("hrv")
            vo2max = daily_metrics.get_metric("vo2max")
            wrist_temp = daily_metrics.get_metric("wrist_temp_delta")
            hr_recovery = daily_metrics.get_metric("hr_recovery")
            
            # Get rolling averages if available
            rhr_7d = daily_metrics.get_metric("rhr_7d")
            hrv_7d = daily_metrics.get_metric("hrv_7d")
            vo2max_7d = daily_metrics.get_metric("vo2max_7d")
            wrist_temp_7d = daily_metrics.get_metric("wrist_temp_delta_7d")
            hr_recovery_7d = daily_metrics.get_metric("hr_recovery_7d")
            
            # Plot 1: Resting Heart Rate
            self._plot_metric(
                axes[0],
                rhr,
                rhr_7d,
                "Resting Heart Rate (bpm)",
                "Lower is better",
                "#E74C3C"
            )
            
            # Plot 2: Heart Rate Variability
            self._plot_metric(
                axes[1],
                hrv,
                hrv_7d,
                "Heart Rate Variability (ms)",
                "Higher is better",
                "#3498DB"
            )
            
            # Plot 3: VO2 Max
            self._plot_metric(
                axes[2],
                vo2max,
                vo2max_7d,
                "VO2 Max (ml/kg/min)",
                "Higher is better",
                "#2ECC71"
            )
            
            # Plot 4: Wrist Temperature Delta
            self._plot_metric(
                axes[3],
                wrist_temp,
                wrist_temp_7d,
                "Wrist Temperature Delta (°C)",
                "Baseline indicates normal recovery",
                "#F39C12"
            )
            
            # Plot 5: Heart Rate Recovery
            self._plot_metric(
                axes[4],
                hr_recovery,
                hr_recovery_7d,
                "Heart Rate Recovery (bpm)",
                "Higher is better",
                "#9B59B6"
            )
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "recovery_dashboard.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Recovery dashboard section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating recovery dashboard: {e}", exc_info=True)
            print(f"Error generating recovery dashboard: {e}")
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
        Plot a single metric with optional rolling average.
        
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
            # Simple linear trend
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
