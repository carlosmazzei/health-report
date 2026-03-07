"""Sleep Analysis section for health report.

This section generates visualizations showing sleep metrics:
- Sleep stage breakdown (REM, Core, Deep)
- Sleep efficiency
- Total sleep time
- Time in bed
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Sleep")


class SleepAnalysisSection(ReportSection):
    """Sleep Analysis section showing sleep stages and efficiency."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="sleep_analysis",
            title="Sleep Analysis",
            order=2,
            required_metrics=["sleep_rem_min", "sleep_core_min", "sleep_deep_min", "sleep_efficiency"],
            optional_metrics=[
                "sleep_total_min", "sleep_inbed_min", "sleep_awake_min",
                "sleep_rem_min_7d", "sleep_core_min_7d", "sleep_deep_min_7d", 
                "sleep_efficiency_7d", "sleep_total_min_7d"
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
        Generate sleep analysis visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating sleep analysis section")
        try:
            # Create figure with 4 subplots
            fig, axes = plt.subplots(4, 1, figsize=(11, 14))
            fig.suptitle("Sleep Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get sleep stage metrics
            sleep_rem = daily_metrics.get_metric("sleep_rem_min")
            sleep_core = daily_metrics.get_metric("sleep_core_min")
            sleep_deep = daily_metrics.get_metric("sleep_deep_min")
            sleep_efficiency = daily_metrics.get_metric("sleep_efficiency")
            
            # Get optional metrics
            sleep_total = daily_metrics.get_metric("sleep_total_min")
            sleep_inbed = daily_metrics.get_metric("sleep_inbed_min")
            sleep_awake = daily_metrics.get_metric("sleep_awake_min")
            
            # Get rolling averages if available
            sleep_rem_7d = daily_metrics.get_metric("sleep_rem_min_7d")
            sleep_core_7d = daily_metrics.get_metric("sleep_core_min_7d")
            sleep_deep_7d = daily_metrics.get_metric("sleep_deep_min_7d")
            sleep_efficiency_7d = daily_metrics.get_metric("sleep_efficiency_7d")
            sleep_total_7d = daily_metrics.get_metric("sleep_total_min_7d")
            
            # Plot 1: Stacked area chart of sleep stages
            self._plot_sleep_stages(
                axes[0],
                sleep_rem,
                sleep_core,
                sleep_deep
            )
            
            # Plot 2: Total sleep time
            self._plot_metric(
                axes[1],
                sleep_total if not sleep_total.empty else sleep_rem + sleep_core + sleep_deep,
                sleep_total_7d,
                "Total Sleep Time (hours)",
                "Target: 7-9 hours",
                "#2ECC71"
            )
            
            # Plot 3: Sleep efficiency
            self._plot_metric(
                axes[2],
                sleep_efficiency,
                sleep_efficiency_7d,
                "Sleep Efficiency (%)",
                "Target: >85%",
                "#3498DB"
            )
            
            # Plot 4: Time in bed vs sleep time
            if not sleep_inbed.empty and not sleep_total.empty:
                self._plot_time_comparison(
                    axes[3],
                    sleep_inbed,
                    sleep_total,
                    sleep_awake
                )
            else:
                # If we don't have inbed time, just show awake time if available
                if not sleep_awake.empty:
                    self._plot_metric(
                        axes[3],
                        sleep_awake,
                        pd.Series(dtype=float),
                        "Awake Time in Bed (minutes)",
                        "Lower is better",
                        "#E74C3C"
                    )
                else:
                    axes[3].text(0.5, 0.5, "Time in bed data not available",
                               ha='center', va='center', transform=axes[3].transAxes)
                    axes[3].set_title("Time in Bed Analysis", fontsize=10)
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "sleep_analysis.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Sleep analysis section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating sleep analysis: {e}", exc_info=True)
            print(f"Error generating sleep analysis: {e}")
            return None
    
    def _plot_sleep_stages(
        self,
        ax: plt.Axes,
        rem: pd.Series,
        core: pd.Series,
        deep: pd.Series
    ) -> None:
        """
        Plot stacked area chart of sleep stages.
        
        Args:
            ax: Matplotlib axes to plot on
            rem: REM sleep data (minutes)
            core: Core sleep data (minutes)
            deep: Deep sleep data (minutes)
        """
        # Remove NaN values - use common index
        combined = pd.DataFrame({
            'rem': rem,
            'core': core,
            'deep': deep
        }).dropna()
        
        if combined.empty:
            ax.text(0.5, 0.5, "No sleep stage data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Sleep Stage Breakdown", fontsize=10)
            return
        
        # Convert to hours for better readability
        combined_hours = combined / 60.0
        
        # Create stacked area chart
        ax.fill_between(combined_hours.index, 0, combined_hours['deep'],
                        label='Deep', color='#9B59B6', alpha=0.8)
        ax.fill_between(combined_hours.index, combined_hours['deep'],
                        combined_hours['deep'] + combined_hours['core'],
                        label='Core', color='#3498DB', alpha=0.8)
        ax.fill_between(combined_hours.index,
                        combined_hours['deep'] + combined_hours['core'],
                        combined_hours['deep'] + combined_hours['core'] + combined_hours['rem'],
                        label='REM', color='#E74C3C', alpha=0.8)
        
        # Styling
        ax.set_title("Sleep Stage Breakdown\nStacked view of sleep stages", fontsize=10, pad=5)
        ax.set_ylabel("Hours", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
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
        # Convert minutes to hours if the data is in minutes (>100 suggests minutes)
        is_minutes = data.name and 'min' in data.name and data.max() > 100
        if is_minutes and 'hours' in title.lower():
            data = data / 60.0
            if not rolling_avg.empty:
                rolling_avg = rolling_avg / 60.0
        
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
    
    def _plot_time_comparison(
        self,
        ax: plt.Axes,
        time_inbed: pd.Series,
        time_asleep: pd.Series,
        time_awake: pd.Series
    ) -> None:
        """
        Plot comparison of time in bed vs time asleep.
        
        Args:
            ax: Matplotlib axes to plot on
            time_inbed: Time in bed data (minutes)
            time_asleep: Time asleep data (minutes)
            time_awake: Time awake in bed (minutes)
        """
        # Combine data
        combined = pd.DataFrame({
            'inbed': time_inbed,
            'asleep': time_asleep,
            'awake': time_awake
        }).dropna()
        
        if combined.empty:
            ax.text(0.5, 0.5, "No time in bed data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Time in Bed Analysis", fontsize=10)
            return
        
        # Convert to hours
        combined_hours = combined / 60.0
        
        # Plot time in bed as bars
        ax.bar(combined_hours.index, combined_hours['inbed'],
              label='Time in Bed', color='#95A5A6', alpha=0.5, width=0.8)
        
        # Plot time asleep as bars
        ax.bar(combined_hours.index, combined_hours['asleep'],
              label='Time Asleep', color='#2ECC71', alpha=0.8, width=0.8)
        
        # Styling
        ax.set_title("Time in Bed vs Time Asleep\nGreen shows actual sleep time", fontsize=10, pad=5)
        ax.set_ylabel("Hours", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
