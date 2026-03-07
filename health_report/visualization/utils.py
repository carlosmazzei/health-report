"""Common plotting utilities for visualizations."""

from typing import Optional
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from scipy import stats


def scatter_line(
    ax: Axes,
    data: pd.Series,
    color: str,
    label: str = "",
    marker: str = 'o',
    alpha: float = 0.6,
    show_trend: bool = True,
    trend_color: Optional[str] = None
) -> None:
    """Plot scatter with optional trend line.
    
    Args:
        ax: Matplotlib axes to plot on
        data: Time series data (index should be dates)
        color: Color for scatter points
        label: Label for the legend
        marker: Marker style for scatter points
        alpha: Transparency for scatter points
        show_trend: Whether to show trend line
        trend_color: Color for trend line. If None, uses same as scatter.
    """
    # Remove NaN values
    clean_data = data.dropna()
    
    if len(clean_data) == 0:
        return
    
    # Convert dates to numeric for plotting
    x = pd.to_datetime(clean_data.index)
    y = clean_data.values
    
    # Plot scatter
    ax.scatter(x, y, color=color, label=label, marker=marker, alpha=alpha, s=30)
    
    # Add trend line if requested
    if show_trend and len(clean_data) >= 2:
        # Convert dates to ordinal for linear regression
        x_numeric = np.array([d.toordinal() for d in x])
        
        # Calculate linear regression
        slope, intercept, r_value, p_value, std_err = stats.linregress(x_numeric, y)
        
        # Generate trend line
        trend_y = slope * x_numeric + intercept
        
        # Plot trend line
        if trend_color is None:
            trend_color = color
        
        ax.plot(x, trend_y, color=trend_color, linestyle='--', 
                linewidth=2, alpha=0.8, label=f'{label} Trend' if label else 'Trend')


def annotate_trend(
    ax: Axes,
    data: pd.Series,
    color: str,
    unit: str = "",
    position: str = 'top-right',
    fontsize: int = 10
) -> None:
    """Add trend annotation to plot.
    
    Calculates the trend (slope) and annotates the plot with the
    change over the time period.
    
    Args:
        ax: Matplotlib axes to annotate
        data: Time series data (index should be dates)
        color: Color for annotation text
        unit: Unit of measurement for the metric
        position: Position for annotation ('top-right', 'top-left', 'bottom-right', 'bottom-left')
        fontsize: Font size for annotation text
    """
    # Remove NaN values
    clean_data = data.dropna()
    
    if len(clean_data) < 2:
        return
    
    # Convert dates to numeric for regression
    x = pd.to_datetime(clean_data.index)
    x_numeric = np.array([d.toordinal() for d in x])
    y = clean_data.values
    
    # Calculate linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(x_numeric, y)
    
    # Calculate total change over the period
    first_value = y[0]
    last_value = y[-1]
    total_change = last_value - first_value
    percent_change = (total_change / first_value * 100) if first_value != 0 else 0
    
    # Format annotation text
    sign = '+' if total_change >= 0 else ''
    if unit:
        annotation = f'{sign}{total_change:.1f} {unit}\n({sign}{percent_change:.1f}%)'
    else:
        annotation = f'{sign}{total_change:.1f}\n({sign}{percent_change:.1f}%)'
    
    # Determine position
    position_map = {
        'top-right': (0.95, 0.95),
        'top-left': (0.05, 0.95),
        'bottom-right': (0.95, 0.05),
        'bottom-left': (0.05, 0.05),
    }
    
    x_pos, y_pos = position_map.get(position, (0.95, 0.95))
    ha = 'right' if x_pos > 0.5 else 'left'
    va = 'top' if y_pos > 0.5 else 'bottom'
    
    # Add annotation
    ax.text(
        x_pos, y_pos,
        annotation,
        transform=ax.transAxes,
        fontsize=fontsize,
        color=color,
        ha=ha,
        va=va,
        bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8, edgecolor=color)
    )


def format_date_axis(ax: Axes, data: pd.Series) -> None:
    """Format x-axis for date display.
    
    Args:
        ax: Matplotlib axes to format
        data: Time series data (used to determine date range)
    """
    import matplotlib.dates as mdates
    
    # Remove NaN values
    clean_data = data.dropna()
    
    if len(clean_data) == 0:
        return
    
    # Determine appropriate date format based on data range
    date_range = (clean_data.index[-1] - clean_data.index[0]).days
    
    if date_range <= 31:
        # Daily format for month or less
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=7))
    elif date_range <= 180:
        # Weekly format for up to 6 months
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    else:
        # Monthly format for longer periods
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
    
    # Rotate labels for better readability
    ax.tick_params(axis='x', rotation=45)


def add_reference_line(
    ax: Axes,
    value: float,
    label: str = "",
    color: str = 'gray',
    linestyle: str = '--',
    alpha: float = 0.5
) -> None:
    """Add a horizontal reference line to the plot.
    
    Args:
        ax: Matplotlib axes to add line to
        value: Y-value for the reference line
        label: Label for the line
        color: Line color
        linestyle: Line style
        alpha: Line transparency
    """
    ax.axhline(y=value, color=color, linestyle=linestyle, 
               linewidth=1.5, alpha=alpha, label=label)
