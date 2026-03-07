"""Insights generation from daily health metrics.

This module generates human-readable text insights from processed daily metrics,
including trends, anomalies, and actionable recommendations.
"""

from typing import Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from health_report.processing.schema import DailyMetrics
from health_report.utils.logging import get_logger

logger = get_logger("Insights")


def calculate_trend(series: pd.Series) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
    """Calculate linear trend for a time series.
    
    Args:
        series: Time series data
    
    Returns:
        Tuple of (slope, intercept, r_squared, p_value) or (None, None, None, None)
        if insufficient data
    """
    s = series.dropna()
    if len(s) < 4:
        return None, None, None, None
    
    x = np.arange(len(s))
    slope, intercept, r, p_value, _ = stats.linregress(x, s.values)
    r_squared = r ** 2
    
    return slope, intercept, r_squared, p_value


def format_first_last_change(series: pd.Series, scale: float = 1.0) -> Tuple[Optional[float], Optional[float]]:
    """Get first and last values from a series.
    
    Args:
        series: Time series data
        scale: Scaling factor to apply to values
    
    Returns:
        Tuple of (first_value, last_value) or (None, None) if insufficient data
    """
    s = series.dropna() * scale
    if len(s) >= 2:
        return float(s.iloc[0]), float(s.iloc[-1])
    return None, None


def format_average(series: pd.Series, scale: float = 1.0) -> str:
    """Calculate average of a series.
    
    Args:
        series: Time series data
        scale: Scaling factor to apply to values
    
    Returns:
        Formatted average string or "N/A" if no data
    """
    s = series.dropna() * scale
    return f"{s.mean():.1f}" if len(s) > 0 else "N/A"


def generate_body_composition_insights(daily_metrics: DailyMetrics) -> list[str]:
    """Generate insights for body composition metrics.
    
    Args:
        daily_metrics: Daily aggregated metrics
    
    Returns:
        List of insight strings
    """
    lines = ["📊  BODY COMPOSITION"]
    
    metrics = [
        ("weight_kg", "Body Weight", "kg", False, 1),
        ("lean_mass_kg", "Lean Mass", "kg", True, 1),
        ("body_fat_pct", "Body Fat", "%", False, 100),
        ("muscle_mass_kg", "Muscle Mass", "kg", True, 1),
        ("bone_mass_kg", "Bone Mass", "kg", True, 1),
        ("water_pct", "Hydration", "%", True, 100),
        ("visceral_fat", "Visceral Fat", "", False, 1),
    ]
    
    for col, label, unit, plus_is_up, scale in metrics:
        series = daily_metrics.get_metric(col)
        first, last = format_first_last_change(series, scale)
        
        if first is None:
            continue
        
        delta = last - first
        percent_change = (delta / abs(first) * 100) if first else 0
        
        slope, _, r_squared, _ = calculate_trend(series.dropna() * scale)
        per_week = (slope or 0) * 7
        
        lines.append(
            f"  • {label:18s}  {first:.1f} → {last:.1f}{unit}  "
            f"({delta:+.2f}, {percent_change:+.1f}%)  "
            f"[{per_week:+.2f}{unit}/wk, R²={r_squared if r_squared else 0:.2f}]"
        )
    
    return lines


def generate_sleep_insights(daily_metrics: DailyMetrics) -> list[str]:
    """Generate insights for sleep metrics.
    
    Args:
        daily_metrics: Daily aggregated metrics
    
    Returns:
        List of insight strings
    """
    lines = ["\n🌙  SLEEP (Watch Ultra 2)"]
    
    metrics = [
        ("sleep_total_min", "Total Sleep", "h"),
        ("sleep_rem_min", "REM", "min"),
        ("sleep_deep_min", "Deep", "min"),
        ("sleep_efficiency", "Efficiency", "%"),
    ]
    
    for col, label, unit in metrics:
        series = daily_metrics.get_metric(col)
        s = series.dropna()
        
        if len(s) < 2:
            continue
        
        divisor = 60 if unit == "h" else 1
        lines.append(
            f"  • {label:16s}  avg={s.mean() / divisor:.1f}{unit}  "
            f"min={s.min() / divisor:.1f}  max={s.max() / divisor:.1f}"
        )
    
    return lines


def generate_vitals_insights(daily_metrics: DailyMetrics) -> list[str]:
    """Generate insights for vitals and recovery metrics.
    
    Args:
        daily_metrics: Daily aggregated metrics
    
    Returns:
        List of insight strings
    """
    lines = ["\n💗  VITALS & RECOVERY"]
    
    metrics = [
        ("hrv", "HRV SDNN", "ms", True),
        ("rhr", "Resting HR", "bpm", False),
        ("vo2max", "VO2 Max", "mL/kg/min", True),
        ("hr_recovery", "HR Recovery", "bpm", True),
        ("spo2", "SpO2", "%", True),
        ("wrist_temp_delta", "Wrist Temp Δ", "°C", True),
        ("recovery_score", "Recovery Score", "", True),
    ]
    
    for col, label, unit, good_up in metrics:
        series = daily_metrics.get_metric(col)
        s = series.dropna()
        
        if len(s) < 3:
            continue
        
        slope, _, r_squared, _ = calculate_trend(s)
        per_week = (slope or 0) * 7
        
        # Determine trend direction
        if (per_week > 0) == good_up:
            direction = "▲ improving"
        elif abs(per_week) > 0.01:
            direction = "▼ declining"
        else:
            direction = "→ stable"
        
        lines.append(
            f"  • {label:20s}  avg={s.mean():.1f}{unit}  [{direction}: {per_week:+.2f}/wk]"
        )
    
    return lines


def generate_strength_insights(daily_metrics: DailyMetrics, fitbod_df: Optional[pd.DataFrame] = None) -> list[str]:
    """Generate insights for strength training metrics.
    
    Args:
        daily_metrics: Daily aggregated metrics
        fitbod_df: Optional Fitbod workout dataframe with columns:
                   exercise, volume_kg, e1rm, day (or date index)
    
    Returns:
        List of insight strings
    """
    lines = ["\n💪  STRENGTH (Fitbod)"]
    
    if fitbod_df is None or fitbod_df.empty:
        lines.append("  • No Fitbod data provided")
        return lines
    
    # Calculate total volume
    total_volume_tonnes = fitbod_df["volume_kg"].sum() / 1000
    lines.append(f"  • Sets logged:      {len(fitbod_df):,}")
    lines.append(f"  • Unique exercises: {fitbod_df['exercise'].nunique()}")
    lines.append(f"  • Total volume:     {total_volume_tonnes:.1f} tonnes")
    
    # Calculate average session volume
    group_col = 'day' if 'day' in fitbod_df.columns else fitbod_df.index
    avg_session_volume = fitbod_df.groupby(group_col)['volume_kg'].sum().mean() / 1000
    lines.append(f"  • Avg session vol:  {avg_session_volume:.2f}t")
    
    # Top 5 PRs by e1RM
    if 'e1rm' in fitbod_df.columns:
        top_prs = (
            fitbod_df.groupby("exercise")["e1rm"]
            .max()
            .sort_values(ascending=False)
            .head(5)
        )
        for exercise, e1rm in top_prs.items():
            lines.append(f"      PR {exercise}: {e1rm:.1f} kg e1RM")
    
    return lines


def generate_training_load_insights(daily_metrics: DailyMetrics, workout_df: Optional[pd.DataFrame] = None, days: int = 365) -> list[str]:
    """Generate insights for training load metrics.
    
    Args:
        daily_metrics: Daily aggregated metrics
        workout_df: Optional workout dataframe with columns: duration_min
        days: Number of days in the reporting period
    
    Returns:
        List of insight strings
    """
    lines = ["\n⚡  TRAINING LOAD"]
    
    # ACWR insights
    acwr_series = daily_metrics.get_metric("acwr")
    if not acwr_series.empty:
        acwr = acwr_series.dropna()
        if len(acwr) > 0:
            overreach_days = (acwr > 1.3).sum()
            optimal_days = ((acwr >= 0.8) & (acwr <= 1.3)).sum()
            
            lines.append(f"  • Avg ACWR:        {acwr.mean():.2f}")
            lines.append(f"  • Days in optimal zone (0.8–1.3): {optimal_days}")
            lines.append(f"  • Days overreaching (>1.3):       {overreach_days}")
    
    # Workout session insights
    if workout_df is not None and not workout_df.empty:
        total_sessions = len(workout_df)
        total_hours = workout_df['duration_min'].sum() / 60
        sessions_per_week = total_sessions / (days / 7)
        
        lines.append(f"  • Total sessions:  {total_sessions}")
        lines.append(f"  • Total time:      {total_hours:.1f} h")
        lines.append(f"  • Frequency:       {sessions_per_week:.1f} sessions/week")
    
    return lines


def generate_insights(
    daily_metrics: DailyMetrics,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
    fitbod_df: Optional[pd.DataFrame] = None,
    workout_df: Optional[pd.DataFrame] = None,
) -> str:
    """Generate comprehensive text insights from daily metrics.
    
    This function analyzes daily health metrics and generates a human-readable
    report with trends, statistics, and recommendations.
    
    Args:
        daily_metrics: Daily aggregated health metrics
        start_date: Start date of the reporting period
        end_date: End date of the reporting period
        fitbod_df: Optional Fitbod workout dataframe
        workout_df: Optional workout dataframe
    
    Returns:
        Multi-line string containing formatted insights
    """
    logger.info("Generating insights from daily metrics")
    days = (end_date - start_date).days + 1
    
    lines = [
        "═" * 68,
        "  APPLE HEALTH + WATCH ULTRA 2 + FITBOD — INSIGHTS REPORT v4",
        "═" * 68,
        f"\nPeriod: {start_date.date()} → {end_date.date()}  ({days} days)\n",
    ]
    
    # Generate insights for each category
    lines.extend(generate_body_composition_insights(daily_metrics))
    lines.extend(generate_sleep_insights(daily_metrics))
    lines.extend(generate_vitals_insights(daily_metrics))
    lines.extend(generate_strength_insights(daily_metrics, fitbod_df))
    lines.extend(generate_training_load_insights(daily_metrics, workout_df, days))
    
    lines.append("\n" + "═" * 68)
    
    insights_text = "\n".join(lines)
    logger.info(f"Insights generated: {len(lines)} lines")
    return insights_text
