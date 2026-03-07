"""Data structure definitions for processed health metrics.

This module defines the DailyMetrics class, which wraps a pandas DataFrame
containing daily aggregated health metrics from various data sources.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd


@dataclass
class DailyMetrics:
    """Container for daily aggregated health metrics.
    
    This class wraps a pandas DataFrame with a date index and columns for each metric.
    It provides convenient methods for exporting data and accessing specific metrics.
    
    Attributes:
        data: DataFrame with date index and metric columns
    
    Example Usage:
        >>> from datetime import datetime
        >>> import pandas as pd
        >>> 
        >>> # Create a DailyMetrics object
        >>> dates = pd.date_range('2024-01-01', '2024-01-31', freq='D')
        >>> data = pd.DataFrame({
        ...     'rhr': [60, 62, 58, 61, 59, ...],
        ...     'hrv': [45, 48, 42, 46, 44, ...],
        ...     'steps': [8000, 9500, 7200, 10000, 8500, ...]
        ... }, index=dates)
        >>> 
        >>> metrics = DailyMetrics(data=data)
        >>> 
        >>> # Export to CSV
        >>> metrics.to_csv('output/daily_metrics.csv')
        >>> 
        >>> # Get a specific metric
        >>> rhr_series = metrics.get_metric('rhr')
        >>> print(f"Average RHR: {rhr_series.mean():.1f} bpm")
        >>> 
        >>> # Access the underlying DataFrame
        >>> print(f"Date range: {metrics.data.index.min()} to {metrics.data.index.max()}")
        >>> print(f"Available metrics: {list(metrics.data.columns)}")
        >>> 
        >>> # Calculate statistics
        >>> print(f"Total steps: {metrics.get_metric('steps').sum()}")
        >>> print(f"Average HRV: {metrics.get_metric('hrv').mean():.1f} ms")
    
    Metric Categories:
    
    Core Metrics (from Apple Health):
        - rhr: Resting heart rate (bpm)
        - hrv: Heart rate variability (ms)
        - vo2max: VO2 max estimate (ml/kg/min)
        - wrist_temp_delta: Wrist temperature delta (°C)
        - hr_recovery: Heart rate recovery (bpm)
        - spo2: Blood oxygen saturation (%)
        - resp_rate: Respiratory rate (breaths/min)
        - weight_kg: Body weight (kg)
        - body_fat_pct: Body fat percentage (0-1)
        - lean_mass_kg: Lean body mass (kg)
        - muscle_mass_kg: Muscle mass (kg)
        - water_pct: Body water percentage (0-1)
        - steps: Daily step count
        - active_cal: Active calories burned
        - distance_km: Distance walked/run (km)
        - flights: Flights climbed
        - noise_db: Environmental noise exposure (dB)
        - daylight_min: Daylight exposure (minutes)
        - mindful_min: Mindfulness minutes
    
    Sleep Metrics:
        - sleep_rem_min: REM sleep duration (minutes)
        - sleep_core_min: Core sleep duration (minutes)
        - sleep_deep_min: Deep sleep duration (minutes)
        - sleep_awake_min: Awake time in bed (minutes)
        - sleep_inbed_min: Total time in bed (minutes)
        - sleep_total_min: Total sleep time (minutes)
        - sleep_efficiency: Sleep efficiency percentage
    
    Workout Metrics:
        - workout_load: Daily workout load (active calories)
        - acwr_acute: Acute workload (7-day average)
        - acwr_chronic: Chronic workload (28-day average)
        - acwr: Acute:Chronic Workload Ratio
    
    Running Form Metrics (Apple Watch Ultra 2):
        - run_power_w: Running power (watts)
        - run_cadence_spm: Running cadence (steps/min)
        - run_stride_m: Stride length (meters)
        - run_vert_osc_cm: Vertical oscillation (cm)
        - run_gct_ms: Ground contact time (ms)
        - run_form_score: Composite running form score (0-100)
    
    Walking Quality Metrics:
        - walk_steadiness: Walking steadiness score
        - walk_speed_mps: Walking speed (m/s)
        - walk_asymmetry: Walking asymmetry percentage
        - walk_dbl_support: Double support time percentage
    
    Segmental Body Composition (Withings):
        - seg_muscle_l_arm: Left arm muscle mass (kg)
        - seg_muscle_r_arm: Right arm muscle mass (kg)
        - seg_muscle_trunk: Trunk muscle mass (kg)
        - seg_muscle_l_leg: Left leg muscle mass (kg)
        - seg_muscle_r_leg: Right leg muscle mass (kg)
    
    Rolling Averages:
        Most metrics have a _7d suffix version for 7-day rolling average.
        Examples: rhr_7d, hrv_7d, steps_7d, etc.
    
    Aggregation Rules:
        - Sum Aggregation: steps, active_cal, distance_km, flights, 
          daylight_min, mindful_min
        - Mean Aggregation: rhr, hrv, vo2max, wrist_temp_delta, hr_recovery,
          spo2, resp_rate, weight_kg, body_fat_pct, lean_mass_kg, 
          muscle_mass_kg, water_pct, noise_db, walk_steadiness, walk_speed_mps,
          walk_asymmetry, walk_dbl_support, all running form metrics,
          all segmental body composition metrics
        - Special Aggregation:
          * Sleep metrics: Assigned to the morning after (wake-up date)
          * Workout metrics: Summed by day for load calculations
          * Derived metrics: Computed after aggregation (lean mass, ACWR, 
            running form score)
    """
    
    data: pd.DataFrame
    
    def to_csv(self, path: str | Path) -> None:
        """Export daily metrics to CSV file.
        
        Args:
            path: Output file path for CSV export
        
        The CSV will have dates as the index and one column per metric.
        """
        self.data.to_csv(path)
    
    def get_metric(self, name: str) -> pd.Series:
        """Get a specific metric series by name.
        
        Args:
            name: Metric name (e.g., 'rhr', 'hrv', 'steps')
        
        Returns:
            Series with date index and metric values, or empty Series if metric
            doesn't exist
        """
        return self.data.get(name, pd.Series(dtype=float))
