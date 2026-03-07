"""Data schemas for fitness progress analysis results.

This module defines the dataclass structures used to represent analysis results
from the Analysis_Engine. These schemas provide type-safe containers for:
- Trend analysis results
- Body composition analysis
- Strength progression data
- Correlation discoveries
- Training load metrics
- Data quality assessments
- Progress summaries

All schemas use dataclasses for immutability and clear structure.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from datetime import datetime
import pandas as pd


@dataclass
class TrendInfo:
    """Information about a metric trend over time.
    
    Attributes:
        metric_name: Name of the metric being analyzed
        direction: Trend direction ('improving', 'declining', 'stable')
        rate_of_change: Change per month in metric units
        rate_of_change_unit: Unit description (e.g., 'ml/kg/min per month')
        percent_change: Percentage change over analysis period
        r_squared: Goodness of fit for linear regression (0-1)
        p_value: Statistical significance of the trend
        is_significant: True if p_value < 0.05
        baseline_value: Average of first 30 days
        current_value: Average of last 30 days
    """
    metric_name: str
    direction: str
    rate_of_change: float
    rate_of_change_unit: str
    percent_change: float
    r_squared: float
    p_value: float
    is_significant: bool
    baseline_value: float
    current_value: float


@dataclass
class FitnessTrendResult:
    """Results of fitness trend analysis.
    
    Attributes:
        composite_score: Overall fitness score (0-100)
        composite_trend: Trend info for composite fitness score
        vo2max_trend: VO2 max trend (optional if data unavailable)
        rhr_trend: Resting heart rate trend
        hrv_trend: Heart rate variability trend
        hr_recovery_trend: HR recovery trend (optional)
        significant_improvements: List of metrics with ≥5% improvement
    """
    composite_score: float
    composite_trend: TrendInfo
    vo2max_trend: Optional[TrendInfo]
    rhr_trend: TrendInfo
    hrv_trend: TrendInfo
    hr_recovery_trend: Optional[TrendInfo]
    significant_improvements: List[str] = field(default_factory=list)


@dataclass
class BodyCompResult:
    """Results of body composition analysis.
    
    Attributes:
        lean_mass_trend: Trend for calculated lean mass
        weight_trend: Body weight trend
        body_fat_pct_trend: Body fat percentage trend
        muscle_mass_trend: Muscle mass trend (optional)
        is_recomposition: True if lean mass up and body fat stable/down
        lean_mass_ratio: Ratio of lean gain to total weight gain
        segmental_trends: Trends by body segment (optional)
    """
    lean_mass_trend: TrendInfo
    weight_trend: TrendInfo
    body_fat_pct_trend: TrendInfo
    muscle_mass_trend: Optional[TrendInfo]
    is_recomposition: bool
    lean_mass_ratio: float
    segmental_trends: Optional[Dict[str, TrendInfo]] = None


@dataclass
class ExerciseProgression:
    """Progression data for a single exercise.
    
    Attributes:
        exercise_name: Name of the exercise
        volume_trend: Trend info for training volume
        estimated_1rm_start: Estimated 1RM at start of period
        estimated_1rm_current: Estimated 1RM at end of period
        has_progressive_overload: True if volume increased ≥10%
        volume_increase_pct: Percentage increase in volume
    """
    exercise_name: str
    volume_trend: TrendInfo
    estimated_1rm_start: float
    estimated_1rm_current: float
    has_progressive_overload: bool
    volume_increase_pct: float


@dataclass
class StrengthResult:
    """Results of strength progression analysis.
    
    Attributes:
        top_exercises: Top 5 exercises by training frequency
        muscle_group_volumes: Volume trends by muscle group
        strongest_progression: Muscle group with best progress
        needs_attention: Muscle groups with declining/stable trends
    """
    top_exercises: List[ExerciseProgression]
    muscle_group_volumes: Dict[str, TrendInfo]
    strongest_progression: str
    needs_attention: List[str] = field(default_factory=list)


@dataclass
class CorrelationPair:
    """Correlation between two metrics.
    
    Attributes:
        metric1: First metric name
        metric2: Second metric name
        correlation: Pearson correlation coefficient (-1 to 1)
        p_value: Statistical significance
        is_significant: True if p_value < 0.05
        strength: Correlation strength ('strong', 'moderate', 'weak')
    """
    metric1: str
    metric2: str
    correlation: float
    p_value: float
    is_significant: bool
    strength: str


@dataclass
class CorrelationResult:
    """Results of correlation analysis.
    
    Attributes:
        correlation_matrix: Full correlation matrix DataFrame
        significant_correlations: List of significant correlations
        top_fitness_factors: Top 3 factors correlated with fitness
        insights: Generated actionable insights
    """
    correlation_matrix: pd.DataFrame
    significant_correlations: List[CorrelationPair]
    top_fitness_factors: List[CorrelationPair]
    insights: List[str] = field(default_factory=list)


@dataclass
class TrainingLoadResult:
    """Results of training load analysis.
    
    Attributes:
        acwr_series: Daily ACWR values
        optimal_days: Days in optimal zone (0.8-1.3)
        undertraining_days: Days below 0.8
        injury_risk_days: Days above 1.5
        avg_recovery_time: Average hours between high-intensity workouts
        load_balance_rating: Overall rating ('excellent', 'good', 'needs_improvement')
    """
    acwr_series: pd.Series
    optimal_days: int
    undertraining_days: int
    injury_risk_days: int
    avg_recovery_time: float
    load_balance_rating: str


@dataclass
class PeriodStats:
    """Statistics for a time period.
    
    Attributes:
        period_name: Period identifier (e.g., 'Q1 2024', 'Jan 2024')
        start_date: Period start date
        end_date: Period end date
        metric_averages: Average values for each metric
    """
    period_name: str
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    metric_averages: Dict[str, float]


@dataclass
class PeriodComparison:
    """Comparison across time periods.
    
    Attributes:
        periods: List of period statistics
        percent_changes: Percentage changes by metric
        consistent_improvements: Metrics improving across all periods
        baseline_comparison: Recent vs. earliest period comparison
    """
    periods: List[PeriodStats]
    percent_changes: Dict[str, List[float]]
    consistent_improvements: List[str]
    baseline_comparison: Dict[str, float]


@dataclass
class MetricQuality:
    """Data quality information for a metric.
    
    Attributes:
        metric_name: Name of the metric
        completeness_pct: Percentage of days with data (0-100)
        total_days: Total days in analysis period
        available_days: Days with non-null data
        longest_gap_days: Longest consecutive gap in days
        is_sufficient: True if completeness >= 50%
    """
    metric_name: str
    completeness_pct: float
    total_days: int
    available_days: int
    longest_gap_days: int
    is_sufficient: bool


@dataclass
class DataQualityReport:
    """Overall data quality assessment.
    
    Attributes:
        metric_quality: Quality info for each metric
        overall_completeness: Average completeness across all metrics
        insufficient_metrics: Metrics with < 50% data
        gaps_over_7_days: List of (metric, start_date, end_date) tuples
        recommendations: Suggestions for improving data collection
    """
    metric_quality: List[MetricQuality]
    overall_completeness: float
    insufficient_metrics: List[str]
    gaps_over_7_days: List[tuple]
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ProgressSummary:
    """Executive summary of overall progress.
    
    Attributes:
        overall_score: Weighted overall score (0-100)
        fitness_rating: Fitness category rating
        body_comp_rating: Body composition category rating
        strength_rating: Strength category rating
        most_improved_metric: Metric with highest positive change
        needs_attention_metric: Metric needing most improvement
        month_over_month: Last 3 months comparisons
        recommendations: 3-5 data-driven recommendations
    """
    overall_score: float
    fitness_rating: str
    body_comp_rating: str
    strength_rating: str
    most_improved_metric: str
    needs_attention_metric: str
    month_over_month: List[Dict[str, float]]
    recommendations: List[str] = field(default_factory=list)
