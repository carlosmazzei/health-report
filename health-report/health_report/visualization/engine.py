"""Visualization engine for generating charts and plots."""

from pathlib import Path
from typing import Optional, Tuple
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes

from .theme import VisualizationConfig
from health_report.utils.logging import get_logger

logger = get_logger("Visualization")


class VisualizationEngine:
    """Generates visualizations from processed data.
    
    The engine applies consistent styling and provides utilities for
    creating, styling, and saving figures in multiple formats (PNG, PDF, SVG).
    
    All figures created by the engine follow a consistent theme with:
    - Standard figure sizes
    - Consistent color schemes
    - Clean, minimal styling
    - High-resolution output
    
    Example Usage:
        >>> from pathlib import Path
        >>> import pandas as pd
        >>> from health_report.visualization.theme import VisualizationConfig
        >>> 
        >>> # Create engine with custom config
        >>> config = VisualizationConfig(dpi=300, figure_width=12.0)
        >>> engine = VisualizationEngine(config=config)
        >>> 
        >>> # Create a figure
        >>> fig, ax = engine.create_figure(
        ...     title='Heart Rate Trends',
        ...     subtitle='January 2024'
        ... )
        >>> 
        >>> # Plot some data
        >>> dates = pd.date_range('2024-01-01', '2024-01-31')
        >>> values = [60, 62, 58, 61, 59, 63, 60, ...]
        >>> ax.plot(dates, values, label='RHR', color='#e74c3c')
        >>> ax.set_ylabel('Heart Rate (bpm)')
        >>> ax.legend()
        >>> 
        >>> # Save the figure
        >>> output_path = engine.save_figure(
        ...     fig=fig,
        ...     output_path=Path('output/heart_rate.png')
        ... )
        >>> print(f"Saved to: {output_path}")
        >>> 
        >>> # Save in multiple formats
        >>> engine.save_figure(fig, Path('output/heart_rate.pdf'), format='pdf')
        >>> engine.save_figure(fig, Path('output/heart_rate.svg'), format='svg')
    """
    
    def __init__(self, config: Optional[VisualizationConfig] = None):
        """Initialize the visualization engine.
        
        Args:
            config: Visualization configuration. If None, uses default config.
        """
        self.config = config or VisualizationConfig()
        self._apply_theme()
        logger.info(f"Visualization engine initialized (DPI: {self.config.dpi})")
    
    def _apply_theme(self) -> None:
        """Apply consistent styling to matplotlib."""
        self.config.apply_theme()
    
    def create_figure(
        self, 
        title: str, 
        subtitle: str = "",
        figsize: Optional[Tuple[float, float]] = None
    ) -> Tuple[Figure, Axes]:
        """Create a new figure with standard styling.
        
        Args:
            title: Main title for the figure
            subtitle: Optional subtitle text
            figsize: Optional figure size (width, height) in inches.
                    If None, uses config defaults.
        
        Returns:
            Tuple of (Figure, Axes) objects
        """
        if figsize is None:
            figsize = (self.config.figure_width, self.config.figure_height)
        
        fig, ax = plt.subplots(figsize=figsize)
        
        # Set title with optional subtitle
        if subtitle:
            fig.suptitle(title, fontsize=16, fontweight='bold', y=0.98)
            ax.set_title(subtitle, fontsize=12, pad=10)
        else:
            ax.set_title(title, fontsize=16, fontweight='bold', pad=15)
        
        return fig, ax
    
    def save_figure(
        self, 
        fig: Figure, 
        output_path: Path,
        format: Optional[str] = None
    ) -> Path:
        """Save figure to file.
        
        Supports multiple output formats: PNG, PDF, SVG. The format is
        automatically detected from the file extension if not specified.
        
        Args:
            fig: The matplotlib Figure to save
            output_path: Path where the figure should be saved
            format: Optional format override ('png', 'pdf', 'svg').
                   If None, format is inferred from output_path extension.
        
        Returns:
            Path to the saved file
        
        Example:
            >>> fig, ax = engine.create_figure('My Chart')
            >>> ax.plot([1, 2, 3], [4, 5, 6])
            >>> 
            >>> # Save as PNG (default)
            >>> engine.save_figure(fig, Path('chart.png'))
            >>> 
            >>> # Save as PDF
            >>> engine.save_figure(fig, Path('chart.pdf'))
            >>> 
            >>> # Save as SVG
            >>> engine.save_figure(fig, Path('chart.svg'))
            >>> 
            >>> # Override format
            >>> engine.save_figure(fig, Path('chart.img'), format='png')
        """
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Determine format
        if format is None:
            format = output_path.suffix.lstrip('.')
        
        # Save with appropriate settings
        fig.savefig(
            output_path,
            format=format,
            dpi=self.config.dpi,
            bbox_inches='tight',
            facecolor='white',
            edgecolor='none'
        )
        
        logger.info(f"Saved figure to {output_path}")
        plt.close(fig)
        
        return output_path
