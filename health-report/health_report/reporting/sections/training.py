"""Training Load section for health report.

This section generates visualizations showing training load metrics:
- Daily workout load (active calories)
- Acute workload (7-day average)
- Chronic workload (28-day average)
- Acute:Chronic Workload Ratio (ACWR)

The ACWR is a key metric for training load management, helping to identify
when training load is increasing too quickly (injury risk) or decreasing
(detraining risk). Optimal ACWR is typically between 0.8 and 1.3.
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Training")


class TrainingLoadSection(ReportSection):
    """Training Load section showing workout load and ACWR metrics."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="training_load",
            title="Training Load",
            order=3,
            required_metrics=["workout_load", "acwr_acute", "acwr_chronic", "acwr"],
            optional_metrics=[]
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
        Generate training load visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating training load section")
        try:
            # Create figure with 3 subplots
            fig, axes = plt.subplots(3, 1, figsize=(11, 11))
            fig.suptitle("Training Load Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get training load metrics
            workout_load = daily_metrics.get_metric("workout_load")
            acwr_acute = daily_metrics.get_metric("acwr_acute")
            acwr_chronic = daily_metrics.get_metric("acwr_chronic")
            acwr = daily_metrics.get_metric("acwr")
            
            # Plot 1: Daily workout load with acute/chronic averages
            self._plot_workout_load(
                axes[0],
                workout_load,
                acwr_acute,
                acwr_chronic
            )
            
            # Plot 2: ACWR over time with risk zones
            self._plot_acwr(
                axes[1],
                acwr
            )
            
            # Plot 3: Acute vs Chronic workload scatter
            self._plot_acute_vs_chronic(
                axes[2],
                acwr_acute,
                acwr_chronic
            )
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "training_load.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Training load section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating training load section: {e}", exc_info=True)
            print(f"Error generating training load section: {e}")
            return None
    
    def _plot_workout_load(
        self,
        ax: plt.Axes,
        workout_load: pd.Series,
        acute: pd.Series,
        chronic: pd.Series
    ) -> None:
        """
        Plot daily workout load with acute and chronic averages.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_load: Daily workout load (active calories)
            acute: Acute workload (7-day average)
            chronic: Chronic workload (28-day average)
        """
        # Remove NaN values
        workout_load_clean = workout_load.dropna()
        acute_clean = acute.dropna()
        chronic_clean = chronic.dropna()
        
        if workout_load_clean.empty:
            ax.text(0.5, 0.5, "No workout load data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Daily Workout Load", fontsize=10)
            return
        
        # Plot daily workout load as bars
        ax.bar(workout_load_clean.index, workout_load_clean.values,
              alpha=0.3, color='#95A5A6', label='Daily Load', width=0.8)
        
        # Plot acute workload (7-day average)
        if not acute_clean.empty:
            ax.plot(acute_clean.index, acute_clean.values,
                   color='#E74C3C', linewidth=2, label='Acute (7-day avg)')
        
        # Plot chronic workload (28-day average)
        if not chronic_clean.empty:
            ax.plot(chronic_clean.index, chronic_clean.values,
                   color='#3498DB', linewidth=2, label='Chronic (28-day avg)')
        
        # Styling
        ax.set_title("Daily Workout Load\nActive calories with rolling averages", 
                    fontsize=10, pad=5)
        ax.set_ylabel("Active Calories", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_acwr(
        self,
        ax: plt.Axes,
        acwr: pd.Series
    ) -> None:
        """
        Plot ACWR over time with risk zones.
        
        Args:
            ax: Matplotlib axes to plot on
            acwr: Acute:Chronic Workload Ratio
        """
        # Remove NaN values
        acwr_clean = acwr.dropna()
        
        if acwr_clean.empty:
            ax.text(0.5, 0.5, "No ACWR data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Acute:Chronic Workload Ratio (ACWR)", fontsize=10)
            return
        
        # Define risk zones
        # ACWR < 0.8: Detraining risk (undertraining)
        # ACWR 0.8-1.3: Optimal zone
        # ACWR > 1.3: Injury risk (overtraining)
        
        # Fill background zones
        ax.axhspan(0, 0.8, alpha=0.1, color='#F39C12', label='Detraining Risk')
        ax.axhspan(0.8, 1.3, alpha=0.1, color='#2ECC71', label='Optimal Zone')
        ax.axhspan(1.3, acwr_clean.max() * 1.1 if acwr_clean.max() > 1.3 else 2.0,
                  alpha=0.1, color='#E74C3C', label='Injury Risk')
        
        # Plot ACWR line
        ax.plot(acwr_clean.index, acwr_clean.values,
               color='#34495E', linewidth=2, marker='o', markersize=4,
               label='ACWR')
        
        # Add reference lines
        ax.axhline(y=0.8, color='#F39C12', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=1.3, color='#E74C3C', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=1.0, color='#2ECC71', linestyle='-', linewidth=1, alpha=0.5)
        
        # Styling
        ax.set_title("Acute:Chronic Workload Ratio (ACWR)\nOptimal range: 0.8-1.3",
                    fontsize=10, pad=5)
        ax.set_ylabel("ACWR", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8)
        
        # Set y-axis limits to show zones clearly
        y_min = max(0, acwr_clean.min() * 0.9)
        y_max = min(2.0, acwr_clean.max() * 1.1)
        ax.set_ylim(y_min, y_max)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_acute_vs_chronic(
        self,
        ax: plt.Axes,
        acute: pd.Series,
        chronic: pd.Series
    ) -> None:
        """
        Plot acute vs chronic workload scatter with risk zones.
        
        Args:
            ax: Matplotlib axes to plot on
            acute: Acute workload (7-day average)
            chronic: Chronic workload (28-day average)
        """
        # Combine data
        combined = pd.DataFrame({
            'acute': acute,
            'chronic': chronic
        }).dropna()
        
        if combined.empty:
            ax.text(0.5, 0.5, "No acute/chronic data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Acute vs Chronic Workload", fontsize=10)
            return
        
        # Plot scatter
        ax.scatter(combined['chronic'], combined['acute'],
                  alpha=0.6, s=50, color='#3498DB', edgecolors='#2C3E50', linewidth=0.5)
        
        # Add diagonal reference lines for ACWR zones
        max_val = max(combined['chronic'].max(), combined['acute'].max()) * 1.1
        
        # ACWR = 1.0 line (acute = chronic)
        ax.plot([0, max_val], [0, max_val],
               color='#2ECC71', linestyle='-', linewidth=2, alpha=0.7, label='ACWR = 1.0')
        
        # ACWR = 0.8 line (acute = 0.8 * chronic)
        ax.plot([0, max_val], [0, max_val * 0.8],
               color='#F39C12', linestyle='--', linewidth=1.5, alpha=0.7, label='ACWR = 0.8')
        
        # ACWR = 1.3 line (acute = 1.3 * chronic)
        ax.plot([0, max_val], [0, max_val * 1.3],
               color='#E74C3C', linestyle='--', linewidth=1.5, alpha=0.7, label='ACWR = 1.3')
        
        # Fill zones
        ax.fill_between([0, max_val], [0, max_val * 0.8], 0,
                       alpha=0.05, color='#F39C12')
        ax.fill_between([0, max_val], [0, max_val * 0.8], [0, max_val * 1.3],
                       alpha=0.05, color='#2ECC71')
        ax.fill_between([0, max_val], [0, max_val * 1.3], max_val,
                       alpha=0.05, color='#E74C3C')
        
        # Styling
        ax.set_title("Acute vs Chronic Workload\nScatter plot showing ACWR zones",
                    fontsize=10, pad=5)
        ax.set_xlabel("Chronic Workload (28-day avg)", fontsize=9)
        ax.set_ylabel("Acute Workload (7-day avg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8)
        
        # Set equal aspect ratio for better interpretation
        ax.set_aspect('equal', adjustable='box')
        
        # Format axes
        ax.tick_params(axis='both', labelsize=8)
