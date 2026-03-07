"""Visualization theme and styling configuration."""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class VisualizationConfig:
    """Configuration for visualization styling.
    
    Attributes:
        dpi: Resolution for saved figures (dots per inch)
        figure_width: Default figure width in inches
        figure_height: Default figure height in inches
        color_scheme: Dictionary mapping metric categories to colors
        font_family: Font family for text elements
    """
    dpi: int = 150
    figure_width: float = 11.0
    figure_height: float = 8.5
    color_scheme: Dict[str, str] = field(default_factory=lambda: {
        # Recovery metrics
        'rhr': '#FF6B6B',
        'hrv': '#4ECDC4',
        'vo2max': '#45B7D1',
        'wrist_temp': '#FFA07A',
        'hr_recovery': '#98D8C8',
        
        # Sleep metrics
        'sleep_rem': '#9B59B6',
        'sleep_core': '#3498DB',
        'sleep_deep': '#2C3E50',
        'sleep_awake': '#E74C3C',
        'sleep_efficiency': '#27AE60',
        
        # Training metrics
        'workout_load': '#E67E22',
        'acwr_acute': '#F39C12',
        'acwr_chronic': '#D35400',
        'acwr': '#C0392B',
        
        # Body composition
        'weight': '#34495E',
        'body_fat': '#E74C3C',
        'lean_mass': '#27AE60',
        'muscle_mass': '#16A085',
        
        # Running form
        'run_power': '#E74C3C',
        'run_cadence': '#3498DB',
        'run_stride': '#2ECC71',
        'run_vert_osc': '#F39C12',
        'run_gct': '#9B59B6',
        
        # Wellness
        'spo2': '#3498DB',
        'resp_rate': '#1ABC9C',
        'noise': '#E67E22',
        'daylight': '#F1C40F',
        'mindful': '#9B59B6',
        
        # Default colors
        'primary': '#2C3E50',
        'secondary': '#95A5A6',
        'accent': '#3498DB',
        'trend': '#E74C3C',
        'grid': '#ECF0F1',
    })
    font_family: str = "sans-serif"
    
    def apply_theme(self) -> None:
        """Apply theme settings to matplotlib rcParams."""
        import matplotlib.pyplot as plt
        
        plt.rcParams.update({
            'figure.dpi': self.dpi,
            'figure.figsize': (self.figure_width, self.figure_height),
            'font.family': self.font_family,
            'font.size': 10,
            'axes.titlesize': 14,
            'axes.labelsize': 11,
            'axes.grid': True,
            'axes.axisbelow': True,
            'grid.alpha': 0.3,
            'grid.linestyle': '--',
            'grid.linewidth': 0.5,
            'lines.linewidth': 2,
            'lines.markersize': 6,
            'legend.fontsize': 9,
            'legend.framealpha': 0.9,
            'xtick.labelsize': 9,
            'ytick.labelsize': 9,
        })
    
    def get_color(self, metric_name: str) -> str:
        """Get color for a specific metric.
        
        Args:
            metric_name: Name of the metric
            
        Returns:
            Hex color code, defaults to 'primary' if metric not found
        """
        return self.color_scheme.get(metric_name, self.color_scheme['primary'])
