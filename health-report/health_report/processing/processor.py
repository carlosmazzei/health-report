"""Data processor for transforming parsed data into daily metrics.

This module implements the DataProcessor class, which aggregates parsed health data
into daily metrics, computes derived metrics, and calculates rolling averages.
"""

from datetime import datetime, timedelta
from typing import Dict, List

import pandas as pd
import numpy as np

from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.processing.schema import DailyMetrics
from health_report.utils.errors import ProcessingError
from health_report.utils.logging import get_logger

logger = get_logger("Processor")


# Metric aggregation rules
SUM_METRICS = {
    'steps', 'active_cal', 'distance_km', 'flights', 
    'daylight_min', 'mindful_min'
}

MEAN_METRICS = {
    'rhr', 'hrv', 'vo2max', 'wrist_temp_delta', 'hr_recovery', 
    'spo2', 'resp_rate', 'weight_kg', 'body_fat_pct', 'lean_mass_kg',
    'muscle_mass_kg', 'water_pct', 'noise_db', 'walk_steadiness',
    'walk_speed_mps', 'walk_asymmetry', 'walk_dbl_support',
    # Running form metrics
    'run_power_w', 'run_cadence_spm', 'run_stride_m', 
    'run_vert_osc_cm', 'run_gct_ms',
    # Segmental body composition
    'seg_muscle_l_arm', 'seg_muscle_r_arm', 'seg_muscle_trunk',
    'seg_muscle_l_leg', 'seg_muscle_r_leg'
}

# Metrics that should have 7-day rolling averages
ROLLING_METRICS = [
    'rhr', 'hrv', 'vo2max', 'wrist_temp_delta', 'hr_recovery',
    'spo2', 'resp_rate', 'weight_kg', 'body_fat_pct', 'lean_mass_kg',
    'steps', 'active_cal', 'distance_km', 'flights',
    'sleep_total_min', 'sleep_efficiency', 'workout_load'
]


class DataProcessor:
    """Processes parsed data into daily aggregated metrics.
    
    This class transforms raw parsed data (records, sleep, workouts) into a
    structured DataFrame with daily aggregates, derived metrics, and rolling averages.
    
    The processor follows a multi-step pipeline:
    1. Build empty daily dataframe with date index
    2. Aggregate quantity records (sum or mean by metric type)
    3. Aggregate sleep data (assign to wake-up date)
    4. Aggregate workout data (sum by day)
    5. Compute derived metrics (lean mass, ACWR, running form score)
    6. Compute rolling averages (7-day windows)
    
    Attributes:
        start_date: Start date for the daily metrics range
        end_date: End date for the daily metrics range
    
    Example Usage:
        >>> from datetime import datetime
        >>> from health_report.parsers.base import ParsedRecord
        >>> 
        >>> # Create a processor for a date range
        >>> processor = DataProcessor(
        ...     start_date=datetime(2024, 1, 1),
        ...     end_date=datetime(2024, 12, 31)
        ... )
        >>> 
        >>> # Prepare parsed data
        >>> parsed_data = {
        ...     'records': [
        ...         ParsedRecord(
        ...             timestamp=datetime(2024, 1, 15, 8, 0),
        ...             metric_name='rhr',
        ...             value=62.0,
        ...             unit='bpm'
        ...         ),
        ...         ParsedRecord(
        ...             timestamp=datetime(2024, 1, 15, 8, 5),
        ...             metric_name='hrv',
        ...             value=45.0,
        ...             unit='ms'
        ...         ),
        ...     ],
        ...     'sleep': [],
        ...     'workouts': []
        ... }
        >>> 
        >>> # Process the data
        >>> daily_metrics = processor.process(parsed_data)
        >>> 
        >>> # Access the results
        >>> print(f"Date range: {daily_metrics.data.index.min()} to {daily_metrics.data.index.max()}")
        >>> print(f"Available metrics: {list(daily_metrics.data.columns)}")
        >>> 
        >>> # Get specific metrics
        >>> rhr = daily_metrics.get_metric('rhr')
        >>> print(f"Average RHR: {rhr.mean():.1f} bpm")
        >>> 
        >>> # Export to CSV
        >>> daily_metrics.to_csv('output/daily_metrics.csv')
        >>> 
        >>> # Process with multiple sources (conflict resolution)
        >>> parsed_data_multi = [
        ...     {
        ...         'records': [ParsedRecord(...)],
        ...         'sleep': [],
        ...         'workouts': []
        ...     },
        ...     {
        ...         'records': [ParsedRecord(...)],
        ...         'sleep': [],
        ...         'workouts': []
        ...     }
        ... ]
        >>> daily_metrics = processor.process(parsed_data_multi, priorities=['apple_health', 'fitbod'])
    
    Idempotence Property:
        Processing the same input data multiple times produces identical output.
        This ensures reproducibility and makes the processor safe for retries.
        
        >>> result1 = processor.process(parsed_data)
        >>> result2 = processor.process(parsed_data)
        >>> assert result1.data.equals(result2.data)  # Always True
        >>> print(f"Date range: {len(daily_metrics.data)} days")
        >>> print(f"Metrics: {list(daily_metrics.data.columns)}")
        >>> print(f"Average RHR: {daily_metrics.get_metric('rhr').mean():.1f} bpm")
    """
    
    def __init__(self, start_date: datetime, end_date: datetime):
        """Initialize the data processor.
        
        Args:
            start_date: Start date for daily metrics (inclusive)
            end_date: End date for daily metrics (inclusive)
        """
        self.start_date = start_date
        self.end_date = end_date
    
    def process(self, parsed_data: Dict[str, List]) -> DailyMetrics:
        """Process parsed data into daily aggregates.
        
        This is the main entry point that orchestrates all processing steps:
        1. Build empty daily dataframe
        2. Aggregate quantity records
        3. Aggregate sleep data
        4. Aggregate workout data
        5. Compute derived metrics
        6. Compute rolling averages
        
        Args:
            parsed_data: Dictionary with keys:
                - 'records': List[ParsedRecord]
                - 'sleep': List[ParsedSleepRecord]
                - 'workouts': List[ParsedWorkout]
        
        Returns:
            DailyMetrics object with aggregated data
        """
        logger.info("Starting data processing")
        logger.info(
            f"Input data: {len(parsed_data.get('records', []))} records, "
            f"{len(parsed_data.get('sleep', []))} sleep intervals, "
            f"{len(parsed_data.get('workouts', []))} workouts"
        )
        
        # Build daily dataframe
        daily_df = self._build_daily_dataframe()
        logger.info(f"Created daily dataframe with {len(daily_df)} days")
        
        # Aggregate quantity records
        logger.info("Aggregating quantity records...")
        daily_df = self._aggregate_records(daily_df, parsed_data.get('records', []))
        
        # Aggregate sleep data
        logger.info("Aggregating sleep data...")
        daily_df = self._aggregate_sleep(daily_df, parsed_data.get('sleep', []))
        
        # Aggregate workout data
        logger.info("Aggregating workout data...")
        daily_df = self._aggregate_workouts(daily_df, parsed_data.get('workouts', []))
        
        # Compute derived metrics
        logger.info("Computing derived metrics...")
        daily_df = self._compute_derived_metrics(daily_df)
        
        # Compute rolling averages
        logger.info("Computing rolling averages...")
        daily_df = self._compute_rolling_averages(daily_df)
        
        logger.info(f"Processing complete: {len(daily_df.columns)} metrics across {len(daily_df)} days")
        
        return DailyMetrics(data=daily_df)
    
    def process_multi_source(
        self, 
        sources: List[Dict[str, any]]
    ) -> DailyMetrics:
        """Process multiple data sources with priority-based conflict resolution.
        
        When multiple sources provide the same metric for the same day, the source
        with higher priority (lower priority number) wins. Sources are processed
        in order, with earlier sources having higher priority.
        
        Args:
            sources: List of source dictionaries, each containing:
                - 'name': str - Source name (for logging)
                - 'priority': int - Priority (lower = higher priority)
                - 'data': Dict[str, List] - Parsed data with 'records', 'sleep', 'workouts'
        
        Returns:
            DailyMetrics object with merged data from all sources
        """
        logger.info(f"Processing {len(sources)} data sources with priority-based merging")
        
        # Sort sources by priority (lower priority number = higher priority)
        sorted_sources = sorted(sources, key=lambda s: s.get('priority', 999))
        
        # Build daily dataframe
        daily_df = self._build_daily_dataframe()
        logger.info(f"Created daily dataframe with {len(daily_df)} days")
        
        # Track which metrics came from which source for each date
        # This helps with conflict resolution
        metric_sources = {}  # {(date, metric): (source_name, priority)}
        conflict_count = 0
        
        # Process each source in priority order
        for source in sorted_sources:
            source_name = source.get('name', 'unknown')
            source_priority = source.get('priority', 999)
            parsed_data = source.get('data', {})
            
            logger.info(f"Processing source '{source_name}' (priority {source_priority})")
            
            # Process this source's data into a temporary dataframe
            temp_df = self._build_daily_dataframe()
            temp_df = self._aggregate_records(temp_df, parsed_data.get('records', []))
            temp_df = self._aggregate_sleep(temp_df, parsed_data.get('sleep', []))
            temp_df = self._aggregate_workouts(temp_df, parsed_data.get('workouts', []))
            
            # Merge into main dataframe with conflict resolution
            for col in temp_df.columns:
                # Ensure column exists in main dataframe (even if all values are NaN)
                if col not in daily_df.columns:
                    daily_df[col] = pd.Series(dtype=float, index=daily_df.index)
                
                # Get non-NaN values for this column
                non_nan_mask = temp_df[col].notna()
                non_nan_dates = temp_df.index[non_nan_mask]
                
                for date in non_nan_dates:
                    value = temp_df.loc[date, col]
                    
                    # Check if we already have a value for this metric/date
                    key = (date, col)
                    if key in metric_sources:
                        existing_source, existing_priority = metric_sources[key]
                        
                        # Only overwrite if this source has higher priority
                        if source_priority < existing_priority:
                            daily_df.loc[date, col] = value
                            metric_sources[key] = (source_name, source_priority)
                            conflict_count += 1
                            logger.debug(
                                f"Conflict resolved: {col} on {date.date()} - "
                                f"using '{source_name}' over '{existing_source}'"
                            )
                    else:
                        # No existing value, add this one
                        daily_df.loc[date, col] = value
                        metric_sources[key] = (source_name, source_priority)
        
        if conflict_count > 0:
            logger.info(f"Resolved {conflict_count} metric conflicts using priority rules")
        
        # Compute derived metrics
        logger.info("Computing derived metrics...")
        daily_df = self._compute_derived_metrics(daily_df)
        
        # Compute rolling averages
        logger.info("Computing rolling averages...")
        daily_df = self._compute_rolling_averages(daily_df)
        
        logger.info(f"Multi-source processing complete: {len(daily_df.columns)} metrics across {len(daily_df)} days")
        
        return DailyMetrics(data=daily_df)
    
    def _build_daily_dataframe(self) -> pd.DataFrame:
        """Create empty dataframe with daily date index.
        
        Returns:
            DataFrame with date index covering start_date to end_date (inclusive)
        """
        date_range = pd.date_range(
            start=self.start_date.date(),
            end=self.end_date.date(),
            freq='D'
        )
        return pd.DataFrame(index=date_range)
    
    def _aggregate_records(
        self, 
        df: pd.DataFrame, 
        records: List[ParsedRecord]
    ) -> pd.DataFrame:
        """Aggregate quantity records by day.
        
        Applies sum or mean aggregation based on metric type:
        - Sum: steps, calories, distance, etc.
        - Mean: heart rate, HRV, weight, etc.
        
        Args:
            df: Daily dataframe to populate
            records: List of parsed quantity records
        
        Returns:
            DataFrame with aggregated record metrics
        """
        if not records:
            logger.warning("No quantity records to aggregate")
            return df
        
        # Convert records to dataframe
        records_data = []
        for record in records:
            records_data.append({
                'date': record.timestamp.date(),
                'metric': record.metric_name,
                'value': record.value
            })
        
        if not records_data:
            logger.warning("No valid quantity records after filtering")
            return df
        
        records_df = pd.DataFrame(records_data)
        unique_metrics = records_df['metric'].unique()
        logger.info(f"Aggregating {len(unique_metrics)} unique metrics from {len(records_df)} records")
        
        # Group by date and metric, then aggregate
        for metric_name in unique_metrics:
            metric_data = records_df[records_df['metric'] == metric_name]
            
            # Determine aggregation method
            if metric_name in SUM_METRICS:
                aggregated = metric_data.groupby('date')['value'].sum()
            elif metric_name in MEAN_METRICS:
                aggregated = metric_data.groupby('date')['value'].mean()
            else:
                # Default to mean for unknown metrics
                aggregated = metric_data.groupby('date')['value'].mean()
            
            # Convert date index to datetime for alignment
            aggregated.index = pd.to_datetime(aggregated.index)
            
            # Add to dataframe
            df[metric_name] = aggregated
        
        return df
    
    def _aggregate_sleep(
        self, 
        df: pd.DataFrame, 
        sleep: List[ParsedSleepRecord]
    ) -> pd.DataFrame:
        """Aggregate sleep records by day.
        
        Sleep metrics are assigned to the wake-up date (morning after).
        Calculates total time for each sleep stage and computes sleep efficiency.
        
        Args:
            df: Daily dataframe to populate
            sleep: List of parsed sleep records
        
        Returns:
            DataFrame with aggregated sleep metrics
        """
        if not sleep:
            logger.warning("No sleep records to aggregate")
            return df
        
        # Convert sleep records to dataframe
        sleep_data = []
        for record in sleep:
            # Assign to wake-up date (end date)
            wake_date = record.end_time.date()
            sleep_data.append({
                'date': wake_date,
                'stage': record.stage,
                'duration_min': record.duration_min
            })
        
        if not sleep_data:
            logger.warning("No valid sleep records after filtering")
            return df
        
        sleep_df = pd.DataFrame(sleep_data)
        logger.info(f"Aggregating sleep data: {len(sleep_df)} sleep intervals")
        
        # Aggregate by date and stage
        for stage in ['rem', 'core', 'deep', 'awake', 'inbed']:
            stage_data = sleep_df[sleep_df['stage'] == stage]
            if not stage_data.empty:
                aggregated = stage_data.groupby('date')['duration_min'].sum()
                aggregated.index = pd.to_datetime(aggregated.index)
                df[f'sleep_{stage}_min'] = aggregated
        
        # Compute total sleep time (rem + core + deep)
        sleep_stages = ['sleep_rem_min', 'sleep_core_min', 'sleep_deep_min']
        available_stages = [col for col in sleep_stages if col in df.columns]
        if available_stages:
            df['sleep_total_min'] = df[available_stages].sum(axis=1, min_count=1)
        
        # Compute sleep efficiency (total sleep / time in bed)
        if 'sleep_total_min' in df.columns and 'sleep_inbed_min' in df.columns:
            df['sleep_efficiency'] = (
                df['sleep_total_min'] / df['sleep_inbed_min'] * 100
            ).replace([np.inf, -np.inf], np.nan)
        
        return df
    
    def _aggregate_workouts(
        self, 
        df: pd.DataFrame, 
        workouts: List[ParsedWorkout]
    ) -> pd.DataFrame:
        """Aggregate workout records by day.
        
        Sums workout load (active calories) by day for training load calculations.
        
        Args:
            df: Daily dataframe to populate
            workouts: List of parsed workout records
        
        Returns:
            DataFrame with aggregated workout metrics
        """
        if not workouts:
            logger.warning("No workout records to aggregate")
            return df
        
        # Convert workouts to dataframe
        workout_data = []
        for workout in workouts:
            workout_data.append({
                'date': workout.start_time.date(),
                'calories': workout.calories
            })
        
        if not workout_data:
            logger.warning("No valid workout records after filtering")
            return df
        
        workout_df = pd.DataFrame(workout_data)
        logger.info(f"Aggregating workout data: {len(workout_df)} workouts")
        
        # Sum calories by day for workout load
        aggregated = workout_df.groupby('date')['calories'].sum()
        aggregated.index = pd.to_datetime(aggregated.index)
        df['workout_load'] = aggregated
        
        return df
    
    def _compute_derived_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute derived metrics from base metrics.
        
        Derived metrics include:
        - lean_mass_kg: weight_kg * (1 - body_fat_pct)
        - ACWR (Acute:Chronic Workload Ratio):
          * acwr_acute: 7-day average workout load
          * acwr_chronic: 28-day average workout load
          * acwr: acute / chronic ratio
        - run_form_score: Composite running form score (0-100)
        
        Args:
            df: Daily dataframe with base metrics
        
        Returns:
            DataFrame with derived metrics added
        """
        logger.info("Computing derived metrics")
        
        # Compute lean mass
        if 'weight_kg' in df.columns and 'body_fat_pct' in df.columns:
            try:
                # Check for invalid body fat percentages
                invalid_bf = df['body_fat_pct'] > 1.0
                if invalid_bf.any():
                    invalid_dates = df.index[invalid_bf].tolist()
                    raise ProcessingError(
                        metric_name='lean_mass_kg',
                        input_values={
                            'dates': [str(d) for d in invalid_dates[:3]],  # Show first 3
                            'body_fat_pct': df.loc[invalid_dates[0], 'body_fat_pct'] if len(invalid_dates) > 0 else None,
                            'weight_kg': df.loc[invalid_dates[0], 'weight_kg'] if len(invalid_dates) > 0 else None
                        },
                        message=f"Body fat percentage must be between 0 and 1 (found {len(invalid_dates)} invalid values)"
                    )
                
                df['lean_mass_kg'] = df['weight_kg'] * (1 - df['body_fat_pct'])
                logger.info("Computed lean_mass_kg from weight and body fat percentage")
            except ProcessingError:
                raise
            except Exception as e:
                raise ProcessingError(
                    metric_name='lean_mass_kg',
                    input_values={
                        'weight_kg': df['weight_kg'].describe().to_dict() if 'weight_kg' in df.columns else None,
                        'body_fat_pct': df['body_fat_pct'].describe().to_dict() if 'body_fat_pct' in df.columns else None
                    },
                    message=f"Failed to compute lean mass: {str(e)}"
                )
        else:
            logger.warning("Skipping lean_mass_kg computation: missing weight_kg or body_fat_pct")
        
        # Compute ACWR (Acute:Chronic Workload Ratio)
        if 'workout_load' in df.columns:
            try:
                # Acute: 7-day rolling average
                df['acwr_acute'] = df['workout_load'].rolling(
                    window=7, 
                    min_periods=1
                ).mean()
                
                # Chronic: 28-day rolling average
                df['acwr_chronic'] = df['workout_load'].rolling(
                    window=28, 
                    min_periods=1
                ).mean()
                
                # ACWR ratio - check for division by zero
                # Replace inf/-inf with NaN (handled by pandas)
                df['acwr'] = (
                    df['acwr_acute'] / df['acwr_chronic']
                ).replace([np.inf, -np.inf], np.nan)
                
                # Validate ACWR values are reasonable (typically 0.5 to 2.0)
                # Values outside this range might indicate data issues
                if 'acwr' in df.columns:
                    extreme_acwr = (df['acwr'] > 3.0) | (df['acwr'] < 0.1)
                    if extreme_acwr.any() and df['acwr'].notna().any():
                        extreme_dates = df.index[extreme_acwr & df['acwr'].notna()].tolist()
                        if extreme_dates:
                            first_date = extreme_dates[0]
                            # This is a warning, not a fatal error, so we log but don't raise
                            import warnings
                            warnings.warn(
                                f"ACWR values outside typical range (0.5-2.0) detected. "
                                f"Example: date={first_date}, acwr={df.loc[first_date, 'acwr']:.2f}, "
                                f"acute={df.loc[first_date, 'acwr_acute']:.1f}, "
                                f"chronic={df.loc[first_date, 'acwr_chronic']:.1f}"
                            )
                logger.info("Computed ACWR metrics (acute, chronic, ratio)")
            except Exception as e:
                raise ProcessingError(
                    metric_name='acwr',
                    input_values={
                        'workout_load': df['workout_load'].describe().to_dict() if 'workout_load' in df.columns else None,
                        'acwr_acute': df.get('acwr_acute', pd.Series()).describe().to_dict() if 'acwr_acute' in df.columns else None,
                        'acwr_chronic': df.get('acwr_chronic', pd.Series()).describe().to_dict() if 'acwr_chronic' in df.columns else None
                    },
                    message=f"Failed to compute ACWR: {str(e)}"
                )
        else:
            logger.warning("Skipping ACWR computation: missing workout_load data")
        
        # Compute running form score
        # This is a composite score based on running metrics
        # Score components (normalized to 0-100):
        # - Power efficiency
        # - Cadence (optimal ~180 spm)
        # - Low vertical oscillation
        # - Low ground contact time
        running_metrics = [
            'run_power_w', 'run_cadence_spm', 
            'run_vert_osc_cm', 'run_gct_ms'
        ]
        
        if all(metric in df.columns for metric in running_metrics):
            try:
                # Normalize each component (simplified scoring)
                # Cadence: optimal at 180, score decreases with distance from 180
                cadence_score = 100 - np.abs(df['run_cadence_spm'] - 180).clip(0, 50)
                
                # Vertical oscillation: lower is better (typical range 6-13 cm)
                # Score 100 at 6cm, 0 at 13cm
                vert_osc_score = (
                    100 - (df['run_vert_osc_cm'] - 6) * (100 / 7)
                ).clip(0, 100)
                
                # Ground contact time: lower is better (typical range 200-300 ms)
                # Score 100 at 200ms, 0 at 300ms
                gct_score = (
                    100 - (df['run_gct_ms'] - 200) * (100 / 100)
                ).clip(0, 100)
                
                # Composite score (equal weighting)
                df['run_form_score'] = (
                    cadence_score + vert_osc_score + gct_score
                ) / 3
                logger.info("Computed run_form_score from running metrics")
            except Exception as e:
                raise ProcessingError(
                    metric_name='run_form_score',
                    input_values={
                        'run_cadence_spm': df['run_cadence_spm'].describe().to_dict() if 'run_cadence_spm' in df.columns else None,
                        'run_vert_osc_cm': df['run_vert_osc_cm'].describe().to_dict() if 'run_vert_osc_cm' in df.columns else None,
                        'run_gct_ms': df['run_gct_ms'].describe().to_dict() if 'run_gct_ms' in df.columns else None
                    },
                    message=f"Failed to compute running form score: {str(e)}"
                )
        else:
            missing = [m for m in running_metrics if m not in df.columns]
            logger.warning(f"Skipping run_form_score computation: missing {', '.join(missing)}")
        
        return df
    
    def _compute_rolling_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute 7-day rolling averages for specified metrics.
        
        Creates new columns with '_7d' suffix for rolling averages.
        
        Args:
            df: Daily dataframe with metrics
        
        Returns:
            DataFrame with rolling average columns added
        """
        logger.info("Computing 7-day rolling averages")
        computed_count = 0
        
        for metric in ROLLING_METRICS:
            if metric in df.columns:
                df[f'{metric}_7d'] = df[metric].rolling(
                    window=7,
                    min_periods=1
                ).mean()
                computed_count += 1
        
        logger.info(f"Computed rolling averages for {computed_count}/{len(ROLLING_METRICS)} metrics")
        
        return df
