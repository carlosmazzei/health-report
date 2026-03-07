"""Example custom report section: Hydration Analysis.

This is a complete example implementation demonstrating how to create a custom
report section for the Health Report System. This section analyzes hydration
patterns using water intake data and correlates it with activity levels.

This example demonstrates:
- Implementing the ReportSection interface
- Declaring required and optional metrics
- Checking data availability
- Creating multi-panel visualizations
- Handling missing data gracefully
- Adding trend analysis
- Using the visualization engine
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Hydration")


class HydrationAnalysisSection(ReportSection):
    """Example custom section analyzing hydration patterns.
    
    This section demonstrates a complete implementation of a custom report section.
    It analyzes water intake patterns and correlates them with activity levels,
    providing insights into hydration habits.
    
    Features:
    - Daily water intake tracking
    - Hydration per activity calorie ratio
    - Correlation with activity levels
    - Weekly trend analysis
    - Hydration goal tracking
    
    Example Usage:
        >>> from health_report.reporting.generator import SectionRegistry
        >>> 
        >>> # Create and register the section
        >>> registry = SectionRegistry()
        >>> section = HydrationAnalysisSection()
        >>> registry.register(section)
        >>> 
        >>> # Check if section can be generated
        >>> if section.can_generate(daily_metrics):
        ...     # Generate the section
        ...     output_path = section.generate(
        ...         daily_metrics=daily_metrics,
        ...         viz_engine=VisualizationEngine(),
        ...         output_dir=Path('output')
        ...     )
        ...     print(f"Section saved to: {output_path}")
    """
    
    # Hydration goal in liters per day
    HYDRATION_GOAL_L = 3.0
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata.
        
        This defines the section's identity, display order, and data dependencies.
        
        Returns:
            SectionMetadata with name, title, order, and required/optional metrics
        """
        return SectionMetadata(
            name="hydration_analysis",
            title="Hydration Analysis",
            order=10,  # Display after standard sections
            required_metrics=["water_intake_l"],  # Must have water intake data
            optional_metrics=["active_cal", "steps", "workout_load"]  # Enhance analysis if available
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """Check if section can be generated with available data.
        
        This method verifies that all required metrics are present and contain
        sufficient data to generate meaningful visualizations.
        
        Args:
            daily_metrics: The daily metrics data
            **kwargs: Additional context (unused in this example)
            
        Returns:
            True if all required metrics are available with data, False otherwise
        """
        # Check that all required metrics exist and have at least some data
        missing_metrics = []
        for metric in self.metadata.required_metrics:
            series = daily_metrics.get_metric(metric)
            if series.empty or series.isna().all():
                missing_metrics.append(metric)
        
        if missing_metrics:
            logger.warning(
                f"Cannot generate hydration analysis: missing {', '.join(missing_metrics)}"
            )
            return False
        
        # Check that we have enough data points (at least 7 days)
        water_intake = daily_metrics.get_metric("water_intake_l")
        valid_days = water_intake.notna().sum()
        
        if valid_days < 7:
            logger.warning(
                f"Cannot generate hydration analysis: only {valid_days} days of data "
                f"(minimum 7 required)"
            )
            return False
        
        return True
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """Generate hydration analysis visualization.
        
        Creates a multi-panel visualization showing:
        1. Daily water intake with goal line
        2. Hydration per calorie ratio
        3. Correlation with activity levels
        4. Weekly trend analysis
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused in this example)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating hydration analysis section")
        
        try:
            # Create figure with 4 subplots
            fig, axes = plt.subplots(4, 1, figsize=(11, 14))
            fig.suptitle("Hydration Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get required metrics
            water_intake = daily_metrics.get_metric("water_intake_l")
            
            # Get optional metrics (may be empty)
            active_cal = daily_metrics.get_metric("active_cal")
            steps = daily_metrics.get_metric("steps")
            workout_load = daily_metrics.get_metric("workout_load")
            
            # Plot 1: Daily Water Intake
            self._plot_daily_intake(axes[0], water_intake)
            
            # Plot 2: Hydration per Calorie Ratio
            if not active_cal.empty:
                self._plot_hydration_per_calorie(axes[1], water_intake, active_cal)
            else:
                self._plot_no_data(axes[1], "Hydration per Calorie Ratio", 
                                  "Active calorie data not available")
            
            # Plot 3: Correlation with Activity
            if not steps.empty:
                self._plot_activity_correlation(axes[2], water_intake, steps)
            else:
                self._plot_no_data(axes[2], "Hydration vs Activity", 
                                  "Step count data not available")
            
            # Plot 4: Weekly Trend Analysis
            self._plot_weekly_trends(axes[3], water_intake)
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "hydration_analysis.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Hydration analysis section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None to allow other sections to continue
            logger.error(f"Error generating hydration analysis: {e}", exc_info=True)
            return None
    
    def _plot_daily_intake(self, ax: plt.Axes, water_intake: pd.Series) -> None:
        """Plot daily water intake with goal line.
        
        Args:
            ax: Matplotlib axes to plot on
            water_intake: Daily water intake in liters
        """
        # Remove NaN values
        data = water_intake.dropna()
        
        if data.empty:
            self._plot_no_data(ax, "Daily Water Intake", "No data available")
            return
        
        # Plot daily intake as bars
        ax.bar(data.index, data.values, alpha=0.6, color='#3498DB', label='Daily intake')
        
        # Add goal line
        ax.axhline(y=self.HYDRATION_GOAL_L, color='#2ECC71', linestyle='--', 
                  linewidth=2, label=f'Goal ({self.HYDRATION_GOAL_L}L)')
        
        # Calculate statistics
        avg_intake = data.mean()
        goal_achievement = (data >= self.HYDRATION_GOAL_L).sum() / len(data) * 100
        
        # Add statistics text
        stats_text = f"Avg: {avg_intake:.1f}L | Goal achieved: {goal_achievement:.0f}% of days"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=9, va='top', ha='left',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        # Styling
        ax.set_title("Daily Water Intake (Liters)", fontsize=11, fontweight='bold', pad=10)
        ax.set_ylabel("Liters", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper right', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_hydration_per_calorie(
        self,
        ax: plt.Axes,
        water_intake: pd.Series,
        active_cal: pd.Series
    ) -> None:
        """Plot hydration per calorie ratio.
        
        Args:
            ax: Matplotlib axes to plot on
            water_intake: Daily water intake in liters
            active_cal: Daily active calories burned
        """
        # Calculate ratio (ml per calorie)
        # Only for days with both metrics
        combined = pd.DataFrame({
            'water': water_intake,
            'cal': active_cal
        }).dropna()
        
        if combined.empty or (combined['cal'] == 0).all():
            self._plot_no_data(ax, "Hydration per Calorie Ratio", 
                             "Insufficient data for calculation")
            return
        
        # Calculate ratio (ml per calorie)
        combined['ratio'] = (combined['water'] * 1000) / combined['cal']
        
        # Plot as scatter with trend line
        ax.scatter(combined.index, combined['ratio'], alpha=0.5, s=30, 
                  color='#9B59B6', label='Daily ratio')
        
        # Add 7-day rolling average
        rolling_avg = combined['ratio'].rolling(window=7, min_periods=3).mean()
        ax.plot(rolling_avg.index, rolling_avg.values, color='#9B59B6', 
               linewidth=2, label='7-day avg')
        
        # Add reference line (recommended: 1-2 ml per calorie)
        ax.axhspan(1.0, 2.0, alpha=0.1, color='#2ECC71', label='Recommended range')
        
        # Calculate statistics
        avg_ratio = combined['ratio'].mean()
        
        # Add statistics text
        stats_text = f"Avg: {avg_ratio:.2f} ml/cal"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=9, va='top', ha='left',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        # Styling
        ax.set_title("Hydration per Calorie Ratio (ml/cal)", fontsize=11, 
                    fontweight='bold', pad=10)
        ax.set_ylabel("ml per calorie", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper right', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_activity_correlation(
        self,
        ax: plt.Axes,
        water_intake: pd.Series,
        steps: pd.Series
    ) -> None:
        """Plot correlation between hydration and activity.
        
        Args:
            ax: Matplotlib axes to plot on
            water_intake: Daily water intake in liters
            steps: Daily step count
        """
        # Combine data
        combined = pd.DataFrame({
            'water': water_intake,
            'steps': steps
        }).dropna()
        
        if combined.empty or len(combined) < 3:
            self._plot_no_data(ax, "Hydration vs Activity", 
                             "Insufficient data for correlation")
            return
        
        # Create scatter plot
        ax.scatter(combined['steps'], combined['water'], alpha=0.5, s=40, 
                  color='#E74C3C')
        
        # Add trend line
        if len(combined) >= 2:
            z = np.polyfit(combined['steps'], combined['water'], 1)
            p = np.poly1d(z)
            x_trend = np.linspace(combined['steps'].min(), combined['steps'].max(), 100)
            ax.plot(x_trend, p(x_trend), color='#E74C3C', linestyle='--', 
                   linewidth=2, alpha=0.7, label='Trend')
        
        # Calculate correlation
        correlation = combined['water'].corr(combined['steps'])
        
        # Add correlation text
        corr_text = f"Correlation: {correlation:.2f}"
        interpretation = "Strong" if abs(correlation) > 0.7 else "Moderate" if abs(correlation) > 0.4 else "Weak"
        ax.text(0.02, 0.98, f"{corr_text} ({interpretation})", 
               transform=ax.transAxes, fontsize=9, va='top', ha='left',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        # Styling
        ax.set_title("Hydration vs Activity Level", fontsize=11, 
                    fontweight='bold', pad=10)
        ax.set_xlabel("Daily Steps", fontsize=9)
        ax.set_ylabel("Water Intake (L)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        if len(combined) >= 2:
            ax.legend(loc='upper left', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
    
    def _plot_weekly_trends(self, ax: plt.Axes, water_intake: pd.Series) -> None:
        """Plot weekly trend analysis.
        
        Args:
            ax: Matplotlib axes to plot on
            water_intake: Daily water intake in liters
        """
        data = water_intake.dropna()
        
        if data.empty:
            self._plot_no_data(ax, "Weekly Trends", "No data available")
            return
        
        # Calculate weekly averages
        weekly_avg = data.resample('W').mean()
        
        if weekly_avg.empty:
            self._plot_no_data(ax, "Weekly Trends", "Insufficient data for weekly analysis")
            return
        
        # Plot weekly averages as bars
        ax.bar(weekly_avg.index, weekly_avg.values, width=5, alpha=0.6, 
              color='#F39C12', label='Weekly avg')
        
        # Add goal line
        ax.axhline(y=self.HYDRATION_GOAL_L, color='#2ECC71', linestyle='--', 
                  linewidth=2, label=f'Goal ({self.HYDRATION_GOAL_L}L)')
        
        # Calculate trend
        if len(weekly_avg) >= 2:
            x_numeric = np.arange(len(weekly_avg))
            z = np.polyfit(x_numeric, weekly_avg.values, 1)
            trend_direction = "↑" if z[0] > 0.01 else "↓" if z[0] < -0.01 else "→"
            trend_color = '#2ECC71' if z[0] > 0 else '#E74C3C' if z[0] < 0 else '#95A5A6'
            
            # Add trend indicator
            ax.text(0.98, 0.95, trend_direction, transform=ax.transAxes,
                   fontsize=24, ha='right', va='top', color=trend_color, alpha=0.7)
        
        # Calculate statistics
        avg_weekly = weekly_avg.mean()
        weeks_above_goal = (weekly_avg >= self.HYDRATION_GOAL_L).sum()
        total_weeks = len(weekly_avg)
        
        # Add statistics text
        stats_text = f"Avg: {avg_weekly:.1f}L | {weeks_above_goal}/{total_weeks} weeks above goal"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=9, va='top', ha='left',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        # Styling
        ax.set_title("Weekly Hydration Trends", fontsize=11, fontweight='bold', pad=10)
        ax.set_ylabel("Liters", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper right', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_no_data(self, ax: plt.Axes, title: str, message: str) -> None:
        """Plot a 'no data' message.
        
        Args:
            ax: Matplotlib axes to plot on
            title: Plot title
            message: Message to display
        """
        ax.text(0.5, 0.5, message, ha='center', va='center', 
               transform=ax.transAxes, fontsize=10, color='#7F8C8D')
        ax.set_title(title, fontsize=11, fontweight='bold', pad=10)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
