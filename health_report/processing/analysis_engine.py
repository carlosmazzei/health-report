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

from typing import Optional, Dict, List, Tuple, Any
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

            Orchestrates Strength_Analyzer to calculate training volume trends,
            identify progressive overload, estimate 1RM, and analyze muscle group progression.

            Returns:
                StrengthResult with strength progression analysis, or None if no Fitbod data
            """
            # Check if Fitbod data is available
            if self.fitbod_df is None or self.fitbod_df.empty:
                logger.warning("No Fitbod data available for strength progression analysis")
                return None

            # Validate required columns
            required_columns = ['exercise', 'date', 'reps', 'weight']
            missing_columns = [col for col in required_columns if col not in self.fitbod_df.columns]

            if missing_columns:
                logger.warning(
                    f"Fitbod data missing required columns: {missing_columns}. "
                    f"Cannot perform strength analysis."
                )
                return None

            # Initialize Strength_Analyzer
            analyzer = Strength_Analyzer(
                self.fitbod_df,
                self.start_date,
                self.end_date
            )

            # Get top 5 exercises by training frequency
            top_exercise_names = analyzer.get_top_exercises_by_frequency(top_n=5)

            if not top_exercise_names:
                logger.warning("No exercises found in Fitbod data")
                return None

            logger.info(f"Analyzing top {len(top_exercise_names)} exercises: {top_exercise_names}")

            # Analyze progression for each top exercise
            top_exercises = []

            for exercise_name in top_exercise_names:
                # Calculate volume time series
                volume_series = analyzer.calculate_training_volume(exercise_name)

                if volume_series.empty or len(volume_series) < 10:
                    logger.debug(
                        f"Insufficient data for exercise {exercise_name} "
                        f"({len(volume_series)} data points), skipping"
                    )
                    continue

                # Create DataFrame for trend analysis
                volume_df = pd.DataFrame({'volume': volume_series})

                # Analyze volume trend
                trend_analyzer = Trend_Analyzer(
                    data=volume_df,
                    start_date=self.start_date,
                    end_date=self.end_date
                )

                volume_trend = trend_analyzer.analyze_metric(
                    metric_name='volume',
                    rate_unit='kg per month',
                    lower_is_better=False
                )

                if volume_trend is None:
                    logger.debug(f"Could not analyze trend for {exercise_name}, skipping")
                    continue

                # Estimate 1RM at start and current periods
                # Get exercise data for 1RM estimation
                exercise_data = self.fitbod_df[self.fitbod_df['exercise'] == exercise_name].copy()

                # Ensure date column is datetime
                if not pd.api.types.is_datetime64_any_dtype(exercise_data['date']):
                    exercise_data['date'] = pd.to_datetime(exercise_data['date'])

                # Get first 30 days for baseline 1RM
                baseline_end = self.start_date + pd.Timedelta(days=30)
                baseline_data = exercise_data[
                    (exercise_data['date'] >= self.start_date) &
                    (exercise_data['date'] <= baseline_end)
                ].copy()

                # Get last 30 days for current 1RM
                current_start = self.end_date - pd.Timedelta(days=30)
                current_data = exercise_data[
                    (exercise_data['date'] >= current_start) &
                    (exercise_data['date'] <= self.end_date)
                ].copy()

                # Calculate 1RM estimates
                estimated_1rm_start = 0.0
                estimated_1rm_current = 0.0

                if not baseline_data.empty:
                    # Find the heaviest set in baseline period
                    baseline_data['estimated_1rm'] = baseline_data.apply(
                        lambda row: analyzer.estimate_1rm(row['weight'], row['reps']),
                        axis=1
                    )
                    estimated_1rm_start = baseline_data['estimated_1rm'].max()

                if not current_data.empty:
                    # Find the heaviest set in current period
                    current_data['estimated_1rm'] = current_data.apply(
                        lambda row: analyzer.estimate_1rm(row['weight'], row['reps']),
                        axis=1
                    )
                    estimated_1rm_current = current_data['estimated_1rm'].max()

                # Detect progressive overload
                has_progressive_overload = analyzer.detect_progressive_overload(exercise_name)

                # Create ExerciseProgression object
                exercise_progression = ExerciseProgression(
                    exercise_name=exercise_name,
                    volume_trend=volume_trend,
                    estimated_1rm_start=estimated_1rm_start,
                    estimated_1rm_current=estimated_1rm_current,
                    has_progressive_overload=has_progressive_overload,
                    volume_increase_pct=volume_trend.percent_change
                )

                top_exercises.append(exercise_progression)

            if not top_exercises:
                logger.warning("No exercises had sufficient data for analysis")
                return None

            # Analyze muscle group progression
            muscle_group_analysis = analyzer.analyze_muscle_group_progression()

            muscle_group_volumes = muscle_group_analysis['muscle_group_trends']
            strongest_progression = muscle_group_analysis['strongest_progression']
            needs_attention = muscle_group_analysis['needs_attention']

            # Handle case where no muscle group shows improvement
            if strongest_progression is None:
                strongest_progression = "None"

            logger.info(
                f"Strength progression analysis complete: "
                f"{len(top_exercises)} exercises analyzed, "
                f"{len(muscle_group_volumes)} muscle groups tracked, "
                f"strongest: {strongest_progression}"
            )

            return StrengthResult(
                top_exercises=top_exercises,
                muscle_group_volumes=muscle_group_volumes,
                strongest_progression=strongest_progression,
                needs_attention=needs_attention
            )
    
    def analyze_correlations(self) -> Optional[CorrelationResult]:
        """Discover metric correlations.
        
        Computes Pearson correlation coefficients between all available metrics,
        identifies statistically significant relationships (p < 0.05), and
        generates actionable insights.
        
        Returns:
            CorrelationResult with correlation analysis, or None if insufficient data
        """
        logger.info("Starting correlation analysis")
        
        # Need at least 30 data points for meaningful correlation analysis
        if len(self.daily_metrics.data) < 30:
            logger.warning("Insufficient data for correlation analysis (need ≥30 days)")
            return None
        
        # Initialize analyzer
        analyzer = Correlation_Analyzer(self.daily_metrics.data)
        
        # Compute correlation matrix
        corr_matrix = analyzer.compute_correlations()
        
        if corr_matrix.empty:
            logger.warning("Could not compute correlations (insufficient metrics)")
            return None
        
        # Compute p-values
        p_values = analyzer.compute_p_values()
        
        # Identify significant correlations
        significant_correlations = []
        metrics = corr_matrix.index.tolist()
        
        for i, metric1 in enumerate(metrics):
            for j in range(i + 1, len(metrics)):  # Only upper triangle to avoid duplicates
                metric2 = metrics[j]
                correlation = corr_matrix.loc[metric1, metric2]
                p_value = p_values.loc[metric1, metric2]
                is_significant = p_value < 0.05
                
                # Classify correlation strength
                abs_corr = abs(correlation)
                if abs_corr > 0.7:
                    strength = 'strong'
                elif abs_corr > 0.4:
                    strength = 'moderate'
                else:
                    strength = 'weak'
                
                # Only include significant correlations
                if is_significant:
                    pair = CorrelationPair(
                        metric1=metric1,
                        metric2=metric2,
                        correlation=correlation,
                        p_value=p_value,
                        is_significant=is_significant,
                        strength=strength
                    )
                    significant_correlations.append(pair)
        
        # Identify top fitness factors (metrics correlated with fitness indicators)
        top_fitness_factors = self._identify_top_fitness_factors(
            corr_matrix, p_values, significant_correlations
        )
        
        # Generate insights
        insights = self._generate_correlation_insights(significant_correlations)
        
        logger.info(f"Found {len(significant_correlations)} significant correlations")
        
        return CorrelationResult(
            correlation_matrix=corr_matrix,
            significant_correlations=significant_correlations,
            top_fitness_factors=top_fitness_factors,
            insights=insights
        )
    
    def _identify_top_fitness_factors(
        self,
        corr_matrix: pd.DataFrame,
        p_values: pd.DataFrame,
        significant_correlations: List[CorrelationPair]
    ) -> List[CorrelationPair]:
        """Identify top 3 factors correlated with fitness level.
        
        Looks for correlations with key fitness indicators (VO2 max, RHR, HRV).
        
        Args:
            corr_matrix: Correlation matrix
            p_values: P-value matrix
            significant_correlations: List of significant correlation pairs
        
        Returns:
            List of top 3 CorrelationPair objects (or fewer if less available)
        """
        # Define fitness indicators
        fitness_indicators = ['vo2max', 'rhr', 'hrv', 'hr_recovery']
        
        # Find correlations with fitness indicators
        fitness_correlations = []
        
        for pair in significant_correlations:
            # Check if either metric is a fitness indicator
            if pair.metric1 in fitness_indicators or pair.metric2 in fitness_indicators:
                # Determine which is the fitness indicator and which is the factor
                if pair.metric1 in fitness_indicators:
                    fitness_metric = pair.metric1
                    factor_metric = pair.metric2
                else:
                    fitness_metric = pair.metric2
                    factor_metric = pair.metric1
                
                # Skip if both are fitness indicators (we want external factors)
                if factor_metric not in fitness_indicators:
                    fitness_correlations.append(pair)
        
        # Sort by absolute correlation strength
        fitness_correlations.sort(key=lambda p: abs(p.correlation), reverse=True)
        
        # Return top 3
        return fitness_correlations[:3]
    
    def _generate_correlation_insights(
        self,
        significant_correlations: List[CorrelationPair]
    ) -> List[str]:
        """Generate actionable insights from correlation patterns.
        
        Analyzes correlation patterns to generate specific, data-driven insights about:
        - Sleep-recovery relationships (Requirements 4.5, 4.6)
        - Training volume and fitness improvements
        - Body composition and training patterns
        
        Args:
            significant_correlations: List of significant correlation pairs
        
        Returns:
            List of actionable insight strings
        """
        insights = []
        
        # Track which patterns we've already generated insights for to avoid duplicates
        patterns_found = set()
        
        # Look for specific patterns
        for pair in significant_correlations:
            metric1, metric2 = pair.metric1, pair.metric2
            corr = pair.correlation
            strength = pair.strength
            
            # Sleep duration and recovery metrics (HRV, RHR)
            if self._is_sleep_recovery_correlation(metric1, metric2):
                if 'sleep-recovery' not in patterns_found:
                    insight = self._generate_sleep_recovery_insight(
                        metric1, metric2, corr, strength
                    )
                    if insight:
                        insights.append(insight)
                        patterns_found.add('sleep-recovery')
            
            # Sleep efficiency and recovery metrics
            if self._is_sleep_efficiency_correlation(metric1, metric2):
                if 'sleep-efficiency' not in patterns_found:
                    insight = self._generate_sleep_efficiency_insight(
                        metric1, metric2, corr, strength
                    )
                    if insight:
                        insights.append(insight)
                        patterns_found.add('sleep-efficiency')
            
            # Training volume and VO2 max
            if self._is_training_fitness_correlation(metric1, metric2):
                if 'training-fitness' not in patterns_found:
                    insight = self._generate_training_fitness_insight(
                        metric1, metric2, corr, strength
                    )
                    if insight:
                        insights.append(insight)
                        patterns_found.add('training-fitness')
            
            # Body composition and training
            if self._is_body_comp_training_correlation(metric1, metric2):
                if 'body-comp-training' not in patterns_found:
                    insight = self._generate_body_comp_insight(
                        metric1, metric2, corr, strength
                    )
                    if insight:
                        insights.append(insight)
                        patterns_found.add('body-comp-training')
            
            # RHR and training load (overtraining indicator)
            if self._is_rhr_training_correlation(metric1, metric2):
                if 'rhr-training' not in patterns_found:
                    insight = self._generate_rhr_training_insight(
                        metric1, metric2, corr, strength
                    )
                    if insight:
                        insights.append(insight)
                        patterns_found.add('rhr-training')
        
        # If no specific insights, provide general summary
        if not insights and significant_correlations:
            strong_correlations = [p for p in significant_correlations if p.strength == 'strong']
            if strong_correlations:
                insights.append(
                    f"Found {len(strong_correlations)} strong correlations between metrics. "
                    f"These relationships can help optimize your training and recovery strategies."
                )
        
        return insights
    
    def _is_sleep_recovery_correlation(self, metric1: str, metric2: str) -> bool:
        """Check if correlation is between sleep duration and recovery metrics."""
        sleep_metrics = ['sleep_total_min', 'sleep_total_hr']
        recovery_metrics = ['hrv', 'rhr', 'wrist_temp_delta']
        
        return ((metric1 in sleep_metrics and metric2 in recovery_metrics) or
                (metric2 in sleep_metrics and metric1 in recovery_metrics))
    
    def _is_sleep_efficiency_correlation(self, metric1: str, metric2: str) -> bool:
        """Check if correlation is between sleep efficiency and recovery metrics."""
        sleep_efficiency_metrics = ['sleep_efficiency']
        recovery_metrics = ['hrv', 'rhr', 'wrist_temp_delta', 'hr_recovery']
        
        return ((metric1 in sleep_efficiency_metrics and metric2 in recovery_metrics) or
                (metric2 in sleep_efficiency_metrics and metric1 in recovery_metrics))
    
    def _is_training_fitness_correlation(self, metric1: str, metric2: str) -> bool:
        """Check if correlation is between training volume and fitness metrics."""
        training_metrics = ['workout_load', 'active_cal', 'steps']
        fitness_metrics = ['vo2max', 'hr_recovery']
        
        return ((metric1 in training_metrics and metric2 in fitness_metrics) or
                (metric2 in training_metrics and metric1 in fitness_metrics))
    
    def _is_body_comp_training_correlation(self, metric1: str, metric2: str) -> bool:
        """Check if correlation is between body composition and training."""
        body_comp_metrics = ['lean_mass_kg', 'muscle_mass_kg', 'body_fat_pct']
        training_metrics = ['workout_load', 'active_cal']
        
        return ((metric1 in body_comp_metrics and metric2 in training_metrics) or
                (metric2 in body_comp_metrics and metric1 in training_metrics))
    
    def _is_rhr_training_correlation(self, metric1: str, metric2: str) -> bool:
        """Check if correlation is between RHR and training load."""
        return (('rhr' in [metric1, metric2]) and 
                ('workout_load' in [metric1, metric2] or 'active_cal' in [metric1, metric2]))
    
    def _generate_sleep_recovery_insight(
        self, metric1: str, metric2: str, corr: float, strength: str
    ) -> Optional[str]:
        """Generate insight for sleep duration and recovery correlation."""
        # Determine which is sleep and which is recovery
        sleep_metric = metric1 if 'sleep' in metric1 else metric2
        recovery_metric = metric1 if 'sleep' not in metric1 else metric2
        
        # Get actual data to provide specific recommendations
        if sleep_metric in self.daily_metrics.data.columns:
            sleep_data = self.daily_metrics.data[sleep_metric].dropna()
            
            if len(sleep_data) > 0:
                # Convert to hours if in minutes
                if 'min' in sleep_metric:
                    sleep_hours = sleep_data / 60
                else:
                    sleep_hours = sleep_data
                
                median_sleep = sleep_hours.median()
                
                # Determine recovery metric name for display
                recovery_name = self._get_metric_display_name(recovery_metric)
                
                if corr > 0:
                    # Positive correlation: more sleep = better recovery
                    if median_sleep < 7:
                        return (
                            f"Your {recovery_name} shows a {strength} positive correlation with sleep duration "
                            f"(median: {median_sleep:.1f} hours). Increasing sleep toward 7-9 hours may enhance recovery."
                        )
                    else:
                        return (
                            f"Your {recovery_name} improvements correlate strongly with consistent sleep duration "
                            f"above 7 hours. Maintaining this sleep pattern supports optimal recovery."
                        )
                else:
                    # Negative correlation (e.g., RHR decreases with more sleep)
                    if recovery_metric == 'rhr':
                        return (
                            f"Your resting heart rate shows a {strength} negative correlation with sleep duration, "
                            f"indicating better recovery with adequate sleep. Aim for 7-9 hours consistently."
                        )
        
        return None
    
    def _generate_sleep_efficiency_insight(
        self, metric1: str, metric2: str, corr: float, strength: str
    ) -> Optional[str]:
        """Generate insight for sleep efficiency and recovery correlation (Requirement 4.6)."""
        recovery_metric = metric1 if metric1 != 'sleep_efficiency' else metric2
        recovery_name = self._get_metric_display_name(recovery_metric)
        
        # Get sleep efficiency data
        if 'sleep_efficiency' in self.daily_metrics.data.columns:
            sleep_eff = self.daily_metrics.data['sleep_efficiency'].dropna()
            
            if len(sleep_eff) > 0:
                median_eff = sleep_eff.median()
                
                if corr > 0:
                    return (
                        f"Sleep quality strongly influences next-day performance: your {recovery_name} shows a "
                        f"{strength} correlation with sleep efficiency (median: {median_eff:.0f}%). "
                        f"Prioritizing sleep hygiene may improve recovery and performance."
                    )
                elif recovery_metric == 'rhr':
                    return (
                        f"Better sleep quality correlates with lower resting heart rate, indicating improved recovery. "
                        f"Your sleep efficiency (median: {median_eff:.0f}%) impacts next-day readiness."
                    )
        
        return None
    
    def _generate_training_fitness_insight(
        self, metric1: str, metric2: str, corr: float, strength: str
    ) -> Optional[str]:
        """Generate insight for training volume and fitness correlation."""
        training_metric = metric1 if metric1 in ['workout_load', 'active_cal', 'steps'] else metric2
        fitness_metric = metric1 if metric1 in ['vo2max', 'hr_recovery'] else metric2
        
        training_name = self._get_metric_display_name(training_metric)
        fitness_name = self._get_metric_display_name(fitness_metric)
        
        if corr > 0:
            return (
                f"Your {fitness_name} improvements show a {strength} correlation with {training_name}. "
                f"Consistent training load appears beneficial for cardio fitness gains."
            )
        
        return None
    
    def _generate_body_comp_insight(
        self, metric1: str, metric2: str, corr: float, strength: str
    ) -> Optional[str]:
        """Generate insight for body composition and training correlation."""
        body_metric = metric1 if metric1 in ['lean_mass_kg', 'muscle_mass_kg', 'body_fat_pct'] else metric2
        training_metric = metric1 if metric1 in ['workout_load', 'active_cal'] else metric2
        
        body_name = self._get_metric_display_name(body_metric)
        
        if body_metric == 'body_fat_pct':
            if corr < 0:
                return (
                    f"Body fat percentage shows a {strength} negative correlation with training volume, "
                    f"indicating your training is effectively supporting fat loss."
                )
        else:
            if corr > 0:
                return (
                    f"{body_name} gains show a {strength} correlation with training volume. "
                    f"Your strength training is effectively supporting muscle growth."
                )
        
        return None
    
    def _generate_rhr_training_insight(
        self, metric1: str, metric2: str, corr: float, strength: str
    ) -> Optional[str]:
        """Generate insight for RHR and training load correlation."""
        if corr > 0:
            # Positive correlation: RHR increases with training load (potential overtraining)
            return (
                f"Resting heart rate shows a {strength} positive correlation with training load. "
                f"Monitor for signs of overtraining and ensure adequate recovery between intense sessions."
            )
        
        return None
    
    def _get_metric_display_name(self, metric: str) -> str:
        """Convert metric name to display-friendly name."""
        display_names = {
            'hrv': 'HRV',
            'rhr': 'resting heart rate',
            'vo2max': 'VO2 max',
            'hr_recovery': 'heart rate recovery',
            'workout_load': 'training volume',
            'active_cal': 'active calories',
            'lean_mass_kg': 'lean mass',
            'muscle_mass_kg': 'muscle mass',
            'body_fat_pct': 'body fat percentage',
            'wrist_temp_delta': 'wrist temperature',
            'sleep_efficiency': 'sleep efficiency',
            'sleep_total_min': 'sleep duration',
            'sleep_total_hr': 'sleep duration',
            'steps': 'daily steps'
        }
        return display_names.get(metric, metric.replace('_', ' '))
    
    def analyze_training_load(self) -> Optional[TrainingLoadResult]:
        """Analyze training load balance.

        Computes ACWR, identifies training zones, and assesses recovery patterns.

        Returns:
            TrainingLoadResult with ACWR analysis, or None if no workout data
        """
        logger.info("Analyzing training load...")

        # Check if workout_load data is available
        if 'workout_load' not in self.daily_metrics.data.columns:
            logger.warning("workout_load column not found - skipping training load analysis")
            return None

        # Check if there's sufficient workout data
        workout_load = self.daily_metrics.data['workout_load']
        non_zero_workouts = workout_load[workout_load > 0]

        if len(non_zero_workouts) < 7:
            logger.warning("Insufficient workout data for ACWR calculation (need at least 7 workouts)")
            return None

        # Delegate to Training_Load_Analyzer
        analyzer = Training_Load_Analyzer(
            self.daily_metrics.data,
            self.workout_df,
            self.start_date,
            self.end_date
        )

        # Calculate ACWR
        acwr_series = analyzer.calculate_acwr()

        if acwr_series.empty or acwr_series.isna().all():
            logger.warning("Failed to calculate ACWR - insufficient data")
            return None

        # Count days in each zone
        zone_counts = analyzer.count_zone_days(acwr_series)

        # Calculate average recovery time
        avg_recovery_time = analyzer.calculate_recovery_time()

        # Calculate load balance rating
        load_balance_rating = analyzer.calculate_load_balance_rating(zone_counts)

        return TrainingLoadResult(
            acwr_series=acwr_series,
            optimal_days=zone_counts['optimal'],
            undertraining_days=zone_counts['undertraining'],
            injury_risk_days=zone_counts['injury_risk'],
            avg_recovery_time=avg_recovery_time,
            load_balance_rating=load_balance_rating
        )
    
    def generate_progress_summary(self) -> Optional[ProgressSummary]:
        """Generate comprehensive progress summary.

        Aggregates all analysis results to create an executive summary with:
        - Overall progress score (weighted: fitness 40%, body comp 30%, strength 30%)
        - Progress ratings for each category
        - Most improved and needs attention metrics
        - Month-over-month comparisons for last 3 months
        - 3-5 data-driven recommendations

        Returns:
            ProgressSummary with overall progress assessment, or None if insufficient data
        """
        logger.info("Generating progress summary...")

        # Run all analyses
        fitness_result = self.analyze_fitness_trends()
        body_comp_result = self.analyze_body_composition()
        strength_result = self.analyze_strength_progression()
        data_quality = self.validate_data_quality()

        # Check if we have at least fitness data (minimum requirement)
        if fitness_result is None:
            logger.warning("Cannot generate progress summary without fitness data")
            return None

        # Calculate category scores and ratings
        fitness_score, fitness_rating = self._calculate_fitness_score_and_rating(fitness_result)
        body_comp_score, body_comp_rating = self._calculate_body_comp_score_and_rating(body_comp_result)
        strength_score, strength_rating = self._calculate_strength_score_and_rating(strength_result)

        # Calculate overall score (weighted average)
        overall_score = (fitness_score * 0.4 + body_comp_score * 0.3 + strength_score * 0.3)

        # Ensure score is in valid range [0, 100]
        overall_score = max(0.0, min(100.0, overall_score))

        # Identify most improved and needs attention metrics
        most_improved, needs_attention = self._identify_key_metrics(
            fitness_result, body_comp_result, strength_result
        )

        # Generate month-over-month comparisons for last 3 months
        month_over_month = self._generate_month_over_month_comparisons()

        # Generate recommendations
        recommendations = self._generate_recommendations(
            fitness_result, body_comp_result, strength_result, data_quality
        )

        logger.info(
            f"Progress summary complete: overall_score={overall_score:.1f}, "
            f"fitness={fitness_rating}, body_comp={body_comp_rating}, strength={strength_rating}"
        )

        return ProgressSummary(
            overall_score=overall_score,
            fitness_rating=fitness_rating,
            body_comp_rating=body_comp_rating,
            strength_rating=strength_rating,
            most_improved_metric=most_improved,
            needs_attention_metric=needs_attention,
            month_over_month=month_over_month,
            recommendations=recommendations
        )

    def _calculate_fitness_score_and_rating(
        self, fitness_result: Optional[FitnessTrendResult]
    ) -> tuple[float, str]:
        """Calculate fitness score (0-100) and rating.

        Args:
            fitness_result: Fitness trend analysis result

        Returns:
            Tuple of (score, rating)
        """
        if fitness_result is None:
            return 0.0, 'insufficient_data'

        # Count improving metrics with significant changes
        improving_metrics = []
        significant_improving = []

        for trend in [fitness_result.vo2max_trend, fitness_result.rhr_trend, 
                     fitness_result.hrv_trend, fitness_result.hr_recovery_trend]:
            if trend is None:
                continue

            # For RHR, lower is better, so 'improving' means negative change
            if trend.metric_name == 'rhr':
                if trend.direction == 'improving' or trend.percent_change < 0:
                    improving_metrics.append(trend)
                    if abs(trend.percent_change) >= 5.0:
                        significant_improving.append(trend)
            else:
                # For other metrics, higher is better
                if trend.direction == 'improving' or trend.percent_change > 0:
                    improving_metrics.append(trend)
                    if abs(trend.percent_change) >= 5.0:
                        significant_improving.append(trend)

        # Calculate score based on number and magnitude of improvements
        num_improving = len(improving_metrics)
        num_significant = len(significant_improving)

        # Base score on composite fitness score
        base_score = fitness_result.composite_score

        # Adjust based on improvements
        if num_significant >= 3:
            score = min(100.0, base_score + 20)
            rating = 'excellent'
        elif num_significant >= 2:
            score = min(100.0, base_score + 15)
            rating = 'good'
        elif num_improving >= 2:
            score = min(100.0, base_score + 10)
            rating = 'good'
        elif num_improving >= 1:
            score = base_score + 5
            rating = 'moderate'
        elif num_improving == 0:
            # Check if any are declining
            declining = any(
                t and t.direction == 'declining' 
                for t in [fitness_result.vo2max_trend, fitness_result.rhr_trend,
                         fitness_result.hrv_trend, fitness_result.hr_recovery_trend]
            )
            if declining:
                score = max(0.0, base_score - 10)
                rating = 'declining'
            else:
                score = base_score
                rating = 'minimal'
        else:
            score = base_score
            rating = 'moderate'

        return score, rating

    def _calculate_body_comp_score_and_rating(
        self, body_comp_result: Optional[BodyCompResult]
    ) -> tuple[float, str]:
        """Calculate body composition score (0-100) and rating.

        Args:
            body_comp_result: Body composition analysis result

        Returns:
            Tuple of (score, rating)
        """
        if body_comp_result is None:
            return 50.0, 'insufficient_data'  # Neutral score if no data

        # Start with base score of 50
        score = 50.0

        # Check for recomposition (best outcome)
        if body_comp_result.is_recomposition:
            score += 20

        # Check lean mass trend
        if body_comp_result.lean_mass_trend.direction == 'improving':
            if abs(body_comp_result.lean_mass_trend.percent_change) >= 5.0:
                score += 15
            else:
                score += 10
        elif body_comp_result.lean_mass_trend.direction == 'declining':
            score -= 15

        # Check body fat trend (lower is better)
        if body_comp_result.body_fat_pct_trend.direction == 'improving':
            # For body fat, 'improving' means decreasing
            if abs(body_comp_result.body_fat_pct_trend.percent_change) >= 5.0:
                score += 15
            else:
                score += 10
        elif body_comp_result.body_fat_pct_trend.direction == 'declining':
            # For body fat, 'declining' means increasing (bad)
            score -= 15

        # Ensure score is in valid range
        score = max(0.0, min(100.0, score))

        # Assign rating based on score
        if score >= 80:
            rating = 'excellent'
        elif score >= 65:
            rating = 'good'
        elif score >= 45:
            rating = 'moderate'
        elif score >= 30:
            rating = 'minimal'
        else:
            rating = 'declining'

        return score, rating

    def _calculate_strength_score_and_rating(
        self, strength_result: Optional[StrengthResult]
    ) -> tuple[float, str]:
        """Calculate strength score (0-100) and rating.

        Args:
            strength_result: Strength progression analysis result

        Returns:
            Tuple of (score, rating)
        """
        if strength_result is None:
            return 50.0, 'insufficient_data'  # Neutral score if no data

        # Start with base score of 50
        score = 50.0

        # Count exercises with progressive overload
        progressive_overload_count = sum(
            1 for ex in strength_result.top_exercises 
            if ex.has_progressive_overload
        )

        # Count exercises with significant volume increase (≥10%)
        significant_increase_count = sum(
            1 for ex in strength_result.top_exercises 
            if ex.volume_increase_pct >= 10.0
        )

        # Adjust score based on progressive overload
        if significant_increase_count >= 3:
            score += 25
        elif significant_increase_count >= 2:
            score += 20
        elif progressive_overload_count >= 2:
            score += 15
        elif progressive_overload_count >= 1:
            score += 10

        # Check muscle group balance
        improving_groups = sum(
            1 for trend in strength_result.muscle_group_volumes.values()
            if trend.direction == 'improving'
        )

        if improving_groups >= 3:
            score += 10
        elif improving_groups >= 2:
            score += 5

        # Penalize if many muscle groups need attention
        if len(strength_result.needs_attention) >= 3:
            score -= 10
        elif len(strength_result.needs_attention) >= 2:
            score -= 5

        # Ensure score is in valid range
        score = max(0.0, min(100.0, score))

        # Assign rating based on score
        if score >= 80:
            rating = 'excellent'
        elif score >= 65:
            rating = 'good'
        elif score >= 45:
            rating = 'moderate'
        elif score >= 30:
            rating = 'minimal'
        else:
            rating = 'declining'

        return score, rating

    def _identify_key_metrics(
        self,
        fitness_result: Optional[FitnessTrendResult],
        body_comp_result: Optional[BodyCompResult],
        strength_result: Optional[StrengthResult]
    ) -> tuple[str, str]:
        """Identify most improved and needs attention metrics.

        Args:
            fitness_result: Fitness trend analysis result
            body_comp_result: Body composition analysis result
            strength_result: Strength progression analysis result

        Returns:
            Tuple of (most_improved_metric, needs_attention_metric)
        """
        # Collect all metrics with their percent changes
        metric_changes = []

        # Fitness metrics
        if fitness_result:
            for trend in [fitness_result.vo2max_trend, fitness_result.rhr_trend,
                         fitness_result.hrv_trend, fitness_result.hr_recovery_trend]:
                if trend:
                    # For RHR, invert the sign since lower is better
                    if trend.metric_name == 'rhr':
                        metric_changes.append((trend.metric_name, -trend.percent_change))
                    else:
                        metric_changes.append((trend.metric_name, trend.percent_change))

        # Body composition metrics
        if body_comp_result:
            metric_changes.append(('lean_mass', body_comp_result.lean_mass_trend.percent_change))
            # For body fat, invert since lower is better
            metric_changes.append(('body_fat_pct', -body_comp_result.body_fat_pct_trend.percent_change))

        # Strength metrics (use average of top exercises)
        if strength_result and strength_result.top_exercises:
            avg_strength_change = sum(
                ex.volume_increase_pct for ex in strength_result.top_exercises
            ) / len(strength_result.top_exercises)
            metric_changes.append(('strength_volume', avg_strength_change))

        # Find most improved (highest positive change)
        if metric_changes:
            most_improved = max(metric_changes, key=lambda x: x[1])
            most_improved_metric = self._format_metric_name(most_improved[0])
        else:
            most_improved_metric = 'None'

        # Find needs attention (lowest change, could be negative)
        if metric_changes:
            needs_attention = min(metric_changes, key=lambda x: x[1])
            # Only report if actually declining or minimal improvement
            if needs_attention[1] < 2.0:  # Less than 2% improvement
                needs_attention_metric = self._format_metric_name(needs_attention[0])
            else:
                needs_attention_metric = 'None'
        else:
            needs_attention_metric = 'None'

        return most_improved_metric, needs_attention_metric

    def _format_metric_name(self, metric: str) -> str:
        """Format metric name for display.

        Args:
            metric: Internal metric name

        Returns:
            Formatted display name
        """
        display_names = {
            'vo2max': 'VO2 Max',
            'rhr': 'Resting Heart Rate',
            'hrv': 'Heart Rate Variability',
            'hr_recovery': 'Heart Rate Recovery',
            'lean_mass': 'Lean Mass',
            'body_fat_pct': 'Body Fat Percentage',
            'strength_volume': 'Strength Training Volume'
        }
        return display_names.get(metric, metric.replace('_', ' ').title())

    def _generate_month_over_month_comparisons(self) -> List[Dict[str, float]]:
        """Generate month-over-month comparisons for last 3 months.

        Returns:
            List of dictionaries with metric changes for each month
        """
        # Check if we have at least 3 months of data
        if self.analysis_period_days < 90:
            logger.debug("Insufficient data for month-over-month comparison (need ≥90 days)")
            return []

        # Get time period comparison with monthly segments
        period_comparison = self.compare_time_periods(period_length='month')

        if period_comparison is None or len(period_comparison.periods) < 2:
            return []

        # Get last 3 periods (or fewer if less available)
        recent_periods = period_comparison.periods[-min(3, len(period_comparison.periods)):]

        # Build month-over-month comparisons
        comparisons = []

        for i, period in enumerate(recent_periods):
            comparison = {
                'period': period.period_name,
                'start_date': period.start_date.strftime('%Y-%m-%d'),
                'end_date': period.end_date.strftime('%Y-%m-%d')
            }

            # Add key metrics
            for metric in ['vo2max', 'rhr', 'hrv', 'lean_mass_kg', 'body_fat_pct']:
                if metric in period.metric_averages:
                    comparison[metric] = period.metric_averages[metric]

            comparisons.append(comparison)

        return comparisons

    def _generate_recommendations(
        self,
        fitness_result: Optional[FitnessTrendResult],
        body_comp_result: Optional[BodyCompResult],
        strength_result: Optional[StrengthResult],
        data_quality: DataQualityReport
    ) -> List[str]:
        """Generate 3-5 data-driven recommendations.

        Args:
            fitness_result: Fitness trend analysis result
            body_comp_result: Body composition analysis result
            strength_result: Strength progression analysis result
            data_quality: Data quality assessment

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Fitness recommendations
        if fitness_result:
            # Check for declining fitness metrics
            declining_fitness = []
            for trend in [fitness_result.vo2max_trend, fitness_result.rhr_trend,
                         fitness_result.hrv_trend, fitness_result.hr_recovery_trend]:
                if trend and trend.direction == 'declining':
                    declining_fitness.append(self._format_metric_name(trend.metric_name))

            if declining_fitness:
                recommendations.append(
                    f"Address declining fitness metrics: {', '.join(declining_fitness)}. "
                    "Consider increasing cardio training volume or intensity."
                )

            # Check for stable metrics that could improve
            stable_fitness = []
            for trend in [fitness_result.vo2max_trend, fitness_result.rhr_trend,
                         fitness_result.hrv_trend, fitness_result.hr_recovery_trend]:
                if trend and trend.direction == 'stable' and abs(trend.percent_change) < 2.0:
                    stable_fitness.append(self._format_metric_name(trend.metric_name))

            if stable_fitness and len(recommendations) < 5:
                recommendations.append(
                    f"Plateau detected in {', '.join(stable_fitness)}. "
                    "Consider varying your training stimulus to drive further adaptations."
                )

        # Body composition recommendations
        if body_comp_result:
            # Check if not in recomposition
            if not body_comp_result.is_recomposition:
                if body_comp_result.lean_mass_trend.direction == 'declining':
                    recommendations.append(
                        "Lean mass is declining. Ensure adequate protein intake (1.6-2.2g/kg) "
                        "and progressive resistance training to preserve muscle."
                    )
                elif body_comp_result.body_fat_pct_trend.direction == 'declining':
                    # 'declining' for body fat means increasing (bad)
                    recommendations.append(
                        "Body fat percentage is increasing. Consider adjusting caloric intake "
                        "and increasing training volume to support fat loss."
                    )

        # Strength recommendations
        if strength_result:
            # Check for muscle groups needing attention
            if strength_result.needs_attention and len(recommendations) < 5:
                recommendations.append(
                    f"Increase training focus on: {', '.join(strength_result.needs_attention)}. "
                    "These muscle groups show minimal progression."
                )

            # Check for lack of progressive overload
            if strength_result.top_exercises:
                no_overload = [
                    ex.exercise_name for ex in strength_result.top_exercises
                    if not ex.has_progressive_overload
                ]

                if len(no_overload) >= 3 and len(recommendations) < 5:
                    recommendations.append(
                        "Progressive overload is lacking in several exercises. "
                        "Gradually increase weight, reps, or sets to continue driving strength gains."
                    )

        # Data quality recommendations (from data quality report)
        if data_quality.insufficient_metrics and len(recommendations) < 5:
            # Only add one data quality recommendation to avoid overwhelming
            if len(data_quality.recommendations) > 0:
                recommendations.append(data_quality.recommendations[0])

        # Ensure we have at least 3 recommendations
        if len(recommendations) < 3:
            recommendations.append(
                "Continue your current training and recovery practices. "
                "Consistency is key for long-term progress."
            )

        # Limit to 5 recommendations
        return recommendations[:5]
    
    def compare_time_periods(self, period_length: str = 'quarter') -> Optional[PeriodComparison]:
        """Compare metrics across time periods.
        
        Divides the analysis period into equal segments and compares metric
        averages across periods. Identifies consistent improvements and
        compares recent performance to baseline.
        
        Args:
            period_length: Length of periods ('month' or 'quarter')
        
        Returns:
            PeriodComparison with time period analysis, or None if insufficient data
        """
        logger.info(f"Comparing time periods (period_length={period_length})...")
        
        # Validate period_length
        if period_length not in ['month', 'quarter']:
            raise ValueError(f"Invalid period_length: {period_length}. Must be 'month' or 'quarter'")
        
        # Check if we have sufficient data
        if self.analysis_period_days < 30:
            logger.warning("Insufficient data for time period comparison (need at least 30 days)")
            return None
        
        # Determine segment length in days
        segment_days = 30 if period_length == 'month' else 90
        
        # Divide analysis period into equal segments
        periods = self._segment_time_periods(segment_days)
        
        if len(periods) < 2:
            logger.warning(f"Insufficient data for time period comparison (need at least 2 {period_length}s)")
            return None
        
        # Get metrics to analyze
        metrics_to_analyze = self._get_analyzable_metrics()
        
        if not metrics_to_analyze:
            logger.warning("No metrics available for time period comparison")
            return None
        
        # Calculate average values for each period
        period_stats = []
        for i, (start, end) in enumerate(periods):
            period_name = self._format_period_name(start, end, period_length, i)
            metric_averages = self._calculate_period_averages(start, end, metrics_to_analyze)
            
            period_stats.append(PeriodStats(
                period_name=period_name,
                start_date=start,
                end_date=end,
                metric_averages=metric_averages
            ))
        
        # Compute percentage changes between consecutive periods
        percent_changes = self._calculate_percent_changes(period_stats, metrics_to_analyze)
        
        # Identify consistent improvements
        consistent_improvements = self._identify_consistent_improvements(percent_changes)
        
        # Compare recent to baseline (if ≥6 months data)
        baseline_comparison = {}
        if self.analysis_period_days >= 180 and len(period_stats) >= 2:
            baseline_comparison = self._compare_recent_to_baseline(period_stats, metrics_to_analyze)
        
        logger.info(f"Time period comparison complete: {len(period_stats)} periods analyzed")
        
        return PeriodComparison(
            periods=period_stats,
            percent_changes=percent_changes,
            consistent_improvements=consistent_improvements,
            baseline_comparison=baseline_comparison
        )
    
    def _segment_time_periods(self, segment_days: int) -> List[Tuple[pd.Timestamp, pd.Timestamp]]:
        """Divide analysis period into equal-length segments.
        
        Args:
            segment_days: Target length of each segment in days
        
        Returns:
            List of (start_date, end_date) tuples for each segment
        """
        total_days = self.analysis_period_days
        num_segments = max(1, total_days // segment_days)
        
        # Calculate actual segment length to divide period equally
        actual_segment_days = total_days / num_segments
        
        periods = []
        current_start = self.start_date
        
        for i in range(num_segments):
            # Calculate end date for this segment
            if i == num_segments - 1:
                # Last segment goes to end_date
                current_end = self.end_date
            else:
                # Calculate end based on equal division
                days_offset = int((i + 1) * actual_segment_days)
                current_end = self.start_date + timedelta(days=days_offset)
            
            periods.append((current_start, current_end))
            current_start = current_end + timedelta(days=1)
        
        return periods
    
    def _get_analyzable_metrics(self) -> List[str]:
        """Get list of metrics with sufficient data for analysis.
        
        Returns:
            List of metric names
        """
        metrics = []
        
        # Key fitness metrics
        for metric in ['vo2max', 'rhr', 'hrv', 'hr_recovery']:
            if metric in self.daily_metrics.data.columns:
                completeness = self.daily_metrics.data[metric].notna().sum() / len(self.daily_metrics.data)
                if completeness >= 0.3:  # At least 30% data
                    metrics.append(metric)
        
        # Body composition metrics
        for metric in ['weight_kg', 'body_fat_pct', 'lean_mass_kg', 'muscle_mass_kg']:
            if metric in self.daily_metrics.data.columns:
                completeness = self.daily_metrics.data[metric].notna().sum() / len(self.daily_metrics.data)
                if completeness >= 0.3:
                    metrics.append(metric)
        
        # Training metrics
        for metric in ['workout_load', 'steps', 'active_cal']:
            if metric in self.daily_metrics.data.columns:
                completeness = self.daily_metrics.data[metric].notna().sum() / len(self.daily_metrics.data)
                if completeness >= 0.3:
                    metrics.append(metric)
        
        return metrics
    
    def _format_period_name(self, start: pd.Timestamp, end: pd.Timestamp, 
                           period_length: str, index: int) -> str:
        """Format a human-readable period name.
        
        Args:
            start: Period start date
            end: Period end date
            period_length: 'month' or 'quarter'
            index: Period index (0-based)
        
        Returns:
            Formatted period name
        """
        if period_length == 'month':
            return start.strftime('%b %Y')
        else:  # quarter
            quarter = (start.month - 1) // 3 + 1
            return f"Q{quarter} {start.year}"
    
    def _calculate_period_averages(self, start: pd.Timestamp, end: pd.Timestamp,
                                   metrics: List[str]) -> Dict[str, float]:
        """Calculate average values for metrics within a time period.
        
        Args:
            start: Period start date
            end: Period end date
            metrics: List of metric names to calculate
        
        Returns:
            Dictionary mapping metric names to average values
        """
        # Filter data to period
        mask = (self.daily_metrics.data.index >= start) & (self.daily_metrics.data.index <= end)
        period_data = self.daily_metrics.data.loc[mask]
        
        averages = {}
        for metric in metrics:
            if metric in period_data.columns:
                values = period_data[metric].dropna()
                if len(values) > 0:
                    averages[metric] = float(values.mean())
        
        return averages
    
    def _calculate_percent_changes(self, period_stats: List[PeriodStats],
                                   metrics: List[str]) -> Dict[str, List[float]]:
        """Calculate percentage changes between consecutive periods.
        
        Args:
            period_stats: List of PeriodStats objects
            metrics: List of metric names
        
        Returns:
            Dictionary mapping metric names to lists of percentage changes
        """
        percent_changes = {metric: [] for metric in metrics}
        
        for i in range(1, len(period_stats)):
            prev_period = period_stats[i - 1]
            curr_period = period_stats[i]
            
            for metric in metrics:
                prev_val = prev_period.metric_averages.get(metric)
                curr_val = curr_period.metric_averages.get(metric)
                
                if prev_val is not None and curr_val is not None and prev_val != 0:
                    pct_change = ((curr_val - prev_val) / abs(prev_val)) * 100
                    percent_changes[metric].append(pct_change)
        
        return percent_changes
    
    def _identify_consistent_improvements(self, percent_changes: Dict[str, List[float]]) -> List[str]:
        """Identify metrics with consistent improvement across all periods.
        
        Args:
            percent_changes: Dictionary mapping metrics to lists of percentage changes
        
        Returns:
            List of metric names with consistent improvement
        """
        consistent = []
        
        for metric, changes in percent_changes.items():
            if len(changes) > 0 and all(change > 0 for change in changes):
                consistent.append(metric)
        
        return consistent
    
    def _compare_recent_to_baseline(self, period_stats: List[PeriodStats],
                                    metrics: List[str]) -> Dict[str, float]:
        """Compare most recent 3 months to earliest 3 months.
        
        Args:
            period_stats: List of PeriodStats objects
            metrics: List of metric names
        
        Returns:
            Dictionary mapping metric names to percentage changes
        """
        # Get baseline (earliest periods covering ~3 months)
        baseline_periods = self._get_baseline_periods(period_stats)
        recent_periods = self._get_recent_periods(period_stats)
        
        if not baseline_periods or not recent_periods:
            return {}
        
        # Calculate averages for baseline and recent
        baseline_avgs = self._aggregate_period_averages(baseline_periods, metrics)
        recent_avgs = self._aggregate_period_averages(recent_periods, metrics)
        
        # Calculate percentage changes
        comparison = {}
        for metric in metrics:
            baseline_val = baseline_avgs.get(metric)
            recent_val = recent_avgs.get(metric)
            
            if baseline_val is not None and recent_val is not None and baseline_val != 0:
                pct_change = ((recent_val - baseline_val) / abs(baseline_val)) * 100
                comparison[metric] = pct_change
        
        return comparison
    
    def _get_baseline_periods(self, period_stats: List[PeriodStats]) -> List[PeriodStats]:
        """Get periods covering the earliest ~3 months.
        
        Args:
            period_stats: List of all PeriodStats
        
        Returns:
            List of baseline periods
        """
        if not period_stats:
            return []
        
        # Take first 3 periods or all if less than 3
        return period_stats[:min(3, len(period_stats))]
    
    def _get_recent_periods(self, period_stats: List[PeriodStats]) -> List[PeriodStats]:
        """Get periods covering the most recent ~3 months.
        
        Args:
            period_stats: List of all PeriodStats
        
        Returns:
            List of recent periods
        """
        if not period_stats:
            return []
        
        # Take last 3 periods or all if less than 3
        return period_stats[-min(3, len(period_stats)):]
    
    def _aggregate_period_averages(self, periods: List[PeriodStats],
                                   metrics: List[str]) -> Dict[str, float]:
        """Aggregate metric averages across multiple periods.
        
        Args:
            periods: List of PeriodStats to aggregate
            metrics: List of metric names
        
        Returns:
            Dictionary mapping metric names to aggregated averages
        """
        aggregated = {}
        
        for metric in metrics:
            values = []
            for period in periods:
                if metric in period.metric_averages:
                    values.append(period.metric_averages[metric])
            
            if values:
                aggregated[metric] = sum(values) / len(values)
        
        return aggregated
    
    def validate_data_quality(self) -> DataQualityReport:
        """Assess data completeness and quality.
        
        Calculates completeness percentages, identifies gaps, flags insufficient
        metrics, and generates recommendations for improving data collection.
        
        Returns:
            DataQualityReport with quality assessment
        """
        logger.info("Validating data quality...")
        
        # Get all metrics to assess
        metrics_to_assess = self._get_all_metrics()
        
        if not metrics_to_assess:
            logger.warning("No metrics found for data quality assessment")
            return DataQualityReport(
                metric_quality=[],
                overall_completeness=0.0,
                insufficient_metrics=[],
                gaps_over_7_days=[],
                recommendations=["No data available for quality assessment"]
            )
        
        # Calculate quality metrics for each metric
        metric_quality_list = []
        insufficient_metrics = []
        gaps_over_7_days = []
        
        for metric in metrics_to_assess:
            quality = self._assess_metric_quality(metric)
            metric_quality_list.append(quality)
            
            if not quality.is_sufficient:
                insufficient_metrics.append(metric)
            
            # Identify gaps exceeding 7 days
            gaps = self._identify_gaps(metric, min_gap_days=7)
            gaps_over_7_days.extend(gaps)
        
        # Calculate overall completeness
        if metric_quality_list:
            overall_completeness = sum(q.completeness_pct for q in metric_quality_list) / len(metric_quality_list)
        else:
            overall_completeness = 0.0
        
        # Generate recommendations
        recommendations = self._generate_quality_recommendations(
            metric_quality_list,
            insufficient_metrics,
            gaps_over_7_days
        )
        
        logger.info(
            f"Data quality assessment complete: {overall_completeness:.1f}% overall completeness, "
            f"{len(insufficient_metrics)} insufficient metrics"
        )
        
        return DataQualityReport(
            metric_quality=metric_quality_list,
            overall_completeness=overall_completeness,
            insufficient_metrics=insufficient_metrics,
            gaps_over_7_days=gaps_over_7_days,
            recommendations=recommendations
        )
    
    def _get_all_metrics(self) -> List[str]:
        """Get list of all metrics in the dataset.
        
        Returns:
            List of metric column names
        """
        # Exclude non-metric columns
        exclude_cols = {'date'}
        
        metrics = [col for col in self.daily_metrics.data.columns if col not in exclude_cols]
        return metrics
    
    def _assess_metric_quality(self, metric: str) -> MetricQuality:
        """Assess data quality for a single metric.
        
        Args:
            metric: Name of the metric to assess
        
        Returns:
            MetricQuality object with assessment results
        """
        if metric not in self.daily_metrics.data.columns:
            return MetricQuality(
                metric_name=metric,
                completeness_pct=0.0,
                total_days=self.analysis_period_days + 1,
                available_days=0,
                longest_gap_days=self.analysis_period_days + 1,
                is_sufficient=False
            )
        
        series = self.daily_metrics.data[metric]
        total_days = len(series)
        available_days = series.notna().sum()
        completeness_pct = (available_days / total_days * 100) if total_days > 0 else 0.0
        
        # Find longest gap
        longest_gap = self._find_longest_gap(series)
        
        # Determine if sufficient (≥50% completeness)
        is_sufficient = completeness_pct >= 50.0
        
        return MetricQuality(
            metric_name=metric,
            completeness_pct=completeness_pct,
            total_days=total_days,
            available_days=available_days,
            longest_gap_days=longest_gap,
            is_sufficient=is_sufficient
        )
    
    def _find_longest_gap(self, series: pd.Series) -> int:
        """Find the longest consecutive gap in a time series.
        
        Args:
            series: Time series to analyze
        
        Returns:
            Length of longest gap in days
        """
        if series.empty or series.notna().all():
            return 0
        
        # Create boolean series where True = missing
        is_missing = series.isna()
        
        # Find consecutive missing sequences
        max_gap = 0
        current_gap = 0
        
        for missing in is_missing:
            if missing:
                current_gap += 1
                max_gap = max(max_gap, current_gap)
            else:
                current_gap = 0
        
        return max_gap
    
    def _identify_gaps(self, metric: str, min_gap_days: int = 7) -> List[Tuple[str, pd.Timestamp, pd.Timestamp]]:
        """Identify gaps exceeding a minimum length.
        
        Args:
            metric: Name of the metric
            min_gap_days: Minimum gap length to report
        
        Returns:
            List of (metric, start_date, end_date) tuples for each gap
        """
        if metric not in self.daily_metrics.data.columns:
            return []
        
        series = self.daily_metrics.data[metric]
        is_missing = series.isna()
        
        gaps = []
        gap_start = None
        gap_length = 0
        
        for date, missing in is_missing.items():
            if missing:
                if gap_start is None:
                    gap_start = date
                gap_length += 1
            else:
                if gap_start is not None and gap_length >= min_gap_days:
                    gap_end = date - timedelta(days=1)
                    gaps.append((metric, gap_start, gap_end))
                gap_start = None
                gap_length = 0
        
        # Check if there's an ongoing gap at the end
        if gap_start is not None and gap_length >= min_gap_days:
            gap_end = series.index[-1]
            gaps.append((metric, gap_start, gap_end))
        
        return gaps
    
    def _generate_quality_recommendations(
        self,
        metric_quality: List[MetricQuality],
        insufficient_metrics: List[str],
        gaps: List[Tuple[str, pd.Timestamp, pd.Timestamp]]
    ) -> List[str]:
        """Generate recommendations for improving data collection.
        
        Args:
            metric_quality: List of MetricQuality objects
            insufficient_metrics: List of metrics with <50% completeness
            gaps: List of gaps exceeding 7 days
        
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # Recommendations for insufficient metrics
        if insufficient_metrics:
            # Group by category
            fitness_metrics = [m for m in insufficient_metrics if m in ['vo2max', 'rhr', 'hrv', 'hr_recovery']]
            body_metrics = [m for m in insufficient_metrics if m in ['weight_kg', 'body_fat_pct', 'lean_mass_kg', 'muscle_mass_kg']]
            training_metrics = [m for m in insufficient_metrics if m in ['workout_load', 'steps', 'active_cal']]
            
            if fitness_metrics:
                recommendations.append(
                    f"Improve fitness data collection: {', '.join(fitness_metrics)} have <50% completeness. "
                    "Consider wearing your device more consistently during workouts and sleep."
                )
            
            if body_metrics:
                recommendations.append(
                    f"Improve body composition tracking: {', '.join(body_metrics)} have <50% completeness. "
                    "Consider weighing yourself daily at the same time (e.g., morning after waking)."
                )
            
            if training_metrics:
                recommendations.append(
                    f"Improve training data collection: {', '.join(training_metrics)} have <50% completeness. "
                    "Ensure workouts are being logged consistently."
                )
        
        # Recommendations for metrics with large gaps
        metrics_with_gaps = set(metric for metric, _, _ in gaps)
        if metrics_with_gaps:
            recommendations.append(
                f"Address data gaps: {', '.join(sorted(metrics_with_gaps))} have gaps exceeding 7 days. "
                "Review your data collection routine during these periods."
            )
        
        # Recommendations for metrics with low completeness but not insufficient
        low_completeness = [
            q.metric_name for q in metric_quality
            if 50 <= q.completeness_pct < 70
        ]
        if low_completeness:
            recommendations.append(
                f"Consider improving: {', '.join(low_completeness)} have 50-70% completeness. "
                "More consistent data will improve analysis reliability."
            )
        
        # General recommendation if overall quality is good
        if not recommendations:
            recommendations.append(
                "Data quality is good! Continue your current data collection practices."
            )
        
        return recommendations
    
    def export_to_csv(self, output_path: Path) -> None:
        """Export detailed analysis to CSV.

        Exports all calculated metrics, trends, and correlations to a CSV file
        with columns: metric_name, baseline_value, current_value, change_percentage,
        trend_direction, statistical_significance.

        Args:
            output_path: Path where CSV file should be saved

        Raises:
            IOError: If file cannot be written
            ValueError: If no analysis results are available to export
        """
        import csv

        rows = []

        # Export fitness trends
        fitness_result = self.analyze_fitness_trends()
        if fitness_result:
            # Composite fitness score
            rows.append({
                'metric_name': 'composite_fitness_score',
                'baseline_value': fitness_result.composite_trend.baseline_value,
                'current_value': fitness_result.composite_trend.current_value,
                'change_percentage': fitness_result.composite_trend.percent_change,
                'trend_direction': fitness_result.composite_trend.direction,
                'statistical_significance': 'yes' if fitness_result.composite_trend.is_significant else 'no'
            })

            # Individual fitness metrics
            for trend in [fitness_result.vo2max_trend, fitness_result.rhr_trend, 
                         fitness_result.hrv_trend, fitness_result.hr_recovery_trend]:
                if trend:
                    rows.append({
                        'metric_name': trend.metric_name,
                        'baseline_value': trend.baseline_value,
                        'current_value': trend.current_value,
                        'change_percentage': trend.percent_change,
                        'trend_direction': trend.direction,
                        'statistical_significance': 'yes' if trend.is_significant else 'no'
                    })

        # Export body composition trends
        body_comp_result = self.analyze_body_composition()
        if body_comp_result:
            for trend in [body_comp_result.lean_mass_trend, body_comp_result.weight_trend,
                         body_comp_result.body_fat_pct_trend, body_comp_result.muscle_mass_trend]:
                if trend:
                    rows.append({
                        'metric_name': trend.metric_name,
                        'baseline_value': trend.baseline_value,
                        'current_value': trend.current_value,
                        'change_percentage': trend.percent_change,
                        'trend_direction': trend.direction,
                        'statistical_significance': 'yes' if trend.is_significant else 'no'
                    })

            # Segmental trends
            if body_comp_result.segmental_trends:
                for segment_name, trend in body_comp_result.segmental_trends.items():
                    rows.append({
                        'metric_name': trend.metric_name,
                        'baseline_value': trend.baseline_value,
                        'current_value': trend.current_value,
                        'change_percentage': trend.percent_change,
                        'trend_direction': trend.direction,
                        'statistical_significance': 'yes' if trend.is_significant else 'no'
                    })

        # Export strength progression
        strength_result = self.analyze_strength_progression()
        if strength_result:
            # Top exercises
            for exercise in strength_result.top_exercises:
                rows.append({
                    'metric_name': f"{exercise.exercise_name}_volume",
                    'baseline_value': exercise.volume_trend.baseline_value,
                    'current_value': exercise.volume_trend.current_value,
                    'change_percentage': exercise.volume_trend.percent_change,
                    'trend_direction': exercise.volume_trend.direction,
                    'statistical_significance': 'yes' if exercise.volume_trend.is_significant else 'no'
                })

                # 1RM estimates
                rows.append({
                    'metric_name': f"{exercise.exercise_name}_1rm",
                    'baseline_value': exercise.estimated_1rm_start,
                    'current_value': exercise.estimated_1rm_current,
                    'change_percentage': ((exercise.estimated_1rm_current - exercise.estimated_1rm_start) / 
                                         exercise.estimated_1rm_start * 100) if exercise.estimated_1rm_start > 0 else 0.0,
                    'trend_direction': 'improving' if exercise.estimated_1rm_current > exercise.estimated_1rm_start else 'declining',
                    'statistical_significance': 'yes' if exercise.has_progressive_overload else 'no'
                })

            # Muscle group volumes
            for muscle_group, trend in strength_result.muscle_group_volumes.items():
                rows.append({
                    'metric_name': f"{muscle_group}_volume",
                    'baseline_value': trend.baseline_value,
                    'current_value': trend.current_value,
                    'change_percentage': trend.percent_change,
                    'trend_direction': trend.direction,
                    'statistical_significance': 'yes' if trend.is_significant else 'no'
                })

        # Export correlations
        correlation_result = self.analyze_correlations()
        if correlation_result:
            for corr_pair in correlation_result.significant_correlations:
                rows.append({
                    'metric_name': f"correlation_{corr_pair.metric1}_vs_{corr_pair.metric2}",
                    'baseline_value': corr_pair.correlation,
                    'current_value': corr_pair.correlation,
                    'change_percentage': 0.0,  # Correlations don't have change over time
                    'trend_direction': 'stable',
                    'statistical_significance': 'yes' if corr_pair.is_significant else 'no'
                })

        # Export training load metrics
        training_load_result = self.analyze_training_load()
        if training_load_result:
            # ACWR summary
            if not training_load_result.acwr_series.empty:
                acwr_baseline = training_load_result.acwr_series.iloc[:30].mean() if len(training_load_result.acwr_series) >= 30 else training_load_result.acwr_series.mean()
                acwr_current = training_load_result.acwr_series.iloc[-30:].mean() if len(training_load_result.acwr_series) >= 30 else training_load_result.acwr_series.mean()

                rows.append({
                    'metric_name': 'acwr',
                    'baseline_value': acwr_baseline,
                    'current_value': acwr_current,
                    'change_percentage': ((acwr_current - acwr_baseline) / acwr_baseline * 100) if acwr_baseline > 0 else 0.0,
                    'trend_direction': 'improving' if 0.8 <= acwr_current <= 1.3 else 'needs_attention',
                    'statistical_significance': 'yes'
                })

        # Check if we have any data to export
        if not rows:
            raise ValueError("No analysis results available to export. Run analysis methods first.")

        # Write to CSV
        try:
            with open(output_path, 'w', newline='') as csvfile:
                fieldnames = ['metric_name', 'baseline_value', 'current_value', 
                            'change_percentage', 'trend_direction', 'statistical_significance']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                writer.writeheader()
                writer.writerows(rows)

            logger.info(f"Successfully exported {len(rows)} metrics to {output_path}")

        except IOError as e:
            logger.error(f"Failed to write CSV file to {output_path}: {e}")
            raise IOError(f"Failed to write CSV file: {e}") from e
    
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
    
    Analyzes strength training progression including training volume calculation,
    progressive overload detection, 1RM estimation, and muscle group aggregation.
    
    Attributes:
        fitbod_df: DataFrame with Fitbod exercise records
        start_date: Analysis period start
        end_date: Analysis period end
    """
    
    def __init__(
        self,
        fitbod_df: pd.DataFrame,
        start_date: pd.Timestamp,
        end_date: pd.Timestamp
    ):
        """Initialize the strength analyzer.
        
        Args:
            fitbod_df: DataFrame with Fitbod exercise records
            start_date: Analysis period start date
            end_date: Analysis period end date
        """
        self.fitbod_df = fitbod_df
        self.start_date = start_date
        self.end_date = end_date
    
    def calculate_training_volume(self, exercise: str) -> pd.Series:
        """Calculate daily training volume for an exercise.
        
        Training volume is calculated as: sets × reps × weight
        Groups by date and exercise, summing volumes for all sets performed.
        
        Note: In Fitbod CSV format, each row represents a single set, so we treat
        each row as 1 set and calculate volume as: 1 × reps × weight per row.
        
        Args:
            exercise: Name of the exercise to calculate volume for
        
        Returns:
            Series with date index and training volume values (kg),
            or empty Series if no data for the exercise
        """
        if self.fitbod_df is None or self.fitbod_df.empty:
            logger.warning("No Fitbod data available for volume calculation")
            return pd.Series(dtype=float)
        
        # Filter for the specific exercise
        exercise_data = self.fitbod_df[self.fitbod_df['exercise'] == exercise].copy()
        
        if exercise_data.empty:
            logger.warning(f"No data found for exercise: {exercise}")
            return pd.Series(dtype=float)
        
        # Calculate volume for each set
        # If 'sets' column exists, use it; otherwise assume each row is 1 set
        if 'sets' in exercise_data.columns:
            exercise_data['volume'] = (
                exercise_data['sets'] * 
                exercise_data['reps'] * 
                exercise_data['weight']
            )
        else:
            # Each row is a single set in Fitbod CSV format
            exercise_data['volume'] = exercise_data['reps'] * exercise_data['weight']
        
        # Group by date and sum volumes
        daily_volume = exercise_data.groupby('date')['volume'].sum()
        
        # Ensure the index is a DatetimeIndex
        if not isinstance(daily_volume.index, pd.DatetimeIndex):
            daily_volume.index = pd.to_datetime(daily_volume.index)
        
        return daily_volume

    def estimate_1rm(self, weight: float, reps: int) -> float:
        """Estimate one-rep max using Epley formula.

        The Epley formula is: 1RM = weight × (1 + reps/30)

        This formula is most accurate for rep ranges of 1-10 reps.
        For higher rep ranges, the estimate becomes less reliable.

        Args:
            weight: Weight lifted (in kg or lbs)
            reps: Number of repetitions performed

        Returns:
            Estimated one-rep max in same units as weight
        """
        return weight * (1 + reps / 30)

    def detect_progressive_overload(self, exercise: str) -> bool:
        """Detect if exercise shows progressive overload pattern.

        Progressive overload is detected when:
        1. Volume trend is improving (positive slope with p < 0.05)
        2. Volume has increased by at least 10% over the analysis period

        Args:
            exercise: Name of the exercise to analyze

        Returns:
            True if progressive overload detected, False otherwise
        """
        # Get volume time series for the exercise
        volume_series = self.calculate_training_volume(exercise)

        if volume_series.empty or len(volume_series) < 10:
            logger.warning(
                f"Insufficient data for progressive overload detection: {exercise} "
                f"({len(volume_series)} data points)"
            )
            return False

        # Create a DataFrame for trend analysis
        volume_df = pd.DataFrame({'volume': volume_series})

        # Use Trend_Analyzer to detect trend
        trend_analyzer = Trend_Analyzer(
            data=volume_df,
            start_date=self.start_date,
            end_date=self.end_date
        )

        trend_info = trend_analyzer.analyze_metric(
            metric_name='volume',
            rate_unit='kg per month',
            lower_is_better=False
        )

        if trend_info is None:
            return False

        # Check if trend is improving AND volume increased by at least 10%
        has_improving_trend = trend_info.direction == 'improving'
        has_sufficient_increase = trend_info.percent_change >= 10.0

        return has_improving_trend and has_sufficient_increase


    def calculate_muscle_group_volume(self, muscle_group: str) -> pd.Series:
        """Calculate total training volume for a muscle group.

        Aggregates volume across all exercises that belong to the specified
        muscle group. Uses the 'muscle_group' column from Fitbod data.

        Args:
            muscle_group: Name of the muscle group (e.g., 'Chest', 'Back', 'Quads')

        Returns:
            Series with date index and total volume values (kg) for the muscle group,
            or empty Series if no data for the muscle group
        """
        if self.fitbod_df is None or self.fitbod_df.empty:
            logger.warning("No Fitbod data available for muscle group volume calculation")
            return pd.Series(dtype=float)

        # Check if muscle_group column exists
        if 'muscle_group' not in self.fitbod_df.columns:
            logger.warning("No muscle_group column in Fitbod data")
            return pd.Series(dtype=float)

        # Filter for the specific muscle group
        muscle_data = self.fitbod_df[self.fitbod_df['muscle_group'] == muscle_group].copy()

        if muscle_data.empty:
            logger.warning(f"No data found for muscle group: {muscle_group}")
            return pd.Series(dtype=float)

        # Calculate volume for each set
        if 'sets' in muscle_data.columns:
            muscle_data['volume'] = (
                muscle_data['sets'] *
                muscle_data['reps'] *
                muscle_data['weight']
            )
        else:
            # Each row is a single set in Fitbod CSV format
            muscle_data['volume'] = muscle_data['reps'] * muscle_data['weight']

        # Group by date and sum volumes
        daily_volume = muscle_data.groupby('date')['volume'].sum()

        # Ensure the index is a DatetimeIndex
        if not isinstance(daily_volume.index, pd.DatetimeIndex):
            daily_volume.index = pd.to_datetime(daily_volume.index)

        return daily_volume

    def get_all_muscle_groups(self) -> List[str]:
        """Get list of all muscle groups present in the data.

        Returns:
            List of unique muscle group names, or empty list if no data
        """
        if self.fitbod_df is None or self.fitbod_df.empty:
            return []

        if 'muscle_group' not in self.fitbod_df.columns:
            return []

        # Get unique muscle groups, excluding 'Other' and 'Cardio'
        muscle_groups = self.fitbod_df['muscle_group'].unique().tolist()

        # Filter out non-strength muscle groups
        excluded = {'Other', 'Cardio'}
        muscle_groups = [mg for mg in muscle_groups if mg not in excluded]

        return sorted(muscle_groups)

    def analyze_muscle_group_progression(self) -> Dict[str, Any]:
        """Analyze progression across all muscle groups.

        Calculates volume trends for each muscle group and identifies:
        - Strongest progression (highest percent change)
        - Groups needing attention (declining or stable trends)

        Returns:
            Dictionary with:
                - muscle_group_trends: Dict mapping muscle group to TrendInfo
                - strongest_progression: Name of muscle group with best progress
                - needs_attention: List of muscle groups with declining/stable trends
        """
        muscle_groups = self.get_all_muscle_groups()

        if not muscle_groups:
            logger.warning("No muscle groups found in data")
            return {
                'muscle_group_trends': {},
                'strongest_progression': None,
                'needs_attention': []
            }

        # Analyze trend for each muscle group
        muscle_group_trends = {}

        for muscle_group in muscle_groups:
            volume_series = self.calculate_muscle_group_volume(muscle_group)

            if volume_series.empty or len(volume_series) < 10:
                logger.debug(
                    f"Insufficient data for muscle group trend: {muscle_group} "
                    f"({len(volume_series)} data points)"
                )
                continue

            # Create DataFrame for trend analysis
            volume_df = pd.DataFrame({'volume': volume_series})

            # Use Trend_Analyzer
            trend_analyzer = Trend_Analyzer(
                data=volume_df,
                start_date=self.start_date,
                end_date=self.end_date
            )

            trend_info = trend_analyzer.analyze_metric(
                metric_name='volume',
                rate_unit='kg per month',
                lower_is_better=False
            )

            if trend_info is not None:
                muscle_group_trends[muscle_group] = trend_info

        # Identify strongest progression (highest percent change among improving trends)
        strongest_progression = None
        max_percent_change = -float('inf')

        for muscle_group, trend in muscle_group_trends.items():
            if trend.direction == 'improving' and trend.percent_change > max_percent_change:
                max_percent_change = trend.percent_change
                strongest_progression = muscle_group

        # Identify groups needing attention (declining or stable)
        needs_attention = [
            muscle_group for muscle_group, trend in muscle_group_trends.items()
            if trend.direction in ['declining', 'stable']
        ]

        return {
            'muscle_group_trends': muscle_group_trends,
            'strongest_progression': strongest_progression,
            'needs_attention': needs_attention
        }

    def get_top_exercises_by_frequency(self, top_n: int = 5) -> List[str]:
        """Get top N exercises ranked by training frequency.

        Training frequency is defined as the number of unique dates
        on which an exercise was performed.

        Args:
            top_n: Number of top exercises to return (default: 5)

        Returns:
            List of exercise names sorted by frequency (descending),
            limited to top_n exercises. Returns empty list if no data.
        """
        if self.fitbod_df is None or self.fitbod_df.empty:
            logger.warning("No Fitbod data available for top exercises selection")
            return []

        if 'exercise' not in self.fitbod_df.columns:
            logger.warning("No exercise column in Fitbod data")
            return []

        # Count unique dates for each exercise (training frequency)
        exercise_frequency = (
            self.fitbod_df.groupby('exercise')['date']
            .nunique()
            .sort_values(ascending=False)
        )

        # Select top N exercises
        top_exercises = exercise_frequency.head(top_n).index.tolist()

        return top_exercises





class Correlation_Analyzer:
    """Specialized analyzer for correlation discovery.
    
    Computes Pearson correlation coefficients between metrics and identifies
    statistically significant relationships (p < 0.05).
    """
    
    def __init__(self, data: pd.DataFrame):
        """Initialize with metrics DataFrame.
        
        Args:
            data: DataFrame with metrics as columns, dates as index
        """
        self.data = data
    
    def compute_correlations(self, metrics: Optional[List[str]] = None) -> pd.DataFrame:
        """Compute correlation matrix with Pearson coefficients.
        
        Args:
            metrics: List of metric names to include. If None, uses all numeric columns.
        
        Returns:
            DataFrame with correlation coefficients between all metric pairs.
            Index and columns are metric names, values are correlation coefficients [-1, 1].
        """
        if metrics is None:
            # Use all numeric columns
            metrics = self.data.select_dtypes(include=[np.number]).columns.tolist()
        
        # Filter to requested metrics that exist in data
        available_metrics = [m for m in metrics if m in self.data.columns]
        
        if len(available_metrics) < 2:
            # Need at least 2 metrics for correlation
            return pd.DataFrame()
        
        # Extract data for selected metrics and drop rows with any NaN
        subset = self.data[available_metrics].dropna()
        
        if len(subset) < 2:
            # Need at least 2 data points for correlation
            return pd.DataFrame()
        
        # Compute Pearson correlation matrix
        corr_matrix = subset.corr(method='pearson')
        
        return corr_matrix
    
    def compute_p_values(self, metrics: Optional[List[str]] = None) -> pd.DataFrame:
        """Compute p-values for all correlation pairs.
        
        Args:
            metrics: List of metric names to include. If None, uses all numeric columns.
        
        Returns:
            DataFrame with p-values for each correlation pair.
            Index and columns are metric names, values are p-values.
        """
        if metrics is None:
            metrics = self.data.select_dtypes(include=[np.number]).columns.tolist()
        
        available_metrics = [m for m in metrics if m in self.data.columns]
        
        if len(available_metrics) < 2:
            return pd.DataFrame()
        
        # Extract data and drop rows with any NaN
        subset = self.data[available_metrics].dropna()
        
        if len(subset) < 2:
            return pd.DataFrame()
        
        # Initialize p-value matrix
        n_metrics = len(available_metrics)
        p_values = np.ones((n_metrics, n_metrics))
        
        # Compute p-value for each pair
        for i in range(n_metrics):
            for j in range(i + 1, n_metrics):
                metric1 = available_metrics[i]
                metric2 = available_metrics[j]
                
                # Get non-null pairs
                pairs = subset[[metric1, metric2]].dropna()
                
                if len(pairs) >= 3:  # Need at least 3 points for meaningful p-value
                    _, p_value = pearsonr(pairs[metric1], pairs[metric2])
                    p_values[i, j] = p_value
                    p_values[j, i] = p_value
        
        # Create DataFrame
        p_value_df = pd.DataFrame(
            p_values,
            index=available_metrics,
            columns=available_metrics
        )
        
        return p_value_df


class Training_Load_Analyzer:
    """Specialized analyzer for training load analysis.

    Analyzes training load balance using Acute:Chronic Workload Ratio (ACWR),
    identifies optimal training zones, and assesses recovery patterns.
    """

    def __init__(
        self,
        data: pd.DataFrame,
        workout_df: Optional[pd.DataFrame],
        start_date: pd.Timestamp,
        end_date: pd.Timestamp
    ):
        """Initialize the training load analyzer.

        Args:
            data: DailyMetrics DataFrame with recovery metrics (RHR, HRV)
            workout_df: Optional DataFrame with workout data
            start_date: Start of analysis period
            end_date: End of analysis period
        """
        self.data = data
        self.workout_df = workout_df
        self.start_date = start_date
        self.end_date = end_date

    def calculate_acwr(self) -> pd.Series:
        """Calculate Acute:Chronic Workload Ratio.

        ACWR = 7-day rolling average / 28-day rolling average

        Returns:
            Series with daily ACWR values
        """
        # Check if workout_load column exists
        if 'workout_load' not in self.data.columns:
            logger.warning("workout_load column not found in data")
            return pd.Series(dtype=float)

        workout_load = self.data['workout_load'].copy()

        # Calculate acute load (7-day rolling average)
        acute_load = workout_load.rolling(window=7, min_periods=1).mean()

        # Calculate chronic load (28-day rolling average)
        chronic_load = workout_load.rolling(window=28, min_periods=1).mean()

        # Calculate ACWR (avoid division by zero)
        acwr = acute_load / chronic_load.replace(0, pd.NA)

        return acwr

    def classify_acwr_zone(self, acwr_value: float) -> str:
        """Classify ACWR value into training zone.

        Args:
            acwr_value: ACWR value to classify

        Returns:
            Zone classification: 'undertraining', 'optimal', 'elevated', 'injury_risk'
        """
        if pd.isna(acwr_value):
            return 'unknown'

        if acwr_value < 0.8:
            return 'undertraining'
        elif 0.8 <= acwr_value <= 1.3:
            return 'optimal'
        elif 1.3 < acwr_value <= 1.5:
            return 'elevated'
        else:  # > 1.5
            return 'injury_risk'

    def count_zone_days(self, acwr_series: pd.Series) -> Dict[str, int]:
        """Count days in each ACWR zone.

        Args:
            acwr_series: Series with daily ACWR values

        Returns:
            Dictionary with counts for each zone
        """
        zone_counts = {
            'undertraining': 0,
            'optimal': 0,
            'elevated': 0,
            'injury_risk': 0
        }

        for acwr_value in acwr_series:
            if pd.notna(acwr_value):
                zone = self.classify_acwr_zone(acwr_value)
                if zone in zone_counts:
                    zone_counts[zone] += 1

        return zone_counts

    def identify_high_intensity_workouts(self) -> pd.Series:
        """Identify high-intensity workouts (>80th percentile).

        Returns:
            Boolean Series indicating high-intensity workout days
        """
        if 'workout_load' not in self.data.columns:
            return pd.Series(dtype=bool)

        workout_load = self.data['workout_load']

        # Calculate 80th percentile (only for non-zero values)
        non_zero_loads = workout_load[workout_load > 0]
        if len(non_zero_loads) == 0:
            return pd.Series(False, index=self.data.index)

        threshold = non_zero_loads.quantile(0.8)

        # Mark days above threshold as high-intensity
        return workout_load > threshold

    def calculate_recovery_time(self) -> float:
        """Calculate average recovery time between high-intensity workouts.

        Recovery time is measured as hours between consecutive high-intensity
        workouts where RHR and HRV return to baseline levels.

        Returns:
            Average recovery time in hours
        """
        high_intensity = self.identify_high_intensity_workouts()

        if high_intensity.sum() < 2:
            logger.info("Insufficient high-intensity workouts for recovery analysis")
            return 0.0

        # Get dates of high-intensity workouts
        hi_dates = high_intensity[high_intensity].index

        # Calculate time between consecutive high-intensity workouts
        recovery_times = []
        for i in range(1, len(hi_dates)):
            time_diff = (hi_dates[i] - hi_dates[i-1]).total_seconds() / 3600  # Convert to hours
            recovery_times.append(time_diff)

        if not recovery_times:
            return 0.0

        # Return average recovery time
        return sum(recovery_times) / len(recovery_times)

    def detect_effective_load_management(
        self,
        acwr_series: pd.Series,
        fitness_improving: bool
    ) -> bool:
        """Detect if training load management is effective.

        Effective load management: ≥80% of days in optimal zone AND fitness improving.

        Args:
            acwr_series: Series with daily ACWR values
            fitness_improving: Whether fitness metrics are improving

        Returns:
            True if load management is effective
        """
        if len(acwr_series) == 0:
            return False

        zone_counts = self.count_zone_days(acwr_series)
        total_days = sum(zone_counts.values())

        if total_days == 0:
            return False

        optimal_pct = zone_counts['optimal'] / total_days

        return optimal_pct >= 0.8 and fitness_improving

    def calculate_load_balance_rating(self, zone_counts: Dict[str, int]) -> str:
        """Calculate overall load balance rating.

        Args:
            zone_counts: Dictionary with counts for each zone

        Returns:
            Rating: 'excellent', 'good', 'needs_improvement'
        """
        total_days = sum(zone_counts.values())

        if total_days == 0:
            return 'needs_improvement'

        optimal_pct = zone_counts['optimal'] / total_days
        injury_risk_pct = zone_counts['injury_risk'] / total_days

        if optimal_pct >= 0.8 and injury_risk_pct < 0.05:
            return 'excellent'
        elif optimal_pct >= 0.6 and injury_risk_pct < 0.1:
            return 'good'
        else:
            return 'needs_improvement'
