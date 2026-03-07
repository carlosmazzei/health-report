"""Configuration data classes and schema.

This module defines the configuration structure for the health report system.
All configuration is loaded from YAML files and validated before use.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class DataSourceConfig:
    """Configuration for a data source (Apple Health, Fitbod, etc.)."""
    
    enabled: bool
    path: Optional[str] = None
    zip_path: Optional[str] = None


@dataclass
class DateRangeConfig:
    """Configuration for date range filtering."""
    
    start: str  # ISO format: YYYY-MM-DD
    end: str    # ISO format: YYYY-MM-DD


@dataclass
class OutputConfig:
    """Configuration for output files and directories."""
    
    directory: str
    pdf_filename: str
    csv_exports: List[str] = field(default_factory=list)


@dataclass
class SectionsConfig:
    """Configuration for report sections."""
    
    enabled: List[str] = field(default_factory=list)
    order: Dict[str, int] = field(default_factory=dict)


@dataclass
class VisualizationConfig:
    """Configuration for visualization styling and output."""
    
    dpi: int = 150
    compatibility_mode: bool = False


@dataclass
class LoggingConfig:
    """Configuration for logging behavior."""
    
    level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    file: Optional[str] = None


@dataclass
class Config:
    """Complete configuration for the health report system."""
    
    data_sources: Dict[str, DataSourceConfig]
    date_range: DateRangeConfig
    output: OutputConfig
    sections: SectionsConfig
    visualization: VisualizationConfig
    logging: LoggingConfig
