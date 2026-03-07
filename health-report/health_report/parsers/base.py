"""Base classes and interfaces for data parsers.

This module defines the core data structures and interfaces for parsing health data
from various sources (Apple Health, Fitbod, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class ParsedRecord:
    """Standardized record from any data source.
    
    Represents a single quantity measurement (e.g., heart rate, weight, steps).
    
    Attributes:
        timestamp: When the measurement was taken
        metric_name: Standardized metric name (e.g., "rhr", "hrv", "weight_kg")
        value: Numeric value of the measurement
        unit: Unit of measurement (e.g., "bpm", "ms", "kg")
        metadata: Optional additional data specific to the source
    
    Example Usage:
        >>> from datetime import datetime
        >>> 
        >>> # Create a heart rate record
        >>> hr_record = ParsedRecord(
        ...     timestamp=datetime(2024, 1, 15, 8, 30),
        ...     metric_name='rhr',
        ...     value=62.0,
        ...     unit='bpm',
        ...     metadata={'source': 'Apple Watch', 'device': 'Watch7,1'}
        ... )
        >>> 
        >>> # Create a weight record
        >>> weight_record = ParsedRecord(
        ...     timestamp=datetime(2024, 1, 15, 7, 0),
        ...     metric_name='weight_kg',
        ...     value=75.3,
        ...     unit='kg',
        ...     metadata={'source': 'Withings Scale'}
        ... )
        >>> 
        >>> # Create a steps record
        >>> steps_record = ParsedRecord(
        ...     timestamp=datetime(2024, 1, 15, 23, 59),
        ...     metric_name='steps',
        ...     value=10523.0,
        ...     unit='count'
        ... )
        >>> 
        >>> print(f"{hr_record.metric_name}: {hr_record.value} {hr_record.unit}")
        rhr: 62.0 bpm
    """
    timestamp: datetime
    metric_name: str
    value: float
    unit: str
    metadata: Optional[Dict[str, any]] = None


@dataclass
class ParsedSleepRecord:
    """Sleep-specific record.
    
    Represents a sleep stage interval from sleep tracking data.
    
    Attributes:
        start_time: Sleep stage start time
        end_time: Sleep stage end time
        stage: Sleep stage - one of: 'rem', 'core', 'deep', 'awake', 'inbed'
        duration_min: Duration of this sleep stage in minutes
    
    Example Usage:
        >>> from datetime import datetime
        >>> 
        >>> # Create a deep sleep record
        >>> deep_sleep = ParsedSleepRecord(
        ...     start_time=datetime(2024, 1, 15, 23, 30),
        ...     end_time=datetime(2024, 1, 16, 0, 45),
        ...     stage='deep',
        ...     duration_min=75.0
        ... )
        >>> 
        >>> # Create a REM sleep record
        >>> rem_sleep = ParsedSleepRecord(
        ...     start_time=datetime(2024, 1, 16, 5, 0),
        ...     end_time=datetime(2024, 1, 16, 6, 30),
        ...     stage='rem',
        ...     duration_min=90.0
        ... )
        >>> 
        >>> # Create an awake period
        >>> awake = ParsedSleepRecord(
        ...     start_time=datetime(2024, 1, 16, 3, 15),
        ...     end_time=datetime(2024, 1, 16, 3, 25),
        ...     stage='awake',
        ...     duration_min=10.0
        ... )
        >>> 
        >>> print(f"{deep_sleep.stage}: {deep_sleep.duration_min} minutes")
        deep: 75.0 minutes
    """
    start_time: datetime
    end_time: datetime
    stage: str
    duration_min: float
    
    def __post_init__(self):
        """Validate sleep stage value."""
        valid_stages = {'rem', 'core', 'deep', 'awake', 'inbed'}
        if self.stage not in valid_stages:
            raise ValueError(
                f"Invalid sleep stage '{self.stage}'. "
                f"Must be one of: {', '.join(sorted(valid_stages))}"
            )


@dataclass
class ParsedWorkout:
    """Workout-specific record.
    
    Represents a complete workout session with associated metrics.
    
    Attributes:
        start_time: Workout start time
        workout_type: Type of workout (e.g., "Running", "Strength Training")
        duration_min: Duration in minutes
        calories: Active calories burned during workout
        distance_km: Distance covered (optional, for distance-based workouts)
        stats: Additional workout statistics (HR, power, cadence, etc.)
    
    Example Usage:
        >>> from datetime import datetime
        >>> 
        >>> # Create a running workout
        >>> run = ParsedWorkout(
        ...     start_time=datetime(2024, 1, 15, 6, 30),
        ...     workout_type='Running',
        ...     duration_min=45.0,
        ...     calories=450.0,
        ...     distance_km=8.5,
        ...     stats={
        ...         'avg_hr': 155.0,
        ...         'max_hr': 172.0,
        ...         'avg_pace_min_per_km': 5.29,
        ...         'elevation_gain_m': 120.0
        ...     }
        ... )
        >>> 
        >>> # Create a strength training workout
        >>> strength = ParsedWorkout(
        ...     start_time=datetime(2024, 1, 15, 18, 0),
        ...     workout_type='Strength Training',
        ...     duration_min=60.0,
        ...     calories=320.0,
        ...     stats={
        ...         'avg_hr': 125.0,
        ...         'max_hr': 145.0,
        ...         'exercises': 8
        ...     }
        ... )
        >>> 
        >>> # Create a cycling workout
        >>> cycling = ParsedWorkout(
        ...     start_time=datetime(2024, 1, 16, 7, 0),
        ...     workout_type='Cycling',
        ...     duration_min=90.0,
        ...     calories=680.0,
        ...     distance_km=35.2,
        ...     stats={
        ...         'avg_power_w': 185.0,
        ...         'avg_cadence_rpm': 88.0,
        ...         'avg_speed_kph': 23.5
        ...     }
        ... )
        >>> 
        >>> print(f"{run.workout_type}: {run.distance_km}km in {run.duration_min}min")
        Running: 8.5km in 45.0min
    """
    start_time: datetime
    workout_type: str
    duration_min: float
    calories: float
    distance_km: Optional[float] = None
    stats: Dict[str, float] = field(default_factory=dict)


class DataParser(ABC):
    """Base interface for all data source parsers.
    
    All data source parsers (Apple Health, Fitbod, etc.) must implement this interface
    to ensure consistent data ingestion across the system.
    
    Example Implementation:
        >>> class CustomParser(DataParser):
        ...     def parse(self, source_path, start_date, end_date):
        ...         # Read data from source file
        ...         records = []
        ...         with open(source_path) as f:
        ...             for line in f:
        ...                 # Parse each line and create ParsedRecord
        ...                 record = ParsedRecord(
        ...                     timestamp=datetime.fromisoformat(line['date']),
        ...                     metric_name='heart_rate',
        ...                     value=float(line['value']),
        ...                     unit='bpm'
        ...                 )
        ...                 records.append(record)
        ...         return {'records': records, 'sleep': [], 'workouts': []}
        ...     
        ...     def validate(self, source_path):
        ...         try:
        ...             with open(source_path) as f:
        ...                 # Check file format
        ...                 return (True, None)
        ...         except Exception as e:
        ...             return (False, str(e))
        ...     
        ...     @property
        ...     def supported_metrics(self):
        ...         return ['heart_rate', 'steps', 'calories']
    
    Example Usage:
        >>> from datetime import datetime
        >>> parser = CustomParser()
        >>> 
        >>> # Validate the data source
        >>> is_valid, error = parser.validate('data/health_data.csv')
        >>> if not is_valid:
        ...     print(f"Validation failed: {error}")
        >>> 
        >>> # Parse data for a date range
        >>> start = datetime(2024, 1, 1)
        >>> end = datetime(2024, 12, 31)
        >>> parsed = parser.parse('data/health_data.csv', start, end)
        >>> 
        >>> print(f"Parsed {len(parsed['records'])} records")
        >>> print(f"Supported metrics: {parser.supported_metrics}")
    """
    
    @abstractmethod
    def parse(
        self, 
        source_path: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> Dict[str, List]:
        """Parse data from source file.
        
        Args:
            source_path: Path to the data source file
            start_date: Start date for data extraction (inclusive)
            end_date: End date for data extraction (inclusive)
            
        Returns:
            Dictionary with keys:
                - 'records': List[ParsedRecord] - Quantity measurements
                - 'sleep': List[ParsedSleepRecord] - Sleep stage data
                - 'workouts': List[ParsedWorkout] - Workout sessions
                
        Raises:
            ParseError: If the source file cannot be parsed
        """
        pass
    
    @abstractmethod
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Validate that source file is readable and in expected format.
        
        Args:
            source_path: Path to the data source file
            
        Returns:
            Tuple of (is_valid, error_message)
            - is_valid: True if file is valid, False otherwise
            - error_message: Description of validation error, or None if valid
        """
        pass
    
    @property
    @abstractmethod
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide.
        
        Returns:
            List of standardized metric names (e.g., ["rhr", "hrv", "steps"])
        """
        pass


class ParserRegistry:
    """Registry for data source parsers.
    
    Provides a centralized registry for registering and retrieving data parsers.
    This enables the plugin-based architecture for extensible data sources.
    
    Example Usage:
        >>> from health_report.parsers.apple_health import AppleHealthParser
        >>> from health_report.parsers.fitbod import FitbodParser
        >>> 
        >>> # Create a registry
        >>> registry = ParserRegistry()
        >>> 
        >>> # Register parsers
        >>> registry.register('apple_health', AppleHealthParser())
        >>> registry.register('fitbod', FitbodParser())
        >>> 
        >>> # List available parsers
        >>> print(f"Available parsers: {registry.list_parsers()}")
        Available parsers: ['apple_health', 'fitbod']
        >>> 
        >>> # Retrieve a parser
        >>> parser = registry.get('apple_health')
        >>> if parser:
        ...     print(f"Supported metrics: {parser.supported_metrics}")
        >>> 
        >>> # Check if a parser exists
        >>> if registry.get('garmin') is None:
        ...     print("Garmin parser not registered")
    """
    
    def __init__(self):
        """Initialize an empty parser registry."""
        self._parsers: Dict[str, DataParser] = {}
    
    def register(self, name: str, parser: DataParser):
        """Register a parser with a unique name.
        
        Args:
            name: Unique identifier for the parser (e.g., "apple_health", "fitbod")
            parser: DataParser instance to register
            
        Raises:
            ValueError: If a parser with the same name is already registered
        """
        if name in self._parsers:
            raise ValueError(f"Parser '{name}' is already registered")
        self._parsers[name] = parser
    
    def get(self, name: str) -> Optional[DataParser]:
        """Retrieve a registered parser by name.
        
        Args:
            name: Name of the parser to retrieve
            
        Returns:
            DataParser instance if found, None otherwise
        """
        return self._parsers.get(name)
    
    def list_parsers(self) -> List[str]:
        """List all registered parser names.
        
        Returns:
            List of registered parser names
        """
        return list(self._parsers.keys())
