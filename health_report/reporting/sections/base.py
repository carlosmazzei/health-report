"""Base classes and interfaces for report sections."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from health_report.processing.schema import DailyMetrics
from health_report.visualization.engine import VisualizationEngine


@dataclass
class SectionMetadata:
    """Metadata for a report section.
    
    Defines the properties and dependencies of a report section.
    
    Attributes:
        name: Unique identifier for the section (e.g., 'recovery_dashboard')
        title: Human-readable title for the section
        order: Display order in the report (lower numbers appear first)
        required_metrics: List of metrics that must be present to generate the section
        optional_metrics: List of metrics that enhance the section but aren't required
    
    Example Usage:
        >>> metadata = SectionMetadata(
        ...     name='recovery_dashboard',
        ...     title='Recovery Dashboard',
        ...     order=1,
        ...     required_metrics=['rhr', 'hrv', 'vo2max'],
        ...     optional_metrics=['wrist_temp_delta', 'hr_recovery']
        ... )
        >>> 
        >>> print(f"Section: {metadata.title}")
        >>> print(f"Required: {', '.join(metadata.required_metrics)}")
        >>> print(f"Optional: {', '.join(metadata.optional_metrics)}")
    """
    
    name: str
    title: str
    order: int
    required_metrics: List[str]
    optional_metrics: List[str] = field(default_factory=list)


class ReportSection(ABC):
    """Base interface for report sections.
    
    Report sections are modular components that generate individual pages or
    visualizations for the health report. Each section declares its data
    dependencies and can be independently developed and tested.
    
    Example Implementation:
        >>> from dataclasses import dataclass
        >>> from pathlib import Path
        >>> 
        >>> class CustomSection(ReportSection):
        ...     @property
        ...     def metadata(self):
        ...         return SectionMetadata(
        ...             name='custom_section',
        ...             title='Custom Health Analysis',
        ...             order=10,
        ...             required_metrics=['rhr', 'hrv'],
        ...             optional_metrics=['steps', 'active_cal']
        ...         )
        ...     
        ...     def can_generate(self, daily_metrics, **kwargs):
        ...         # Check if all required metrics are present
        ...         for metric in self.metadata.required_metrics:
        ...             if metric not in daily_metrics.data.columns:
        ...                 return False
        ...             # Check if metric has any non-null values
        ...             if daily_metrics.data[metric].notna().sum() == 0:
        ...                 return False
        ...         return True
        ...     
        ...     def generate(self, daily_metrics, viz_engine, output_dir, **kwargs):
        ...         # Create visualization
        ...         fig, ax = viz_engine.create_figure(
        ...             title='Custom Health Analysis',
        ...             subtitle='Heart Rate and Variability Trends'
        ...         )
        ...         
        ...         # Plot data
        ...         rhr = daily_metrics.get_metric('rhr')
        ...         hrv = daily_metrics.get_metric('hrv')
        ...         ax.plot(rhr.index, rhr.values, label='RHR')
        ...         ax.plot(hrv.index, hrv.values, label='HRV')
        ...         ax.legend()
        ...         
        ...         # Save figure
        ...         output_path = output_dir / 'custom_section.png'
        ...         return viz_engine.save_figure(fig, output_path)
    
    Example Usage:
        >>> from health_report.reporting.generator import SectionRegistry
        >>> from health_report.visualization.engine import VisualizationEngine
        >>> 
        >>> # Register the section
        >>> registry = SectionRegistry()
        >>> section = CustomSection()
        >>> registry.register(section)
        >>> 
        >>> # Check if section can be generated
        >>> if section.can_generate(daily_metrics):
        ...     # Generate the section
        ...     output_path = section.generate(
        ...         daily_metrics=daily_metrics,
        ...         viz_engine=VisualizationEngine(),
        ...         output_dir=Path('output')
        ...     )
        ...     print(f"Section saved to: {output_path}")
        ... else:
        ...     print("Cannot generate section: missing required data")
    """
    
    @property
    @abstractmethod
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        pass
    
    @abstractmethod
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Args:
            daily_metrics: The daily metrics data
            **kwargs: Additional context (e.g., parsed_data for workout details)
            
        Returns:
            True if all required metrics are available, False otherwise
        """
        pass
    
    @abstractmethod
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """
        Generate section visualization.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (e.g., parsed_data for workout details)
            
        Returns:
            Path to generated image file, or None if generation failed
        """
        pass
