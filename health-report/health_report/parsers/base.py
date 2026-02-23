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
