"""Strength Progression section for health report.

This section generates visualizations showing strength progression from Fitbod data:
- Total training volume over time
- Estimated 1RM progression for major lifts
- Volume by muscle group
- Training frequency and consistency
"""

from pathlib import Path
from typing import Optional, Dict, List
from collections import defaultdict

import matplotlib.pyplot as plt
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Strength")


class StrengthProgressionSection(ReportSection):
    """Strength Progression section showing Fitbod workout analysis."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="strength_progression",
            title="Strength Progression",
            order=5,
            required_metrics=[],  # Requires parsed_data instead of daily metrics
            optional_metrics=[]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Args:
            daily_metrics: The daily metrics data (unused)
            **kwargs: Additional context, expects 'parsed_data' with Fitbod workouts
            
        Returns:
            True if Fitbod workout data is available, False otherwise
        """
        # Check if parsed_data is provided and contains Fitbod workouts
        parsed_data = kwargs.get('parsed_data', {})
        
        # Look for Fitbod workouts in parsed_data
        fitbod_data = parsed_data.get('fitbod', {})
        workouts = fitbod_data.get('workouts', [])
        
        # Need at least some workout data to generate
        return len(workouts) > 0
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """
        Generate strength progression visualization.
        
        Args:
            daily_metrics: The daily metrics data (unused)
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context, expects 'parsed_data' with Fitbod workouts
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating strength progression section")
        try:
            # Extract Fitbod workout data
            parsed_data = kwargs.get('parsed_data', {})
            fitbod_data = parsed_data.get('fitbod', {})
            workouts = fitbod_data.get('workouts', [])
            
            if not workouts:
                return None
            
            # Process workout data into time series
            workout_df = self._process_workouts(workouts)
            
            if workout_df.empty:
                return None
            
            # Create figure with 4 subplots
            fig, axes = plt.subplots(4, 1, figsize=(11, 14))
            fig.suptitle("Strength Progression Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Plot 1: Total training volume over time
            self._plot_volume_over_time(axes[0], workout_df)
            
            # Plot 2: Estimated 1RM progression
            self._plot_e1rm_progression(axes[1], workout_df)
            
            # Plot 3: Volume by muscle group
            self._plot_volume_by_muscle_group(axes[2], workout_df)
            
            # Plot 4: Training frequency
            self._plot_training_frequency(axes[3], workout_df)
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "strength_progression.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Strength progression section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating strength progression section: {e}", exc_info=True)
            print(f"Error generating strength progression section: {e}")
            return None
    
    def _process_workouts(self, workouts: List) -> pd.DataFrame:
        """
        Process workout data into a DataFrame for analysis.
        
        Args:
            workouts: List of ParsedWorkout objects
            
        Returns:
            DataFrame with workout statistics indexed by date
        """
        records = []
        
        for workout in workouts:
            if not hasattr(workout, 'stats') or not workout.stats:
                continue
            
            record = {
                'date': workout.start_time.date(),
                'total_volume_kg': workout.stats.get('total_volume_kg', 0),
                'max_e1rm': workout.stats.get('max_e1rm', 0),
                'unique_exercises': workout.stats.get('unique_exercises', 0),
                'total_sets': workout.stats.get('total_sets', 0),
                'muscle_groups': workout.stats.get('muscle_groups', []),
                'duration_min': workout.duration_min,
            }
            records.append(record)
        
        if not records:
            return pd.DataFrame()
        
        df = pd.DataFrame(records)
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        
        return df
    
    def _plot_volume_over_time(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot total training volume over time.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        if 'total_volume_kg' not in workout_df.columns:
            ax.text(0.5, 0.5, "No volume data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Total Training Volume", fontsize=10)
            return
        
        volume = workout_df['total_volume_kg']
        
        # Plot daily volume as bars
        ax.bar(volume.index, volume.values, alpha=0.6, color='#3498DB', label='Daily Volume')
        
        # Calculate and plot 7-day rolling average
        volume_7d = volume.rolling(window=7, min_periods=1).mean()
        ax.plot(volume_7d.index, volume_7d.values, color='#E74C3C', 
               linewidth=2, label='7-day avg')
        
        # Calculate trend
        if len(volume) > 1:
            x_numeric = (volume.index - volume.index[0]).days
            z = pd.Series(x_numeric).corr(volume)
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color='#3498DB', alpha=0.7)
        
        # Styling
        ax.set_title("Total Training Volume (kg)\nHigher volume indicates more work performed",
                    fontsize=10, pad=5)
        ax.set_ylabel("Volume (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_e1rm_progression(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot estimated 1RM progression over time.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        if 'max_e1rm' not in workout_df.columns:
            ax.text(0.5, 0.5, "No 1RM data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Estimated 1RM Progression", fontsize=10)
            return
        
        e1rm = workout_df['max_e1rm']
        
        # Filter out zero values
        e1rm_clean = e1rm[e1rm > 0]
        
        if e1rm_clean.empty:
            ax.text(0.5, 0.5, "No 1RM data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Estimated 1RM Progression", fontsize=10)
            return
        
        # Plot daily max e1RM as scatter
        ax.scatter(e1rm_clean.index, e1rm_clean.values, alpha=0.4, s=30, 
                  color='#2ECC71', label='Daily Max e1RM')
        
        # Calculate and plot 7-day rolling max
        e1rm_7d = e1rm_clean.rolling(window=7, min_periods=1).max()
        ax.plot(e1rm_7d.index, e1rm_7d.values, color='#27AE60', 
               linewidth=2, label='7-day max')
        
        # Calculate trend
        if len(e1rm_clean) > 1:
            x_numeric = (e1rm_clean.index - e1rm_clean.index[0]).days
            z = pd.Series(x_numeric).corr(e1rm_clean)
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color='#2ECC71', alpha=0.7)
        
        # Styling
        ax.set_title("Estimated 1RM Progression (kg)\nHigher values indicate strength gains",
                    fontsize=10, pad=5)
        ax.set_ylabel("e1RM (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_volume_by_muscle_group(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot training volume by muscle group.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        if 'muscle_groups' not in workout_df.columns:
            ax.text(0.5, 0.5, "No muscle group data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Volume by Muscle Group", fontsize=10)
            return
        
        # Aggregate volume by muscle group
        muscle_volume = defaultdict(float)
        
        for idx, row in workout_df.iterrows():
            volume = row.get('total_volume_kg', 0)
            muscle_groups = row.get('muscle_groups', [])
            
            if not muscle_groups or volume == 0:
                continue
            
            # Distribute volume evenly across muscle groups in the workout
            volume_per_group = volume / len(muscle_groups)
            for muscle in muscle_groups:
                muscle_volume[muscle] += volume_per_group
        
        if not muscle_volume:
            ax.text(0.5, 0.5, "No muscle group data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Volume by Muscle Group", fontsize=10)
            return
        
        # Sort by volume
        sorted_muscles = sorted(muscle_volume.items(), key=lambda x: x[1], reverse=True)
        muscles = [m[0] for m in sorted_muscles]
        volumes = [m[1] for m in sorted_muscles]
        
        # Define colors for muscle groups
        colors_map = {
            'Chest': '#E74C3C',
            'Back': '#3498DB',
            'Shoulders': '#F39C12',
            'Arms': '#9B59B6',
            'Quads': '#2ECC71',
            'Hamstrings': '#E67E22',
            'Glutes': '#1ABC9C',
            'Calves': '#95A5A6',
            'Core': '#34495E',
            'Cardio': '#E91E63',
            'Full Body': '#00BCD4',
            'Other': '#607D8B',
        }
        
        bar_colors = [colors_map.get(m, '#95A5A6') for m in muscles]
        
        # Create horizontal bar chart
        y_pos = range(len(muscles))
        ax.barh(y_pos, volumes, color=bar_colors, alpha=0.8)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(muscles, fontsize=8)
        
        # Styling
        ax.set_title("Total Volume by Muscle Group (kg)\nDistribution of training focus",
                    fontsize=10, pad=5)
        ax.set_xlabel("Total Volume (kg)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='x')
        ax.tick_params(axis='both', labelsize=8)
    
    def _plot_training_frequency(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot training frequency over time.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        # Resample to weekly frequency and count workouts
        weekly_workouts = workout_df.resample('W').size()
        
        if weekly_workouts.empty:
            ax.text(0.5, 0.5, "No frequency data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Training Frequency", fontsize=10)
            return
        
        # Plot weekly workout count as bars
        ax.bar(weekly_workouts.index, weekly_workouts.values, 
              width=5, alpha=0.6, color='#9B59B6', label='Workouts per week')
        
        # Calculate and plot 4-week rolling average
        freq_4w = weekly_workouts.rolling(window=4, min_periods=1).mean()
        ax.plot(freq_4w.index, freq_4w.values, color='#8E44AD', 
               linewidth=2, label='4-week avg')
        
        # Add reference line for recommended frequency (3-5 workouts/week)
        ax.axhline(y=4, color='#2ECC71', linestyle='--', linewidth=1, 
                  alpha=0.5, label='Target (4/week)')
        
        # Calculate trend
        if len(weekly_workouts) > 1:
            x_numeric = (weekly_workouts.index - weekly_workouts.index[0]).days
            z = pd.Series(x_numeric).corr(weekly_workouts)
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color='#9B59B6', alpha=0.7)
        
        # Styling
        ax.set_title("Training Frequency (workouts per week)\nConsistency is key for progress",
                    fontsize=10, pad=5)
        ax.set_ylabel("Workouts", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
