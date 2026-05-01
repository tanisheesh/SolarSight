"""
Cloud cover frequency map generation for the solar energy mapping system.

This module provides functions to create visualizations of cloud cover frequency
data with temporal pattern indicators and appropriate color schemes.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap, Normalize
import cartopy.crs as ccrs
from typing import Tuple, Optional, Dict, Any, List
import logging

from .base_mapping import BaseMapper, create_custom_colormap, validate_extent

logger = logging.getLogger(__name__)


class CloudCoverMapper(BaseMapper):
    """
    Specialized mapper for cloud cover frequency visualization.
    
    Provides functionality to create color-coded maps of cloud cover frequency
    with temporal pattern indicators and appropriate color scales.
    """
    
    def __init__(self, projection: str = 'PlateCarree', figsize: Tuple[float, float] = (14, 10)):
        """
        Initialize the cloud cover mapper.
        
        Args:
            projection: Cartopy projection name
            figsize: Figure size as (width, height) in inches
        """
        super().__init__(projection, figsize)
        self.cloud_colormap = self._create_cloud_colormap()
    
    def _create_cloud_colormap(self) -> LinearSegmentedColormap:
        """
        Create a custom colormap for cloud cover frequency visualization.
        
        Returns:
            Custom colormap optimized for cloud frequency data (0-1 range)
        """
        # Define colors from clear (low cloud frequency) to cloudy (high frequency)
        colors = [
            '#000080',  # Navy blue (clear skies)
            '#0000FF',  # Blue (mostly clear)
            '#4169E1',  # Royal blue (partly cloudy)
            '#87CEEB',  # Sky blue (moderate clouds)
            '#B0C4DE',  # Light steel blue (frequent clouds)
            '#D3D3D3',  # Light gray (very cloudy)
            '#A9A9A9',  # Dark gray (mostly cloudy)
            '#696969'   # Dim gray (always cloudy)
        ]
        
        return create_custom_colormap(colors, 'cloud_frequency')
    
    def create_cloud_frequency_map(self,
                                  cloud_data: np.ndarray,
                                  lons: np.ndarray,
                                  lats: np.ndarray,
                                  extent: Tuple[float, float, float, float],
                                  title: str = "Cloud Cover Frequency",
                                  vmin: Optional[float] = None,
                                  vmax: Optional[float] = None) -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a cloud cover frequency map.
        
        Args:
            cloud_data: 2D array of cloud frequency values (0-1)
            lons: 1D or 2D array of longitude coordinates
            lats: 1D or 2D array of latitude coordinates
            extent: Map extent as (min_lon, max_lon, min_lat, max_lat)
            title: Map title
            vmin: Minimum value for color scale (default: 0)
            vmax: Maximum value for color scale (default: 1)
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Validate inputs
        if not validate_extent(extent):
            raise ValueError("Invalid extent provided")
        
        if cloud_data.shape != lons.shape or cloud_data.shape != lats.shape:
            if len(lons.shape) == 1 and len(lats.shape) == 1:
                # Create meshgrid if 1D coordinates provided
                lons, lats = np.meshgrid(lons, lats)
            else:
                raise ValueError("Cloud data and coordinate arrays must have compatible shapes")
        
        # Create base map
        fig, ax = self.create_map(extent, title)
        
        # Set color scale limits (cloud frequency is typically 0-1)
        if vmin is None:
            vmin = 0.0
        if vmax is None:
            vmax = 1.0
        
        # Create the cloud frequency plot
        im = ax.pcolormesh(lons, lats, cloud_data,
                          cmap=self.cloud_colormap,
                          vmin=vmin, vmax=vmax,
                          transform=ccrs.PlateCarree(),
                          shading='auto')
        
        # Add colorbar
        cbar = self.add_colorbar(im, 'Cloud Cover Frequency')
        
        # Add percentage labels to colorbar
        cbar.ax.set_yticklabels([f'{int(tick*100)}%' for tick in cbar.get_ticks()])
        
        # Add cloud frequency contours
        self._add_cloud_contours(cloud_data, lons, lats)
        
        # Add statistics text
        self._add_cloud_statistics_text(cloud_data)
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        logger.info(f"Created cloud frequency map with range {vmin:.2f}-{vmax:.2f}")
        
        return fig, ax
    
    def create_monthly_cloud_map(self,
                                monthly_data: Dict[str, np.ndarray],
                                lons: np.ndarray,
                                lats: np.ndarray,
                                extent: Tuple[float, float, float, float],
                                title_prefix: str = "Monthly Cloud Cover Frequency") -> Dict[str, Tuple[plt.Figure, plt.Axes]]:
        """
        Create monthly cloud cover frequency maps.
        
        Args:
            monthly_data: Dictionary with month names as keys and cloud frequency arrays as values
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            title_prefix: Prefix for map titles
            
        Returns:
            Dictionary of month names to (figure, axes) tuples
        """
        maps = {}
        
        for month, data in monthly_data.items():
            # Create new mapper instance for each month
            mapper = CloudCoverMapper(self.projection_name, self.figsize)
            
            title = f"{title_prefix} - {month}"
            fig, ax = mapper.create_cloud_frequency_map(
                data, lons, lats, extent, title
            )
            
            maps[month] = (fig, ax)
        
        logger.info(f"Created {len(monthly_data)} monthly cloud frequency maps")
        
        return maps
    
    def create_seasonal_cloud_map(self,
                                 seasonal_data: Dict[str, np.ndarray],
                                 lons: np.ndarray,
                                 lats: np.ndarray,
                                 extent: Tuple[float, float, float, float],
                                 title_prefix: str = "Seasonal Cloud Cover Frequency") -> Dict[str, Tuple[plt.Figure, plt.Axes]]:
        """
        Create seasonal cloud cover frequency maps.
        
        Args:
            seasonal_data: Dictionary with season names as keys and cloud frequency arrays as values
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            title_prefix: Prefix for map titles
            
        Returns:
            Dictionary of season names to (figure, axes) tuples
        """
        return self.create_monthly_cloud_map(
            seasonal_data, lons, lats, extent, title_prefix
        )
    
    def create_cloud_temporal_pattern_map(self,
                                         temporal_data: Dict[str, np.ndarray],
                                         lons: np.ndarray,
                                         lats: np.ndarray,
                                         extent: Tuple[float, float, float, float],
                                         pattern_type: str = "seasonal_variation") -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a map showing temporal patterns in cloud cover.
        
        Args:
            temporal_data: Dictionary with time period names and cloud frequency data
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            pattern_type: Type of pattern ('seasonal_variation', 'monthly_range', etc.)
            
        Returns:
            Tuple of (figure, axes) objects
        """
        if pattern_type == "seasonal_variation":
            return self._create_seasonal_variation_map(temporal_data, lons, lats, extent)
        elif pattern_type == "monthly_range":
            return self._create_monthly_range_map(temporal_data, lons, lats, extent)
        else:
            raise ValueError(f"Unknown pattern type: {pattern_type}")
    
    def _create_seasonal_variation_map(self,
                                      seasonal_data: Dict[str, np.ndarray],
                                      lons: np.ndarray,
                                      lats: np.ndarray,
                                      extent: Tuple[float, float, float, float]) -> Tuple[plt.Figure, plt.Axes]:
        """Create a map showing seasonal variation in cloud cover."""
        # Calculate seasonal variation (standard deviation across seasons)
        data_stack = np.stack(list(seasonal_data.values()), axis=0)
        variation = np.std(data_stack, axis=0)
        
        # Create base map
        fig, ax = self.create_map(extent, "Seasonal Cloud Cover Variation")
        
        # Handle coordinate arrays
        if len(lons.shape) == 1 and len(lats.shape) == 1:
            lons, lats = np.meshgrid(lons, lats)
        
        # Create variation colormap
        variation_colormap = create_custom_colormap([
            '#FFFFCC', '#C7E9B4', '#7FCDBB', '#41B6C4', 
            '#2C7FB8', '#253494', '#081D58'
        ], 'seasonal_variation')
        
        # Create the plot
        im = ax.pcolormesh(lons, lats, variation,
                          cmap=variation_colormap,
                          transform=ccrs.PlateCarree(),
                          shading='auto')
        
        # Add colorbar
        cbar = self.add_colorbar(im, 'Seasonal Variation (Std Dev)')
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        return fig, ax
    
    def _create_monthly_range_map(self,
                                 monthly_data: Dict[str, np.ndarray],
                                 lons: np.ndarray,
                                 lats: np.ndarray,
                                 extent: Tuple[float, float, float, float]) -> Tuple[plt.Figure, plt.Axes]:
        """Create a map showing monthly range in cloud cover."""
        # Calculate monthly range (max - min across months)
        data_stack = np.stack(list(monthly_data.values()), axis=0)
        monthly_range = np.max(data_stack, axis=0) - np.min(data_stack, axis=0)
        
        # Create base map
        fig, ax = self.create_map(extent, "Monthly Cloud Cover Range")
        
        # Handle coordinate arrays
        if len(lons.shape) == 1 and len(lats.shape) == 1:
            lons, lats = np.meshgrid(lons, lats)
        
        # Create range colormap
        range_colormap = create_custom_colormap([
            '#FFF7EC', '#FEE8C8', '#FDD49E', '#FDBB84', 
            '#FC8D59', '#EF6548', '#D7301F', '#990000'
        ], 'monthly_range')
        
        # Create the plot
        im = ax.pcolormesh(lons, lats, monthly_range,
                          cmap=range_colormap,
                          transform=ccrs.PlateCarree(),
                          shading='auto')
        
        # Add colorbar
        cbar = self.add_colorbar(im, 'Monthly Range')
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        return fig, ax
    
    def _add_cloud_contours(self, cloud_data: np.ndarray, lons: np.ndarray, lats: np.ndarray):
        """
        Add cloud frequency contour lines to the map.
        
        Args:
            cloud_data: Cloud frequency data
            lons: Longitude coordinates
            lats: Latitude coordinates
        """
        # Define contour levels
        contour_levels = [0.2, 0.4, 0.6, 0.8]
        
        # Add contour lines
        contours = self.ax.contour(lons, lats, cloud_data,
                                  levels=contour_levels,
                                  colors='white',
                                  linewidths=1,
                                  alpha=0.7,
                                  transform=ccrs.PlateCarree())
        
        # Add contour labels
        self.ax.clabel(contours, inline=True, fontsize=8, fmt='%0.1f')
    
    def _add_cloud_statistics_text(self, cloud_data: np.ndarray):
        """
        Add cloud statistics text box to the map.
        
        Args:
            cloud_data: Cloud frequency data array
        """
        # Calculate statistics
        valid_data = cloud_data[~np.isnan(cloud_data)]
        if len(valid_data) == 0:
            return
        
        mean_freq = np.mean(valid_data)
        std_freq = np.std(valid_data)
        
        # Calculate area percentages for different cloud categories
        clear_area = np.sum(valid_data < 0.3) / len(valid_data) * 100
        moderate_area = np.sum((valid_data >= 0.3) & (valid_data < 0.7)) / len(valid_data) * 100
        cloudy_area = np.sum(valid_data >= 0.7) / len(valid_data) * 100
        
        stats_text = (
            f"Cloud Statistics:\n"
            f"Mean frequency: {mean_freq:.2f} ({mean_freq*100:.0f}%)\n"
            f"Std deviation: {std_freq:.2f}\n"
            f"Clear areas (<30%): {clear_area:.1f}%\n"
            f"Moderate (30-70%): {moderate_area:.1f}%\n"
            f"Cloudy areas (>70%): {cloudy_area:.1f}%\n"
            f"Valid pixels: {len(valid_data):,}"
        )
        
        # Add text box
        self.ax.text(0.02, 0.98, stats_text,
                    transform=self.ax.transAxes,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                    fontsize=9)


def create_cloud_frequency_histogram(cloud_data: np.ndarray,
                                    title: str = "Cloud Cover Frequency Distribution",
                                    bins: int = 50,
                                    figsize: Tuple[float, float] = (10, 6)) -> Tuple[plt.Figure, plt.Axes]:
    """
    Create a histogram of cloud cover frequency values.
    
    Args:
        cloud_data: Array of cloud frequency values (0-1)
        title: Plot title
        bins: Number of histogram bins
        figsize: Figure size
        
    Returns:
        Tuple of (figure, axes) objects
    """
    # Remove NaN values
    valid_data = cloud_data[~np.isnan(cloud_data)]
    
    if len(valid_data) == 0:
        raise ValueError("No valid data points found")
    
    # Create figure
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create histogram
    n, bin_edges, patches = ax.hist(valid_data, bins=bins, alpha=0.7, 
                                   color='skyblue', edgecolor='black')
    
    # Color bars based on cloud frequency ranges
    for i, (patch, edge) in enumerate(zip(patches, bin_edges[:-1])):
        if edge < 0.3:
            patch.set_facecolor('lightblue')  # Clear
        elif edge < 0.7:
            patch.set_facecolor('lightgray')  # Moderate
        else:
            patch.set_facecolor('darkgray')   # Cloudy
    
    # Add statistics lines
    mean_val = np.mean(valid_data)
    median_val = np.median(valid_data)
    
    ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, 
              label=f'Mean: {mean_val:.2f} ({mean_val*100:.0f}%)')
    ax.axvline(median_val, color='blue', linestyle='--', linewidth=2, 
              label=f'Median: {median_val:.2f} ({median_val*100:.0f}%)')
    
    # Add category boundaries
    ax.axvline(0.3, color='orange', linestyle=':', alpha=0.7, 
              label='Clear/Moderate boundary')
    ax.axvline(0.7, color='orange', linestyle=':', alpha=0.7, 
              label='Moderate/Cloudy boundary')
    
    # Formatting
    ax.set_xlabel('Cloud Cover Frequency', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Set x-axis to percentage
    ax.set_xlim(0, 1)
    ax.set_xticks(np.arange(0, 1.1, 0.1))
    ax.set_xticklabels([f'{int(x*100)}%' for x in np.arange(0, 1.1, 0.1)])
    
    # Add statistics text
    clear_pct = np.sum(valid_data < 0.3) / len(valid_data) * 100
    moderate_pct = np.sum((valid_data >= 0.3) & (valid_data < 0.7)) / len(valid_data) * 100
    cloudy_pct = np.sum(valid_data >= 0.7) / len(valid_data) * 100
    
    stats_text = (
        f"Statistics:\n"
        f"Count: {len(valid_data):,}\n"
        f"Mean: {mean_val:.2f} ({mean_val*100:.0f}%)\n"
        f"Std: {np.std(valid_data):.2f}\n"
        f"Clear (<30%): {clear_pct:.1f}%\n"
        f"Moderate (30-70%): {moderate_pct:.1f}%\n"
        f"Cloudy (>70%): {cloudy_pct:.1f}%"
    )
    
    ax.text(0.98, 0.98, stats_text,
           transform=ax.transAxes,
           verticalalignment='top',
           horizontalalignment='right',
           bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
           fontsize=10)
    
    plt.tight_layout()
    
    return fig, ax


def create_cloud_temporal_series_plot(temporal_data: Dict[str, float],
                                     title: str = "Cloud Cover Temporal Pattern",
                                     figsize: Tuple[float, float] = (12, 6)) -> Tuple[plt.Figure, plt.Axes]:
    """
    Create a time series plot of cloud cover frequency.
    
    Args:
        temporal_data: Dictionary with time periods as keys and mean cloud frequency as values
        title: Plot title
        figsize: Figure size
        
    Returns:
        Tuple of (figure, axes) objects
    """
    # Extract time periods and values
    periods = list(temporal_data.keys())
    values = list(temporal_data.values())
    
    # Create figure
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create line plot
    ax.plot(periods, values, marker='o', linewidth=2, markersize=8, 
           color='steelblue', markerfacecolor='orange')
    
    # Fill area under curve
    ax.fill_between(periods, values, alpha=0.3, color='lightblue')
    
    # Add horizontal reference lines
    ax.axhline(0.3, color='green', linestyle='--', alpha=0.7, 
              label='Clear sky threshold (30%)')
    ax.axhline(0.7, color='red', linestyle='--', alpha=0.7, 
              label='Cloudy threshold (70%)')
    
    # Formatting
    ax.set_xlabel('Time Period', fontsize=12)
    ax.set_ylabel('Mean Cloud Cover Frequency', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Set y-axis to percentage
    ax.set_ylim(0, 1)
    ax.set_yticks(np.arange(0, 1.1, 0.1))
    ax.set_yticklabels([f'{int(y*100)}%' for y in np.arange(0, 1.1, 0.1)])
    
    # Rotate x-axis labels if needed
    if len(periods) > 6:
        plt.xticks(rotation=45)
    
    plt.tight_layout()
    
    return fig, ax


def validate_cloud_data(data: np.ndarray) -> Tuple[bool, str]:
    """
    Validate cloud cover frequency data.
    
    Args:
        data: Cloud frequency data array (should be 0-1)
        
    Returns:
        Tuple of (is_valid, message)
    """
    if data.size == 0:
        return False, "Empty data array"
    
    valid_data = data[~np.isnan(data)]
    
    if len(valid_data) == 0:
        return False, "No valid (non-NaN) data points"
    
    if np.any(valid_data < 0):
        return False, "Data contains negative values"
    
    if np.any(valid_data > 1):
        return False, "Data contains values greater than 1"
    
    return True, "Data validation passed"