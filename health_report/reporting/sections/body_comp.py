"""Body Composition section for health report.

This section generates visualizations showing body composition metrics:
- Body weight
- Body fat percentage
- Lean body mass
- Muscle mass
- Segmental muscle composition (if available)
"""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.BodyComp")


class BodyCompositionSection(ReportSection):
    """Body Composition section showing weight and body composition metrics."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="body_composition",
            title="Body Composition",
            order=4,
            required_metrics=["weight_kg", "body_fat_pct", "lean_mass_kg", "muscle_mass_kg"],
            optional_metrics=[
                "weight_kg_7d", "body_fat_pct_7d", "lean_mass_kg_7d", "muscle_mass_kg_7d",
                "water_pct", "water_pct_7d",
                "seg_muscle_l_arm", "seg_muscle_r_arm", "seg_muscle_trunk",
                "seg_muscle_l_leg", "seg_muscle_r_leg"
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
        Generate body composition visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (unused)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating body composition section")
        try:
            # Check if we have segmental data
            has_segmental = self._has_segmental_data(daily_metrics)
            
            # Create figure with appropriate number of subplots
            num_plots = 5 if has_segmental else 4
            fig, axes = plt.subplots(num_plots, 1, figsize=(11, 14 if has_segmental else 11))
            fig.suptitle("Body Composition Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Get body composition metrics
            weight = daily_metrics.get_metric("weight_kg")
            body_fat_pct = daily_metrics.get_metric("body_fat_pct")
            lean_mass = daily_metrics.get_metric("lean_mass_kg")
            muscle_mass = daily_metrics.get_metric("muscle_mass_kg")
            
            # Get rolling averages if available
            weight_7d = daily_metrics.get_metric("weight_kg_7d")
            body_fat_pct_7d = daily_metrics.get_metric("body_fat_pct_7d")
            lean_mass_7d = daily_metrics.get_metric("lean_mass_kg_7d")
            muscle_mass_7d = daily_metrics.get_metric("muscle_mass_kg_7d")
            
            # Get optional water percentage
            water_pct = daily_metrics.get_metric("water_pct")
            water_pct_7d = daily_metrics.get_metric("water_pct_7d")
            
            # Plot 1: Body weight
            self._plot_metric(
                axes[0],
                weight,
                weight_7d,
                "Body Weight (kg)",
                "Track weight trends over time",
                "#3498DB"
            )
            
            # Plot 2: Body fat percentage
            # Convert to percentage if stored as decimal (0-1)
            if not body_fat_pct.empty and body_fat_pct.max() <= 1.0:
                body_fat_pct = body_fat_pct * 100
                if not body_fat_pct_7d.empty:
                    body_fat_pct_7d = body_fat_pct_7d * 100
            
            self._plot_metric(
                axes[1],
                body_fat_pct,
                body_fat_pct_7d,
                "Body Fat Percentage (%)",
                "Lower is generally better for health",
                "#E74C3C"
            )
            
            # Plot 3: Lean mass and muscle mass comparison
            self._plot_mass_comparison(
                axes[2],
                lean_mass,
                muscle_mass,
                lean_mass_7d,
                muscle_mass_7d
            )
            
            # Plot 4: Body composition breakdown (stacked)
            self._plot_composition_breakdown(
                axes[3],
                weight,
                lean_mass,
                body_fat_pct
            )
            
            # Plot 5: Segmental muscle composition (if available)
            if has_segmental:
                seg_l_arm = daily_metrics.get_metric("seg_muscle_l_arm")
                seg_r_arm = daily_metrics.get_metric("seg_muscle_r_arm")
                seg_trunk = daily_metrics.get_metric("seg_muscle_trunk")
                seg_l_leg = daily_metrics.get_metric("seg_muscle_l_leg")
                seg_r_leg = daily_metrics.get_metric("seg_muscle_r_leg")
                
                self._plot_segmental_composition(
                    axes[4],
                    seg_l_arm,
                    seg_r_arm,
                    seg_trunk,
                    seg_l_leg,
                    seg_r_leg
                )
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "body_composition.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Body composition section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating body composition section: {e}", exc_info=True)
            print(f"Error generating body composition section: {e}")
            return None
    
    def _has_segmental_data(self, daily_metrics: DailyMetrics) -> bool:
        """
        Check if segmental body composition data is available.
        
        Args:
            daily_metrics: The daily metrics data
            
        Returns:
            True if at least some segmental data exists
        """
        segmental_metrics = [
            "seg_muscle_l_arm", "seg_muscle_r_arm", "seg_muscle_trunk",
            "seg_muscle_l_leg", "seg_muscle_r_leg"
        ]
        
        for metric in segmental_metrics:
            series = daily_metrics.get_metric(metric)
            if not series.empty and not series.isna().all():
                return True
        
        return False
    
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
    
    def _plot_mass_comparison(
        self,
        ax: plt.Axes,
        lean_mass: pd.Series,
        muscle_mass: pd.Series,
        lean_mass_7d: pd.Series,
        muscle_mass_7d: pd.Series
    ) -> None:
        """
        Plot comparison of lean mass and muscle mass.
        
        Args:
            ax: Matplotlib axes to plot on
            lean_mass: Lean body mass data (kg)
            muscle_mass: Muscle mass data (kg)
            lean_mass_7d: Lean mass 7-day average
            muscle_mass_7d: Muscle mass 7-day average
        """
        # Remove NaN values
        lean_clean = lean_mass.dropna()
        muscle_clean = muscle_mass.dropna()
        
        if lean_clean.empty and muscle_clean.empty:
            ax.text(0.5, 0.5, "No lean/muscle mass data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Lean Mass vs Muscle Mass", fontsize=10)
            return
        
        # Plot lean mass
        if not lean_clean.empty:
            ax.scatter(lean_clean.index, lean_clean.values,
                      alpha=0.4, s=20, color='#2ECC71', label="Lean Mass (daily)")
            
            # Plot rolling average if available
            if not lean_mass_7d.empty:
                lean_7d_clean = lean_mass_7d.dropna()
                if not lean_7d_clean.empty:
                    ax.plot(lean_7d_clean.index, lean_7d_clean.values,
                           color='#2ECC71', linewidth=2, label="Lean Mass (7-day avg)")
        
        # Plot muscle mass
        if not muscle_clean.empty:
            ax.scatter(muscle_clean.index, muscle_clean.values,
                      alpha=0.4, s=20, color='#9B59B6', label="Muscle Mass (daily)")
            
            # Plot rolling average if available
            if not muscle_mass_7d.empty:
                muscle_7d_clean = muscle_mass_7d.dropna()
                if not muscle_7d_clean.empty:
                    ax.plot(muscle_7d_clean.index, muscle_7d_clean.values,
                           color='#9B59B6', linewidth=2, label="Muscle Mass (7-day avg)")
        
        # Styling
        ax.set_title("Lean Mass vs Muscle Mass (kg)\nHigher values indicate better body composition",
                    fontsize=10, pad=5)
        ax.set_ylabel("Mass (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_composition_breakdown(
        self,
        ax: plt.Axes,
        weight: pd.Series,
        lean_mass: pd.Series,
        body_fat_pct: pd.Series
    ) -> None:
        """
        Plot stacked area chart showing body composition breakdown.
        
        Args:
            ax: Matplotlib axes to plot on
            weight: Body weight data (kg)
            lean_mass: Lean body mass data (kg)
            body_fat_pct: Body fat percentage (0-100)
        """
        # Combine data
        combined = pd.DataFrame({
            'weight': weight,
            'lean_mass': lean_mass,
            'body_fat_pct': body_fat_pct
        }).dropna()
        
        if combined.empty:
            ax.text(0.5, 0.5, "No composition breakdown data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Body Composition Breakdown", fontsize=10)
            return
        
        # Calculate fat mass from weight and body fat percentage
        # If body_fat_pct is in percentage (>1), convert to decimal
        if combined['body_fat_pct'].max() > 1.0:
            fat_mass = combined['weight'] * (combined['body_fat_pct'] / 100.0)
        else:
            fat_mass = combined['weight'] * combined['body_fat_pct']
        
        # Use lean_mass directly (should match weight - fat_mass)
        lean_mass_plot = combined['lean_mass']
        
        # Create stacked area chart
        ax.fill_between(combined.index, 0, lean_mass_plot,
                        label='Lean Mass', color='#2ECC71', alpha=0.8)
        ax.fill_between(combined.index, lean_mass_plot,
                        lean_mass_plot + fat_mass,
                        label='Fat Mass', color='#E74C3C', alpha=0.8)
        
        # Styling
        ax.set_title("Body Composition Breakdown\nStacked view of lean mass and fat mass",
                    fontsize=10, pad=5)
        ax.set_ylabel("Mass (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_segmental_composition(
        self,
        ax: plt.Axes,
        left_arm: pd.Series,
        right_arm: pd.Series,
        trunk: pd.Series,
        left_leg: pd.Series,
        right_leg: pd.Series
    ) -> None:
        """
        Plot segmental muscle composition over time.
        
        Args:
            ax: Matplotlib axes to plot on
            left_arm: Left arm muscle mass (kg)
            right_arm: Right arm muscle mass (kg)
            trunk: Trunk muscle mass (kg)
            left_leg: Left leg muscle mass (kg)
            right_leg: Right leg muscle mass (kg)
        """
        # Combine data
        segments = {
            'Left Arm': left_arm,
            'Right Arm': right_arm,
            'Trunk': trunk,
            'Left Leg': left_leg,
            'Right Leg': right_leg
        }
        
        # Filter out empty series
        available_segments = {name: series for name, series in segments.items()
                            if not series.empty and not series.isna().all()}
        
        if not available_segments:
            ax.text(0.5, 0.5, "No segmental composition data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Segmental Muscle Composition", fontsize=10)
            return
        
        # Create DataFrame from available segments
        df = pd.DataFrame(available_segments).dropna()
        
        if df.empty:
            ax.text(0.5, 0.5, "No segmental composition data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Segmental Muscle Composition", fontsize=10)
            return
        
        # Define colors for each segment
        colors = {
            'Left Arm': '#E74C3C',
            'Right Arm': '#E67E22',
            'Trunk': '#3498DB',
            'Left Leg': '#2ECC71',
            'Right Leg': '#27AE60'
        }
        
        # Plot each segment
        for segment_name in df.columns:
            segment_data = df[segment_name].dropna()
            if not segment_data.empty:
                ax.plot(segment_data.index, segment_data.values,
                       color=colors.get(segment_name, '#95A5A6'),
                       linewidth=2, marker='o', markersize=3,
                       label=segment_name, alpha=0.8)
        
        # Styling
        ax.set_title("Segmental Muscle Composition (kg)\nMuscle mass by body segment",
                    fontsize=10, pad=5)
        ax.set_ylabel("Muscle Mass (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)
        ax.legend(loc='upper left', fontsize=8, ncol=2)
        
        # Format x-axis
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
