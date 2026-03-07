"""Example Garmin Connect data parser.

This is a complete example implementation showing how to create a custom parser
for a new data source. This parser demonstrates:

- Parsing JSON export data
- Handling multiple metric types
- Converting sleep data
- Processing workout sessions
- Error handling and validation
- Unit conversion

Use this as a template for creating your own custom parsers.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from health_report.parsers.base import (
    DataParser,
    ParsedRecord,
    ParsedSleepRecord,
    ParsedWorkout,
)
from health_report.parsers.utils import (
    validate_numeric,
    validate_date_range,
)
from health_report.utils.errors import ParseError
from health_report.utils.logging import get_logger

logger = get_logger("Parser.Garmin")


# Map Garmin metric names to standardized names
# Format: "garmin_field_name": ("metric_name", "unit")
GARMIN_METRIC_MAP = {
    # Vitals
    'restingHeartRate': ('rhr', 'bpm'),
    'heartRateVariability': ('hrv', 'ms'),
    'vo2Max': ('vo2max', 'ml/kg/min'),
    'respiratoryRate': ('resp_rate', 'breaths/min'),
    'spo2': ('spo2', 'percent'),
    
    # Body composition
    'bodyWeight': ('weight_kg', 'kg'),
    'bodyFat': ('body_fat_pct', 'percent'),
    'bodyMassIndex': ('bmi', 'count'),
    'muscleMass': ('muscle_mass_kg', 'kg'),
    'boneMass': ('bone_mass_kg', 'kg'),
    'bodyWater': ('water_pct', 'percent'),
    
    # Activity
    'steps': ('steps', 'count'),
    'activeCalories': ('active_cal', 'kcal'),
    'distance': ('distance_km', 'km'),
    'floorsClimbed': ('flights', 'count'),
    
    # Stress and recovery
    'stressLevel': ('stress_level', 'count'),
    'bodyBattery': ('body_battery', 'count'),
}

# Map Garmin sleep stage names to standardized names
GARMIN_SLEEP_STAGE_MAP = {
    'rem': 'rem',
    'deep': 'deep',
    'light': 'core',
    'awake': 'awake',
}

# Map Garmin activity types to standardized workout types
GARMIN_ACTIVITY_TYPE_MAP = {
    'running': 'Running',
    'cycling': 'Cycling',
    'swimming': 'Swimming',
    'walking': 'Walking',
    'hiking': 'Hiking',
    'strength_training': 'Strength Training',
    'cardio': 'Cardio',
    'yoga': 'Yoga',
    'pilates': 'Pilates',
    'elliptical': 'Elliptical',
    'rowing': 'Rowing',
    'other': 'Other',
}


class GarminParser(DataParser):
    """Parser for Garmin Connect export data.
    
    This parser demonstrates how to implement a custom data source parser.
    It handles JSON export files from Garmin Connect and extracts:
    
    - Daily health metrics (heart rate, steps, calories, etc.)
    - Sleep stage data with REM, deep, light, and awake stages
    - Workout sessions with detailed statistics
    
    Data Format:
        The parser expects JSON files in the following format:
        
        {
            "dailyMetrics": [
                {
                    "date": "2024-01-15T00:00:00",
                    "restingHeartRate": 62,
                    "steps": 10523,
                    "activeCalories": 450,
                    ...
                }
            ],
            "sleepData": [
                {
                    "date": "2024-01-15",
                    "stages": [
                        {
                            "stage": "deep",
                            "startTime": "2024-01-14T23:30:00",
                            "endTime": "2024-01-15T00:45:00"
                        },
                        ...
                    ]
                }
            ],
            "activities": [
                {
                    "startTime": "2024-01-15T06:30:00",
                    "activityType": "running",
                    "duration": 2700,
                    "calories": 450,
                    "distance": 8.5,
                    "avgHeartRate": 155,
                    ...
                }
            ]
        }
    
    Example Usage:
        >>> from datetime import datetime
        >>> parser = GarminParser()
        >>> 
        >>> # Validate the data file
        >>> is_valid, error = parser.validate('garmin_export.json')
        >>> if not is_valid:
        ...     print(f"Validation failed: {error}")
        >>> 
        >>> # Parse data for a date range
        >>> result = parser.parse(
        ...     'garmin_export.json',
        ...     datetime(2024, 1, 1),
        ...     datetime(2024, 12, 31)
        ... )
        >>> 
        >>> print(f"Parsed {len(result['records'])} records")
        >>> print(f"Parsed {len(result['sleep'])} sleep intervals")
        >>> print(f"Parsed {len(result['workouts'])} workouts")
    """
    
    def __init__(self):
        """Initialize the Garmin parser."""
        pass
    
    def parse(
        self,
        source_path: str,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, List]:
        """Parse Garmin data from JSON file.
        
        Args:
            source_path: Path to JSON export file
            start_date: Start date for data extraction (inclusive)
            end_date: End date for data extraction (inclusive)
            
        Returns:
            Dictionary with keys:
                - 'records': List[ParsedRecord] - Daily health metrics
                - 'sleep': List[ParsedSleepRecord] - Sleep stage data
                - 'workouts': List[ParsedWorkout] - Workout sessions
                
        Raises:
            ParseError: If the file cannot be parsed
        """
        # Validate date range
        validate_date_range(start_date, end_date, source_path, 0)
        
        # Check file exists
        path = Path(source_path)
        if not path.exists():
            logger.error(f"File not found: {source_path}")
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        
        logger.info(f"Starting Garmin parsing from {path.name}")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        
        print(f"⌚ Parsing Garmin data from {path.name}...")
        
        # Load JSON data
        try:
            with open(source_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            raise ParseError(source_path, 0, f"Invalid JSON format: {e}")
        except Exception as e:
            logger.error(f"Error reading file: {e}")
            raise ParseError(source_path, 0, f"Error reading file: {e}")
        
        # Parse different data types
        records = self._parse_daily_metrics(data, start_date, end_date, source_path)
        sleep_records = self._parse_sleep_data(data, start_date, end_date, source_path)
        workouts = self._parse_activities(data, start_date, end_date, source_path)
        
        logger.info(
            f"Parsing complete: {len(records):,} records, "
            f"{len(sleep_records):,} sleep intervals, "
            f"{len(workouts):,} workouts"
        )
        print(
            f"✅ Done. Parsed {len(records):,} records, "
            f"{len(sleep_records):,} sleep intervals, "
            f"{len(workouts):,} workouts"
        )
        
        return {
            'records': records,
            'sleep': sleep_records,
            'workouts': workouts,
        }
    
    def _parse_daily_metrics(
        self,
        data: Dict,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> List[ParsedRecord]:
        """Parse daily health metrics from Garmin data.
        
        Args:
            data: Parsed JSON data
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            List of ParsedRecord objects
        """
        records = []
        
        daily_metrics = data.get('dailyMetrics', [])
        
        for entry in daily_metrics:
            try:
                # Parse timestamp
                date_str = entry.get('date', '')
                if not date_str:
                    continue
                
                # Handle timezone if present
                if 'Z' in date_str or '+' in date_str:
                    timestamp = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                    timestamp = timestamp.replace(tzinfo=None)
                else:
                    timestamp = datetime.fromisoformat(date_str)
                
                # Check date range
                if not (start_date <= timestamp <= end_date):
                    continue
                
                # Parse each metric
                for garmin_field, (metric_name, unit) in GARMIN_METRIC_MAP.items():
                    if garmin_field not in entry:
                        continue
                    
                    raw_value = entry[garmin_field]
                    if raw_value is None:
                        continue
                    
                    # Validate and convert value
                    try:
                        value = validate_numeric(
                            raw_value,
                            metric_name,
                            source_file,
                            0,
                            allow_negative=False
                        )
                        
                        # Normalize units
                        value = self._normalize_value(metric_name, value, unit)
                        
                        records.append(ParsedRecord(
                            timestamp=timestamp,
                            metric_name=metric_name,
                            value=value,
                            unit=unit,
                            metadata={
                                'source': 'Garmin Connect',
                                'original_field': garmin_field
                            }
                        ))
                    
                    except (ValueError, TypeError):
                        # Skip invalid values
                        continue
            
            except (ValueError, KeyError) as e:
                # Skip invalid entries
                logger.warning(f"Skipped invalid daily metric entry: {e}")
                continue
        
        return records
    
    def _parse_sleep_data(
        self,
        data: Dict,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> List[ParsedSleepRecord]:
        """Parse sleep stage data from Garmin data.
        
        Args:
            data: Parsed JSON data
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            List of ParsedSleepRecord objects
        """
        sleep_records = []
        
        sleep_data = data.get('sleepData', [])
        
        for sleep_session in sleep_data:
            try:
                stages = sleep_session.get('stages', [])
                
                for stage_entry in stages:
                    # Parse timestamps
                    start_str = stage_entry.get('startTime', '')
                    end_str = stage_entry.get('endTime', '')
                    
                    if not start_str or not end_str:
                        continue
                    
                    # Handle timezone if present
                    if 'Z' in start_str or '+' in start_str:
                        dt_start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
                        dt_start = dt_start.replace(tzinfo=None)
                    else:
                        dt_start = datetime.fromisoformat(start_str)
                    
                    if 'Z' in end_str or '+' in end_str:
                        dt_end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
                        dt_end = dt_end.replace(tzinfo=None)
                    else:
                        dt_end = datetime.fromisoformat(end_str)
                    
                    # Check date range
                    if not (start_date <= dt_start <= end_date):
                        continue
                    
                    # Map sleep stage
                    garmin_stage = stage_entry.get('stage', '').lower()
                    stage = GARMIN_SLEEP_STAGE_MAP.get(garmin_stage, 'core')
                    
                    # Calculate duration
                    duration_min = (dt_end - dt_start).total_seconds() / 60.0
                    
                    sleep_records.append(ParsedSleepRecord(
                        start_time=dt_start,
                        end_time=dt_end,
                        stage=stage,
                        duration_min=duration_min
                    ))
            
            except (ValueError, KeyError) as e:
                # Skip invalid sleep sessions
                logger.warning(f"Skipped invalid sleep session: {e}")
                continue
        
        return sleep_records
    
    def _parse_activities(
        self,
        data: Dict,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> List[ParsedWorkout]:
        """Parse workout/activity data from Garmin data.
        
        Args:
            data: Parsed JSON data
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            List of ParsedWorkout objects
        """
        workouts = []
        
        activities = data.get('activities', [])
        
        for activity in activities:
            try:
                # Parse timestamp
                start_str = activity.get('startTime', '')
                if not start_str:
                    continue
                
                # Handle timezone if present
                if 'Z' in start_str or '+' in start_str:
                    dt_start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
                    dt_start = dt_start.replace(tzinfo=None)
                else:
                    dt_start = datetime.fromisoformat(start_str)
                
                # Check date range
                if not (start_date <= dt_start <= end_date):
                    continue
                
                # Parse activity type
                garmin_type = activity.get('activityType', '').lower()
                workout_type = GARMIN_ACTIVITY_TYPE_MAP.get(garmin_type, 'Other')
                
                # Parse basic metrics
                duration_s = validate_numeric(
                    activity.get('duration', 0),
                    'duration',
                    source_file,
                    0,
                    allow_negative=False
                )
                duration_min = duration_s / 60.0
                
                calories = validate_numeric(
                    activity.get('calories', 0),
                    'calories',
                    source_file,
                    0,
                    allow_negative=False
                )
                
                distance_km = activity.get('distance')
                if distance_km is not None:
                    distance_km = validate_numeric(
                        distance_km,
                        'distance',
                        source_file,
                        0,
                        allow_negative=False
                    )
                
                # Parse additional statistics
                stats = {}
                
                if 'avgHeartRate' in activity:
                    stats['hr_avg'] = float(activity['avgHeartRate'])
                
                if 'maxHeartRate' in activity:
                    stats['hr_max'] = float(activity['maxHeartRate'])
                
                if 'avgPower' in activity:
                    stats['avg_power_w'] = float(activity['avgPower'])
                
                if 'avgCadence' in activity:
                    stats['avg_cadence'] = float(activity['avgCadence'])
                
                if 'elevationGain' in activity:
                    stats['elev_gain_m'] = float(activity['elevationGain'])
                
                if 'avgSpeed' in activity:
                    stats['avg_speed_mps'] = float(activity['avgSpeed'])
                
                if 'trainingEffect' in activity:
                    stats['training_effect'] = float(activity['trainingEffect'])
                
                workouts.append(ParsedWorkout(
                    start_time=dt_start,
                    workout_type=workout_type,
                    duration_min=duration_min,
                    calories=calories,
                    distance_km=distance_km,
                    stats=stats
                ))
            
            except (ValueError, KeyError, TypeError) as e:
                # Skip invalid activities
                logger.warning(f"Skipped invalid activity: {e}")
                continue
        
        return workouts
    
    def _normalize_value(self, metric_name: str, value: float, unit: str) -> float:
        """Normalize value to standard unit.
        
        Args:
            metric_name: Name of the metric
            value: Original value
            unit: Original unit
            
        Returns:
            Normalized value in standard unit
        """
        # Convert percentage from 0-100 to 0-1 if needed
        if metric_name in ('body_fat_pct', 'water_pct', 'spo2') and value > 1:
            return value / 100.0
        
        return value
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Validate that source file is readable and in expected format.
        
        Args:
            source_path: Path to JSON file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        path = Path(source_path)
        
        # Check file exists
        if not path.exists():
            return False, f"File not found: {source_path}"
        
        # Check file extension
        if path.suffix.lower() != '.json':
            return False, f"Invalid file type: {path.suffix}. Expected .json"
        
        # Check JSON structure
        try:
            with open(source_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check for expected top-level keys
            if not isinstance(data, dict):
                return False, "JSON root must be an object"
            
            # Check for at least one expected data section
            has_data = any(
                key in data
                for key in ['dailyMetrics', 'sleepData', 'activities']
            )
            
            if not has_data:
                return False, (
                    "JSON file missing expected sections. "
                    "Expected at least one of: dailyMetrics, sleepData, activities"
                )
        
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON format: {e}"
        except Exception as e:
            return False, f"Error reading file: {e}"
        
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide.
        
        Returns:
            List of standardized metric names
        """
        # Extract metric names from GARMIN_METRIC_MAP
        metrics = [metric_name for metric_name, _ in GARMIN_METRIC_MAP.values()]
        return sorted(set(metrics))


# Example usage and testing
if __name__ == '__main__':
    """
    Example usage of the Garmin parser.
    
    This demonstrates how to use the parser with sample data.
    """
    
    # Create sample data file
    sample_data = {
        'dailyMetrics': [
            {
                'date': '2024-01-15T00:00:00',
                'restingHeartRate': 62,
                'heartRateVariability': 45,
                'vo2Max': 52.5,
                'steps': 10523,
                'activeCalories': 450,
                'distance': 8.5,
                'bodyWeight': 75.3,
                'bodyFat': 15.2,
            },
            {
                'date': '2024-01-16T00:00:00',
                'restingHeartRate': 61,
                'heartRateVariability': 48,
                'steps': 12045,
                'activeCalories': 520,
            }
        ],
        'sleepData': [
            {
                'date': '2024-01-15',
                'stages': [
                    {
                        'stage': 'deep',
                        'startTime': '2024-01-14T23:30:00',
                        'endTime': '2024-01-15T00:45:00'
                    },
                    {
                        'stage': 'light',
                        'startTime': '2024-01-15T00:45:00',
                        'endTime': '2024-01-15T02:15:00'
                    },
                    {
                        'stage': 'rem',
                        'startTime': '2024-01-15T02:15:00',
                        'endTime': '2024-01-15T03:30:00'
                    }
                ]
            }
        ],
        'activities': [
            {
                'startTime': '2024-01-15T06:30:00',
                'activityType': 'running',
                'duration': 2700,  # 45 minutes in seconds
                'calories': 450,
                'distance': 8.5,
                'avgHeartRate': 155,
                'maxHeartRate': 172,
                'avgPower': 245,
                'elevationGain': 120
            }
        ]
    }
    
    # Save sample data to file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(sample_data, f, indent=2)
        temp_path = f.name
    
    print(f"Created sample data file: {temp_path}")
    
    # Create parser and validate
    parser = GarminParser()
    is_valid, error = parser.validate(temp_path)
    
    if is_valid:
        print("✅ Validation passed")
    else:
        print(f"❌ Validation failed: {error}")
        exit(1)
    
    # Parse data
    result = parser.parse(
        temp_path,
        datetime(2024, 1, 1),
        datetime(2024, 12, 31)
    )
    
    # Display results
    print(f"\n📊 Parsing Results:")
    print(f"  Records: {len(result['records'])}")
    print(f"  Sleep intervals: {len(result['sleep'])}")
    print(f"  Workouts: {len(result['workouts'])}")
    
    print(f"\n📈 Sample Records:")
    for record in result['records'][:5]:
        print(f"  {record.timestamp.date()} - {record.metric_name}: {record.value} {record.unit}")
    
    print(f"\n😴 Sample Sleep Intervals:")
    for sleep in result['sleep'][:3]:
        print(f"  {sleep.start_time} - {sleep.stage}: {sleep.duration_min:.1f} min")
    
    print(f"\n🏃 Sample Workouts:")
    for workout in result['workouts']:
        print(f"  {workout.start_time} - {workout.workout_type}: {workout.duration_min:.1f} min, {workout.calories:.0f} cal")
    
    # Clean up
    import os
    os.unlink(temp_path)
    print(f"\n🧹 Cleaned up sample data file")
