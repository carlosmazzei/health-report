"""Wellness section for health report.

This section generates visualizations showing general wellness metrics:
- Blood oxygen saturation (SpO2)
- Respiratory rate
- Environmental noise exposure
- Daylight exposure
- Mindfulness minutes
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Wellness")


class WellnessSection(ReportSection):
    """Wellness section showing general wellness metrics."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="wellness",
            title="Wellness Metrics",
            order=8,
            required_metrics=["spo2", "resp_rate"],
            optional_metrics=[
                "noise_db", "daylight_min", "mindful_min",
                "spo2_7d", "resp_rate_7d", "noise_db_7d", 
                "daylight_min_7d", "mindful_min_7d"
            ]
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
        Generate wellness metrics visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating wellness section")
        try:
            # Create figure with 5 subplots (one for each metric)
            fig, axes = plt.subplots(5, 1, figsize=(11, 14))
            fig.suptitle("Wellness Metrics", fontsize=16, fontweight='bold', y=0.995)
            
            # Get required metrics
            spo2 = daily_metrics.get_metric("spo2")
            resp_rate = daily_metrics.get_metric("resp_rate")
            
            # Get optional metrics
            noise_db = daily_metrics.get_metric("noise_db")
            daylight_min = daily_metrics.get_metric("daylight_min")
            mindful_min = daily_metrics.get_metric("mindful_min")
            
            # Get rolling averages if available
            spo2_7d = daily_metrics.get_metric("spo2_7d")
            resp_rate_7d = daily_metrics.get_metric("resp_rate_7d")
            noise_db_7d = daily_metrics.get_metric("noise_db_7d")
            daylight_min_7d = daily_metrics.get_metric("daylight_min_7d")
            mindful_min_7d = daily_metrics.get_metric("mindful_min_7d")
            
            # Plot 1: Blood Oxygen Saturation (SpO2)
            self._plot_metric(
                axes[0],
                spo2,
                spo2_7d,
                "Blood Oxygen Saturation (SpO2) (%)",
                "Normal: 95-100%",
                "#E74C3C"
            )
            
            # Plot 2: Respiratory Rate
            self._plot_metric(
                axes[1],
                resp_rate,
                resp_rate_7d,
                "Respiratory Rate (breaths/min)",
                "Normal: 12-20 breaths/min",
                "#3498DB"
            )
            
            # Plot 3: Environmental Noise Exposure
            if not noise_db.empty and not noise_db.isna().all():
                self._plot_metric(
                    axes[2],
                    noise_db,
                    noise_db_7d,
                    "Environmental Noise Exposure (dB)",
                    "Lower is better for hearing health",
                    "#F39C12"
                )
            else:
                axes[2].text(0.5, 0.5, "No noise exposure data available",
                           ha='center', va='center', transform=axes[2].transAxes)
                axes[2].set_title("Environmental Noise Exposure (dB)\nLower is better for hearing health", 
                                fontsize=10)
            
            # Plot 4: Daylight Exposure
            if not daylight_min.empty and not daylight_min.isna().all():
                self._plot_metric(
                    axes[3],
                    daylight_min,
                    daylight_min_7d,
                    "Daylight Exposure (minutes)",
                    "Target: 30+ minutes daily",
                    "#2ECC71"
                )
            else:
                axes[3].text(0.5, 0.5, "No daylight exposure data available",
                           ha='center', va='center', transform=axes[3].transAxes)
                axes[3].set_title("Daylight Exposure (minutes)\nTarget: 30+ minutes daily", 
                                fontsize=10)
            
            # Plot 5: Mindfulness Minutes
            if not mindful_min.empty and not mindful_min.isna().all():
                self._plot_metric(
                    axes[4],
                    mindful_min,
                    mindful_min_7d,
                    "Mindfulness Minutes",
                    "Regular practice supports mental health",
                    "#9B59B6"
                )
            else:
                axes[4].text(0.5, 0.5, "No mindfulness data available",
                           ha='center', va='center', transform=axes[4].transAxes)
                axes[4].set_title("Mindfulness Minutes\nRegular practice supports mental health", 
                                fontsize=10)
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "wellness.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Wellness section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating wellness section: {e}", exc_info=True)
            print(f"Error generating wellness section: {e}")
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
