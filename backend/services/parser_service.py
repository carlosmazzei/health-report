"""Service layer wrapping existing health_report parsers."""

from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd

from health_report.parsers.apple_health import AppleHealthParser
from health_report.parsers.fitbod import FitbodParser
from health_report.processing.processor import DataProcessor
from health_report.processing.schema import DailyMetrics


def parse_and_process(
    zip_path: str,
    start_date: datetime,
    end_date: datetime,
    fitbod_path: Optional[str] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Optional[pd.DataFrame]]:
    """Parse uploaded files and build daily metrics.

    Returns:
        (daily_df, workout_df, fitbod_df) — fitbod_df is None if no Fitbod file.
    """
    sources: List[Dict] = []

    # Parse Apple Health
    apple_parser = AppleHealthParser()
    apple_data = apple_parser.parse(zip_path, start_date, end_date)
    sources.append({
        "name": "apple_health",
        "priority": 1,
        "data": apple_data,
    })

    # Parse Fitbod (optional)
    fitbod_df = None
    if fitbod_path:
        fitbod_parser = FitbodParser()
        fitbod_data = fitbod_parser.parse(fitbod_path, start_date, end_date)
        sources.append({
            "name": "fitbod",
            "priority": 2,
            "data": fitbod_data,
        })
        # Build a convenience DataFrame from Fitbod workouts
        fitbod_df = _build_fitbod_df(fitbod_data)

    # Process into daily metrics
    processor = DataProcessor(start_date, end_date)
    if len(sources) == 1:
        daily_metrics: DailyMetrics = processor.process(sources[0]["data"])
    else:
        daily_metrics: DailyMetrics = processor.process_multi_source(sources)

    # Build workout DataFrame from Apple Health data
    workout_df = _build_workout_df(apple_data)

    return daily_metrics.data, workout_df, fitbod_df


def _build_workout_df(parsed_data: Dict) -> pd.DataFrame:
    """Convert parsed workout records to a DataFrame."""
    workouts = parsed_data.get("workouts", [])
    if not workouts:
        return pd.DataFrame()

    rows = []
    for w in workouts:
        row = {
            "date": w.start_time.strftime("%Y-%m-%d"),
            "type": w.workout_type,
            "duration_min": w.duration_min,
            "calories": w.calories,
            "distance_km": w.distance_km,
        }
        row.update(w.stats)
        rows.append(row)

    return pd.DataFrame(rows)


def _build_fitbod_df(parsed_data: Dict) -> pd.DataFrame:
    """Convert parsed Fitbod records to a DataFrame."""
    workouts = parsed_data.get("workouts", [])
    if not workouts:
        return pd.DataFrame()

    rows = []
    for w in workouts:
        row = {
            "date": w.start_time.strftime("%Y-%m-%d"),
            "type": w.workout_type,
            "duration_min": w.duration_min,
            "calories": w.calories,
        }
        row.update(w.stats)
        rows.append(row)

    return pd.DataFrame(rows)
