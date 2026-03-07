"""Analysis engine for fitness progress tracking.

This module provides the Analysis_Engine class and specialized analyzer components
for comprehensive fitness progress analysis. The engine coordinates multiple
analyzers to produce insights about:
- Fitness level trends (VO2 max, RHR, HRV, HR recovery)
- Body composition changes (weight, body fat, lean mass)
- Strength progression (volume, 1RM estimates, progressive overload)
- Metric correlations and relationships
- Training load balance (ACWR)
- Data quality and completeness

The engine accepts DailyMetrics objects and optional Fitbod/workout data,
performing statistical analysis using linear regression, correlation analysis,
and other methods to identify trends and generate actionable insights.
"""

from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging

import pandas as pd
import numpy as np
from scipy import stats
from scipy.stats import linregress, pearsonr

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_schema import (
    TrendInfo,
    FitnessTrendResult,
    BodyCompResult,
    StrengthResult,
    CorrelationResult,
    TrainingLoadResult,
    PeriodComparison,
    DataQualityReport,
    ProgressSummary,
    ExerciseProgression,
    CorrelationPair,
    PeriodStats,
    MetricQuality,
)

logger = logging.getLogger(__name__)


class Analysis_Engine:
    """Main orchestrator for fitness progress analysis.
    
    The Analysis_Engine coordinates specialized analyzer components to perform
    comprehensive fitness progress analysis. It accepts DailyMetrics objects
    and optional Fitbod/workout data, then delegates to specialized analyzers
    for different aspects of the analysis.
    
    Attributes:
        daily_metrics: DailyMetrics object with health data
        fitbod_df: Optional DataFrame with Fitbod exercise records
        workout_df: Optional DataFrame with workout data
        start_date: Analysis period start date
        end_date: Analysis period end date
        analysis_period_days: Number of days in analysis period
    
    Example:
        >>> engine = Analysis_Engine(daily_metrics, fitbod_df=fitbod_data)
        >>> fitness_result = engine.analyze_fitness_trends()
        >>> body_comp_result = engine.analyze_body_composition()
        >>> summary = engine.generate_progress_summary()
    """
    
    def __init__(
        self,
        daily_metrics: DailyMetrics,
        fitbod_df: Optional[pd.DataFrame] = None,
        workout_df: Optional[pd.DataFrame] = None
    ):
        """Initialize the analysis engine.
        
        Args:
            daily_metrics: DailyMetrics object with processed health data
            fitbod_df: Optional DataFrame with Fitbod exercise records
            workout_df: Optional DataFrame with workout data
        
        Raises:
            ValueError: If daily_metrics is None or empty
        """
        if daily_metrics is None or daily_metrics.data.empty:
            raise ValueError("daily_metrics cannot be None or empty")
        
        self.daily_metrics = daily_metrics
        self.fitbod_df = fitbod_df
        self.workout_df = workout_df
        
        # Extract date range from daily metrics
        self.start_date = daily_metrics.data.index.min()
        self.end_date = daily_metrics.data.index.max()
        self.analysis_period_days = (self.end_date - self.start_date).days
        
        logger.info(
            f"Analysis_Engine initialized for period {self.start_date.date()} "
            f"to {self.end_date.date()} ({self.analysis_period_days} days)"
        )
    
    def analyze_fitness_trends(self) -> Optional[FitnessTrendResult]:
        """Analyze cardio fitness metric trends.
        
        Computes composite fitness score and analyzes trends for:
        - VO2 max (if available)
        - Resting heart rate (RHR)
        - Heart rate variability (HRV)
        - HR recovery (if available)
        
        Returns:
            FitnessTrendResult with trend analysis, or None if insufficient data
        
        Raises:
            ValueError: If required metrics (RHR, HRV) are missing
        """
        logger.info("Analyzing fitness trends...")
        
        # Check for required metrics
        required_metrics = ['rhr', 'hrv']
        available_metrics = [m for m in required_metrics if m in self.daily_metrics.data.columns]
        
        if len(available_metrics) < len(required_metrics):
            missing = set(required_metrics) - set(available_metrics)
            logger.warning(f"Missing required fitness metrics: {missing}")
            return None
        
        # Delegate to Trend_Analyzer
        analyzer = Trend_Analyzer(self.daily_metrics.data, self.start_date, self.end_date)
        
        # Analyze individual metrics
        rhr_trend = analyzer.analyze_metric('rhr', 'bpm per month', lower_is_better=True)
        hrv_trend = analyzer.analyze_metric('hrv', 'ms per month', lower_is_better=False)
        
        vo2max_trend = None
        if 'vo2max' in self.daily_metrics.data.columns:
            vo2max_trend = analyzer.analyze_metric('vo2max', 'ml/kg/min per month', lower_is_better=False)
        
        hr_recovery_trend = None
        if 'hr_recovery' in self.daily_metrics.data.columns:
            hr_recovery_trend = analyzer.analyze_metric('hr_recovery', 'bpm per month', lower_is_better=False)
        
        # Compute composite fitness score
        composite_score = self._compute_composite_fitness_score(
            vo2max_trend, rhr_trend, hrv_trend, hr_recovery_trend
        )
        
        # Create composite trend (placeholder - will be implemented in Phase 2)
        composite_trend = TrendInfo(
            metric_name='composite_fitness',
            direction='stable',
            rate_of_change=0.0,
            rate_of_change_unit='score per month',
            percent_change=0.0,
            r_squared=0.0,
            p_value=1.0,
            is_significant=False,
            baseline_value=composite_score,
            current_value=composite_score
        )
        
        # Identify significant improvements (≥5% change)
        significant_improvements = []
        for trend in [vo2max_trend, rhr_trend, hrv_trend, hr_recovery_trend]:
            if trend and abs(trend.percent_change) >= 5.0 and trend.is_significant:
                significant_improvements.append(trend.metric_name)
        
        return FitnessTrendResult(
            composite_score=composite_score,
            composite_trend=composite_trend,
            vo2max_trend=vo2max_trend,
            rhr_trend=rhr_trend,
            hrv_trend=hrv_trend,
            hr_recovery_trend=hr_recovery_trend,
            significant_improvements=significant_improvements
        )
    
    def analyze_body_composition(self) -> Optional[BodyCompResult]:
        """Analyze body composition changes.

        Orchestrates Body_Comp_Analyzer to calculate lean mass trends,
        detect recomposition patterns, and analyze segmental muscle distribution.

        Returns:
            BodyCompResult with body composition analysis, or None if insufficient data
        """
        # Check for required metrics
        required_metrics = ['weight_kg', 'body_fat_pct']
        available_metrics = [m for m in required_metrics if m in self.daily_metrics.data.columns]

        if len(available_metrics) < 2:
            logger.warning(
                f"Insufficient body composition data. Required: {required_metrics}, "
                f"Available: {available_metrics}"
            )
            return None

        # Initialize Body_Comp_Analyzer
        analyzer = Body_Comp_Analyzer(
            self.daily_metrics.data,
            self.start_date,
            self.end_date
        )

        # Calculate lean mass and add to data for trend analysis
        lean_mass = analyzer.calculate_lean_mass()

        if lean_mass.empty:
            logger.warning("Could not calculate lean mass")
            return None

        # Add lean mass to data for trend analysis
        data_with_lean = self.daily_metrics.data.copy()
        data_with_lean['lean_mass_kg'] = lean_mass

        # Create trend analyzer with updated data
        trend_analyzer = Trend_Analyzer(data_with_lean, self.start_date, self.end_date)

        # Analyze trends for body composition metrics
        weight_trend = trend_analyzer.analyze_metric('weight_kg', 'kg per month', lower_is_better=False)
        body_fat_trend = trend_analyzer.analyze_metric('body_fat_pct', '% per month', lower_is_better=True)
        lean_mass_trend = trend_analyzer.analyze_metric('lean_mass_kg', 'kg per month', lower_is_better=False)

        if weight_trend is None or body_fat_trend is None or lean_mass_trend is None:
            logger.warning("Could not analyze body composition trends")
            return None

        # Analyze muscle mass if available
        muscle_mass_trend = None
        if 'muscle_mass_kg' in self.daily_metrics.data.columns:
            muscle_mass_trend = trend_analyzer.analyze_metric(
                'muscle_mass_kg',
                'kg per month',
                lower_is_better=False
            )

        # Detect body recomposition
        is_recomposition = analyzer.detect_recomposition(lean_mass_trend, body_fat_trend)

        # Calculate lean mass ratio
        lean_mass_ratio = analyzer.calculate_lean_mass_ratio()

        # Analyze segmental muscle trends
        segmental_trends = analyzer.analyze_segmental_muscle()

        logger.info(
            f"Body composition analysis complete: "
            f"recomposition={is_recomposition}, lean_ratio={lean_mass_ratio:.2f}"
        )

        return BodyCompResult(
            lean_mass_trend=lean_mass_trend,
            weight_trend=weight_trend,
            body_fat_pct_trend=body_fat_trend,
            muscle_mass_trend=muscle_mass_trend,
            is_recomposition=is_recomposition,
            lean_mass_ratio=lean_mass_ratio,
            segmental_trends=segmental_trends
        )
    
    def analyze_strength_progression(self) -> Optional[StrengthResult]:
        """Analyze strength training progression.
        
        Placeholder for Phase 3 implementation.
        
        Returns:
            StrengthResult with strength progression analysis, or None if no Fitbod data
        """
        logger.info("Strength progression analysis not yet implemented (Phase 3)")
        return None
    
    def analyze_correlations(self) -> Optional[CorrelationResult]:
        """Discover metric correlations.
        
        Placeholder for Phase 3 implementation.
        
        Returns:
            CorrelationResult with correlation analysis, or None if insufficient data
        """
        logger.info("Correlation analysis not yet implemented (Phase 3)")
        return None
    
    def analyze_training_load(self) -> Optional[TrainingLoadResult]:
        """Analyze training load balance.
        
        Placeholder for Phase 3 implementation.
        
        Returns:
            TrainingLoadResult with ACWR analysis, or None if no workout data
        """
        logger.info("Training load analysis not yet implemented (Phase 3)")
        return None
    
    def generate_progress_summary(self) -> Optional[ProgressSummary]:
        """Generate comprehensive progress summary.
        
        Placeholder for Phase 3 implementation.
        
        Returns:
            ProgressSummary with overall progress assessment
        """
        logger.info("Progress summary generation not yet implemented (Phase 3)")
        return None
    
    def compare_time_periods(self, period_length: str = 'quarter') -> Optional[PeriodComparison]:
        """Compare metrics across time periods.
        
        Placeholder for Phase 3 implementation.
        
        Args:
            period_length: Length of periods ('month' or 'quarter')
        
        Returns:
            PeriodComparison with time period analysis
        """
        logger.info("Time period comparison not yet implemented (Phase 3)")
        return None
    
    def validate_data_quality(self) -> DataQualityReport:
        """Assess data completeness and quality.
        
        Placeholder for Phase 3 implementation.
        
        Returns:
            DataQualityReport with quality assessment
        """
        logger.info("Data quality validation not yet implemented (Phase 3)")
        
        # Return minimal report for now
        return DataQualityReport(
            metric_quality=[],
            overall_completeness=0.0,
            insufficient_metrics=[],
            gaps_over_7_days=[],
            recommendations=[]
        )
    
    def export_to_csv(self, output_path: Path) -> None:
        """Export detailed analysis to CSV.
        
        Placeholder for Phase 3 implementation.
        
        Args:
            output_path: Path where CSV file should be saved
        """
        logger.info(f"CSV export not yet implemented (Phase 3): {output_path}")
    
    def _compute_composite_fitness_score(
        self,
        vo2max_trend: Optional[TrendInfo],
        rhr_trend: TrendInfo,
        hrv_trend: TrendInfo,
        hr_recovery_trend: Optional[TrendInfo]
    ) -> float:
        """Compute composite fitness score from individual metrics.
        
        Placeholder implementation - returns simple average for now.
        Full implementation in Phase 2 will use weighted scoring.
        
        Args:
            vo2max_trend: VO2 max trend (optional)
            rhr_trend: RHR trend (required)
            hrv_trend: HRV trend (required)
            hr_recovery_trend: HR recovery trend (optional)
        
        Returns:
            Composite fitness score (0-100)
        """
        # Placeholder: return 50.0 for now
        # Phase 2 will implement proper weighted scoring
        return 50.0


class Trend_Analyzer:
    """Specialized analyzer for statistical trend detection.
    
    Uses linear regression to identify improving, declining, or stable trends
    in time series data. Computes rate of change, statistical significance,
    and baseline comparisons.
    
    Attributes:
        data: DataFrame with time series data
        start_date: Analysis period start
        end_date: Analysis period end
    """
    
    def __init__(self, data: pd.DataFrame, start_date: pd.Timestamp, end_date: pd.Timestamp):
        """Initialize the trend analyzer.
        
        Args:
            data: DataFrame with time series data (DatetimeIndex)
            start_date: Analysis period start date
            end_date: Analysis period end date
        """
        self.data = data
        self.start_date = start_date
        self.end_date = end_date
    
    def analyze_metric(
        self,
        metric_name: str,
        rate_unit: str,
        lower_is_better: bool = False
    ) -> Optional[TrendInfo]:
        """Analyze trend for a single metric.
        
        Args:
            metric_name: Name of metric column in data
            rate_unit: Unit description for rate of change
            lower_is_better: If True, decreasing values are 'improving'
        
        Returns:
            TrendInfo with trend analysis, or None if insufficient data
        """
        if metric_name not in self.data.columns:
            logger.warning(f"Metric '{metric_name}' not found in data")
            return None
        
        series = self.data[metric_name].dropna()
        
        if len(series) < 10:
            logger.warning(f"Insufficient data for '{metric_name}': {len(series)} points")
            return None
        
        # Convert dates to numeric (days since start)
        x = (series.index - self.start_date).days.values
        y = series.values
        
        # Perform linear regression
        slope, intercept, r_value, p_value, std_err = linregress(x, y)
        r_squared = r_value ** 2
        
        # Calculate rate of change per month
        rate_of_change = slope * 30.44  # Average days per month
        
        # Determine trend direction
        if p_value < 0.05:
            if lower_is_better:
                direction = 'improving' if slope < 0 else 'declining'
            else:
                direction = 'improving' if slope > 0 else 'declining'
        else:
            direction = 'stable'
        
        # Calculate baseline and current values
        baseline_series = series[series.index <= self.start_date + timedelta(days=30)]
        current_series = series[series.index >= self.end_date - timedelta(days=30)]
        
        baseline_value = baseline_series.mean() if len(baseline_series) > 0 else series.iloc[0]
        current_value = current_series.mean() if len(current_series) > 0 else series.iloc[-1]
        
        # Calculate percentage change
        if baseline_value != 0:
            percent_change = ((current_value - baseline_value) / baseline_value) * 100
        else:
            percent_change = 0.0
        
        return TrendInfo(
            metric_name=metric_name,
            direction=direction,
            rate_of_change=rate_of_change,
            rate_of_change_unit=rate_unit,
            percent_change=percent_change,
            r_squared=r_squared,
            p_value=p_value,
            is_significant=(p_value < 0.05),
            baseline_value=baseline_value,
            current_value=current_value
        )


# Placeholder classes for Phase 2 and Phase 3
class Body_Comp_Analyzer:
    """Specialized analyzer for body composition analysis.

    Analyzes body composition changes including lean mass calculation,
    body recomposition detection, and segmental muscle analysis.

    Attributes:
        data: DataFrame with body composition time series data
        start_date: Analysis period start
        end_date: Analysis period end
        trend_analyzer: Trend_Analyzer instance for trend detection
    """

    def __init__(self, data: pd.DataFrame, start_date: pd.Timestamp, end_date: pd.Timestamp):
        """Initialize the body composition analyzer.

        Args:
            data: DataFrame with body composition data (DatetimeIndex)
            start_date: Analysis period start date
            end_date: Analysis period end date
        """
        self.data = data
        self.start_date = start_date
        self.end_date = end_date
        self.trend_analyzer = Trend_Analyzer(data, start_date, end_date)

    def calculate_lean_mass(self) -> pd.Series:
        """Calculate lean mass from weight and body fat percentage.

        Formula: lean_mass = weight_kg × (1 - body_fat_pct)
        Applies 7-day rolling average for smoothing.

        Returns:
            Series with lean mass values (kg), or empty Series if insufficient data
        """
        if 'weight_kg' not in self.data.columns or 'body_fat_pct' not in self.data.columns:
            logger.warning("Missing weight_kg or body_fat_pct for lean mass calculation")
            return pd.Series(dtype=float)

        weight = self.data['weight_kg'].dropna()
        body_fat = self.data['body_fat_pct'].dropna()

        # Align the two series by index
        aligned = pd.DataFrame({'weight': weight, 'body_fat': body_fat}).dropna()

        if aligned.empty:
            logger.warning("No overlapping weight and body fat data")
            return pd.Series(dtype=float)

        # Calculate lean mass
        lean_mass = aligned['weight'] * (1 - aligned['body_fat'])

        # Apply 7-day rolling average for smoothing
        lean_mass_smoothed = lean_mass.rolling(window=7, min_periods=1, center=True).mean()

        return lean_mass_smoothed

    def detect_recomposition(
        self,
        lean_mass_trend: TrendInfo,
        body_fat_trend: TrendInfo
    ) -> bool:
        """Detect optimal body recomposition pattern.

        Body recomposition occurs when lean mass is increasing while
        body fat percentage is declining or stable.

        Note: For body_fat_pct analyzed with lower_is_better=True,
        'improving' means the value is decreasing (which is good).

        Args:
            lean_mass_trend: Trend info for lean mass
            body_fat_trend: Trend info for body fat percentage

        Returns:
            True if optimal recomposition pattern detected
        """
        lean_improving = lean_mass_trend.direction == 'improving'

        # For body fat with lower_is_better=True:
        # - 'improving' means decreasing (good)
        # - 'stable' means no significant change
        # - 'declining' would mean increasing (bad)
        # So we want 'improving' or 'stable'
        body_fat_good = body_fat_trend.direction in ['improving', 'stable']

        return lean_improving and body_fat_good

    def calculate_lean_mass_ratio(self) -> float:
        """Calculate ratio of lean mass gain to total weight gain.

        Formula: (lean_mass_end - lean_mass_start) / (weight_end - weight_start)
        Handles zero weight change edge case.

        Returns:
            Lean mass ratio, or 0.0 if weight change is zero or data insufficient
        """
        if 'weight_kg' not in self.data.columns:
            logger.warning("Missing weight_kg for lean mass ratio calculation")
            return 0.0

        lean_mass = self.calculate_lean_mass()

        if lean_mass.empty or len(lean_mass) < 2:
            logger.warning("Insufficient lean mass data for ratio calculation")
            return 0.0

        weight = self.data['weight_kg'].dropna()

        if weight.empty or len(weight) < 2:
            logger.warning("Insufficient weight data for ratio calculation")
            return 0.0

        # Get start and end values (first and last 30 days averages)
        lean_start = lean_mass[lean_mass.index <= self.start_date + timedelta(days=30)].mean()
        lean_end = lean_mass[lean_mass.index >= self.end_date - timedelta(days=30)].mean()

        weight_start = weight[weight.index <= self.start_date + timedelta(days=30)].mean()
        weight_end = weight[weight.index >= self.end_date - timedelta(days=30)].mean()

        # Handle edge case: zero weight change
        weight_change = weight_end - weight_start
        if abs(weight_change) < 0.01:  # Essentially zero
            logger.info("Weight change is negligible, lean mass ratio set to 0.0")
            return 0.0

        lean_change = lean_end - lean_start
        ratio = lean_change / weight_change

        return ratio

    def analyze_segmental_muscle(self) -> Optional[Dict[str, TrendInfo]]:
        """Analyze segmental muscle mass trends.

        Extracts segmental muscle mass data (seg_muscle_*) and calculates
        trends for each body segment.

        Returns:
            Dictionary mapping segment names to TrendInfo, or None if no segmental data
        """
        # Identify segmental muscle columns
        seg_columns = [col for col in self.data.columns if col.startswith('seg_muscle_')]

        if not seg_columns:
            logger.info("No segmental muscle data available")
            return None

        segmental_trends = {}

        for col in seg_columns:
            # Extract segment name (e.g., 'seg_muscle_l_arm' -> 'l_arm')
            segment_name = col.replace('seg_muscle_', '')

            # Analyze trend for this segment
            trend = self.trend_analyzer.analyze_metric(
                metric_name=col,
                rate_unit='kg per month',
                lower_is_better=False
            )

            if trend is not None:
                segmental_trends[segment_name] = trend

        return segmental_trends if segmental_trends else None


class Strength_Analyzer:
    """Specialized analyzer for strength progression analysis.
    
    To be implemented in Phase 3.
    """
    pass


class Correlation_Analyzer:
    """Specialized analyzer for correlation discovery.
    
    To be implemented in Phase 3.
    """
    pass


class Training_Load_Analyzer:
    """Specialized analyzer for training load analysis.
    
    To be implemented in Phase 3.
    """
    pass
