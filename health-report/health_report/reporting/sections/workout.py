"""Workout Deep Dive section for health report.

This section generates detailed visualizations of workout data:
- Workout frequency and consistency over time
- Workout duration distribution by type
- Calories burned by workout type
- Heart rate zones during workouts
- Distance-based workout analysis (running, cycling, etc.)
"""

from pathlib import Path
from typing import Optional, Dict, List
from collections import defaultdict

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from health_report.processing.schema import DailyMetrics
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Workout")


class WorkoutDeepDiveSection(ReportSection):
    """Workout Deep Dive section showing detailed workout analysis."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="workout_deepdive",
            title="Workout Deep Dive",
            order=9,
            required_metrics=[],  # Requires parsed_data instead of daily metrics
            optional_metrics=[]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Args:
            daily_metrics: The daily metrics data (unused)
            **kwargs: Additional context, expects 'parsed_data' with workouts
            
        Returns:
            True if workout data is available, False otherwise
        """
        # Check if parsed_data is provided and contains workouts
        parsed_data = kwargs.get('parsed_data', {})
        
        # Look for workouts from any source (Apple Health, Fitbod, etc.)
        # Apple Health workouts are in parsed_data['apple_health']['workouts']
        apple_health_data = parsed_data.get('apple_health', {})
        workouts = apple_health_data.get('workouts', [])
        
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
        Generate workout deep dive visualization.
        
        Args:
            daily_metrics: The daily metrics data (unused)
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context, expects 'parsed_data' with workouts
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        logger.info("Generating workout deep dive section")
        try:
            # Extract workout data
            parsed_data = kwargs.get('parsed_data', {})
            apple_health_data = parsed_data.get('apple_health', {})
            workouts = apple_health_data.get('workouts', [])
            
            if not workouts:
                return None
            
            # Process workout data into DataFrame
            workout_df = self._process_workouts(workouts)
            
            if workout_df.empty:
                return None
            
            # Create figure with 4 subplots
            fig, axes = plt.subplots(4, 1, figsize=(11, 14))
            fig.suptitle("Workout Deep Dive Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Plot 1: Workout frequency over time
            self._plot_workout_frequency(axes[0], workout_df)
            
            # Plot 2: Duration distribution by workout type
            self._plot_duration_by_type(axes[1], workout_df)
            
            # Plot 3: Calories by workout type
            self._plot_calories_by_type(axes[2], workout_df)
            
            # Plot 4: Heart rate analysis
            self._plot_heart_rate_analysis(axes[3], workout_df)
            
            # Adjust layout
            plt.tight_layout()
            
            # Save figure
            output_path = output_dir / "workout_deepdive.png"
            saved_path = viz_engine.save_figure(fig, output_path)
            logger.info(f"Workout deep dive section generated successfully: {saved_path}")
            return saved_path
            
        except Exception as e:
            # Log error and return None
            logger.error(f"Error generating workout deep dive section: {e}", exc_info=True)
            print(f"Error generating workout deep dive section: {e}")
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
            record = {
                'date': workout.start_time.date(),
                'datetime': workout.start_time,
                'workout_type': workout.workout_type,
                'duration_min': workout.duration_min,
                'calories': workout.calories,
                'distance_km': workout.distance_km if workout.distance_km else 0,
            }
            
            # Add stats if available
            if hasattr(workout, 'stats') and workout.stats:
                record['hr_avg'] = workout.stats.get('hr_avg', np.nan)
                record['hr_max'] = workout.stats.get('hr_max', np.nan)
                record['run_power_w'] = workout.stats.get('run_power_w', np.nan)
                record['run_cadence'] = workout.stats.get('run_cadence', np.nan)
                record['avg_mets'] = workout.stats.get('avg_mets', np.nan)
                record['elev_asc_m'] = workout.stats.get('elev_asc_m', np.nan)
            else:
                record['hr_avg'] = np.nan
                record['hr_max'] = np.nan
                record['run_power_w'] = np.nan
                record['run_cadence'] = np.nan
                record['avg_mets'] = np.nan
                record['elev_asc_m'] = np.nan
            
            records.append(record)
        
        if not records:
            return pd.DataFrame()
        
        df = pd.DataFrame(records)
        df['date'] = pd.to_datetime(df['date'])
        
        return df
    
    def _plot_workout_frequency(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot workout frequency over time.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        # Group by date and count workouts per day
        daily_counts = workout_df.groupby('date').size()
        
        # Resample to weekly frequency
        weekly_counts = daily_counts.resample('W').sum()
        
        if weekly_counts.empty:
            ax.text(0.5, 0.5, "No frequency data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Workout Frequency", fontsize=10)
            return
        
        # Plot weekly workout count as bars
        ax.bar(weekly_counts.index, weekly_counts.values,
              width=5, alpha=0.6, color='#3498DB', label='Workouts per week')
        
        # Calculate and plot 4-week rolling average
        freq_4w = weekly_counts.rolling(window=4, min_periods=1).mean()
        ax.plot(freq_4w.index, freq_4w.values, color='#2C3E50',
               linewidth=2, label='4-week avg')
        
        # Add reference line for recommended frequency
        ax.axhline(y=4, color='#2ECC71', linestyle='--', linewidth=1,
                  alpha=0.5, label='Target (4/week)')
        
        # Calculate trend
        if len(weekly_counts) > 1:
            x_numeric = (weekly_counts.index - weekly_counts.index[0]).days
            z = pd.Series(x_numeric).corr(weekly_counts)
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color='#3498DB', alpha=0.7)
        
        # Styling
        ax.set_title("Workout Frequency (per week)\nConsistency is key for fitness gains",
                    fontsize=10, pad=5)
        ax.set_ylabel("Workouts", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=8)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    def _plot_duration_by_type(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot workout duration distribution by type.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        # Aggregate total duration by workout type
        duration_by_type = workout_df.groupby('workout_type')['duration_min'].sum()
        
        # Sort by duration
        duration_by_type = duration_by_type.sort_values(ascending=True)
        
        if duration_by_type.empty:
            ax.text(0.5, 0.5, "No duration data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Duration by Workout Type", fontsize=10)
            return
        
        # Define colors for workout types
        colors_map = {
            'Running': '#E74C3C',
            'Cycling': '#3498DB',
            'Swimming': '#1ABC9C',
            'Walking': '#95A5A6',
            'Hiking': '#F39C12',
            'Strength Training': '#9B59B6',
            'HIIT': '#E67E22',
            'Yoga': '#2ECC71',
            'Pilates': '#16A085',
            'Elliptical': '#34495E',
            'Rowing': '#C0392B',
            'Other': '#7F8C8D',
        }
        
        bar_colors = [colors_map.get(wt, '#95A5A6') for wt in duration_by_type.index]
        
        # Create horizontal bar chart
        y_pos = range(len(duration_by_type))
        ax.barh(y_pos, duration_by_type.values, color=bar_colors, alpha=0.8)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(duration_by_type.index, fontsize=8)
        
        # Styling
        ax.set_title("Total Duration by Workout Type (minutes)\nTime spent on each activity",
                    fontsize=10, pad=5)
        ax.set_xlabel("Total Duration (min)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='x')
        ax.tick_params(axis='both', labelsize=8)
    
    def _plot_calories_by_type(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot calories burned by workout type.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        # Aggregate total calories by workout type
        calories_by_type = workout_df.groupby('workout_type')['calories'].sum()
        
        # Sort by calories
        calories_by_type = calories_by_type.sort_values(ascending=False)
        
        if calories_by_type.empty:
            ax.text(0.5, 0.5, "No calorie data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Calories by Workout Type", fontsize=10)
            return
        
        # Take top 10 workout types
        top_10 = calories_by_type.head(10)
        
        # Define colors for workout types
        colors_map = {
            'Running': '#E74C3C',
            'Cycling': '#3498DB',
            'Swimming': '#1ABC9C',
            'Walking': '#95A5A6',
            'Hiking': '#F39C12',
            'Strength Training': '#9B59B6',
            'HIIT': '#E67E22',
            'Yoga': '#2ECC71',
            'Pilates': '#16A085',
            'Elliptical': '#34495E',
            'Rowing': '#C0392B',
            'Other': '#7F8C8D',
        }
        
        pie_colors = [colors_map.get(wt, '#95A5A6') for wt in top_10.index]
        
        # Create pie chart
        wedges, texts, autotexts = ax.pie(
            top_10.values,
            labels=top_10.index,
            colors=pie_colors,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'fontsize': 8}
        )
        
        # Make percentage text bold
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(7)
        
        # Styling
        ax.set_title("Calories Burned by Workout Type\nDistribution of energy expenditure",
                    fontsize=10, pad=5)
    
    def _plot_heart_rate_analysis(self, ax: plt.Axes, workout_df: pd.DataFrame) -> None:
        """
        Plot heart rate analysis during workouts.
        
        Args:
            ax: Matplotlib axes to plot on
            workout_df: DataFrame with workout data
        """
        # Filter workouts with heart rate data
        hr_data = workout_df[workout_df['hr_avg'].notna()].copy()
        
        if hr_data.empty:
            ax.text(0.5, 0.5, "No heart rate data available",
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title("Heart Rate Analysis", fontsize=10)
            return
        
        # Sort by date
        hr_data = hr_data.sort_values('datetime')
        
        # Plot average heart rate over time
        ax.scatter(hr_data['datetime'], hr_data['hr_avg'],
                  alpha=0.5, s=40, color='#E74C3C', label='Avg HR', edgecolors='#C0392B', linewidth=0.5)
        
        # Plot max heart rate over time
        hr_max_data = hr_data[hr_data['hr_max'].notna()]
        if not hr_max_data.empty:
            ax.scatter(hr_max_data['datetime'], hr_max_data['hr_max'],
                      alpha=0.3, s=30, color='#E67E22', label='Max HR', marker='^')
        
        # Calculate and plot 7-day rolling average of avg HR
        hr_data_indexed = hr_data.set_index('datetime')
        hr_avg_7d = hr_data_indexed['hr_avg'].rolling(window='7D', min_periods=1).mean()
        ax.plot(hr_avg_7d.index, hr_avg_7d.values, color='#C0392B',
               linewidth=2, label='7-day avg')
        
        # Add heart rate zones (approximate)
        # Zone 1: 50-60% max HR (light)
        # Zone 2: 60-70% max HR (moderate)
        # Zone 3: 70-80% max HR (aerobic)
        # Zone 4: 80-90% max HR (threshold)
        # Zone 5: 90-100% max HR (max effort)
        # Assuming max HR ~190 for reference
        ax.axhspan(95, 114, alpha=0.05, color='#95A5A6', label='Zone 1 (Light)')
        ax.axhspan(114, 133, alpha=0.05, color='#3498DB', label='Zone 2 (Moderate)')
        ax.axhspan(133, 152, alpha=0.05, color='#2ECC71', label='Zone 3 (Aerobic)')
        ax.axhspan(152, 171, alpha=0.05, color='#F39C12', label='Zone 4 (Threshold)')
        ax.axhspan(171, 190, alpha=0.05, color='#E74C3C', label='Zone 5 (Max)')
        
        # Calculate trend
        if len(hr_data) > 1:
            x_numeric = (hr_data['datetime'] - hr_data['datetime'].iloc[0]).dt.total_seconds()
            z = pd.Series(x_numeric.values).corr(hr_data['hr_avg'])
            trend_text = "↑" if z > 0.1 else "↓" if z < -0.1 else "→"
            ax.text(0.98, 0.95, trend_text, transform=ax.transAxes,
                   fontsize=20, ha='right', va='top', color='#E74C3C', alpha=0.7)
        
        # Styling
        ax.set_title("Heart Rate During Workouts (bpm)\nTraining intensity over time",
                    fontsize=10, pad=5)
        ax.set_ylabel("Heart Rate (bpm)", fontsize=9)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5, axis='y')
        ax.legend(loc='upper left', fontsize=7, ncol=2)
        ax.tick_params(axis='both', labelsize=8)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # Set y-axis limits to show zones clearly
        ax.set_ylim(80, 200)
