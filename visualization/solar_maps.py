"""
Solar irradiance map generation for the solar energy mapping system.

This module provides functions to create color-coded visualizations of solar
irradiance data with appropriate color scales and legends.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap, Normalize
import cartopy.crs as ccrs
from typing import Tuple, Optional, Dict, Any, Union
import logging

from .base_mapping import BaseMapper, create_custom_colormap, validate_extent

logger = logging.getLogger(__name__)


class SolarIrradianceMapper(BaseMapper):
    """
    Specialized mapper for solar irradiance visualization.
    
    Provides functionality to create color-coded maps of solar irradiance
    with appropriate color scales, legends, and geographic context.
    """
    
    def __init__(self, projection: str = 'PlateCarree', figsize: Tuple[float, float] = (14, 10)):
        """
        Initialize the solar irradiance mapper.
        
        Args:
            projection: Cartopy projection name
            figsize: Figure size as (width, height) in inches
        """
        super().__init__(projection, figsize)
        self.irradiance_colormap = self._create_irradiance_colormap()
    
    def _create_irradiance_colormap(self) -> LinearSegmentedColormap:
        """
        Create a custom colormap for solar irradiance visualization.
        
        Returns:
            Custom colormap optimized for solar irradiance data
        """
        # Define colors from low to high irradiance
        colors = [
            '#2c1810',  # Very dark brown (very low)
            '#8B4513',  # Saddle brown (low)
            '#CD853F',  # Peru (medium-low)
            '#DAA520',  # Goldenrod (medium)
            '#FFD700',  # Gold (medium-high)
            '#FFA500',  # Orange (high)
            '#FF4500',  # Orange red (very high)
            '#DC143C'   # Crimson (extremely high)
        ]
        
        return create_custom_colormap(colors, 'solar_irradiance')
    
    def create_irradiance_map(self, 
                             irradiance_data: np.ndarray,
                             lons: np.ndarray,
                             lats: np.ndarray,
                             extent: Tuple[float, float, float, float],
                             title: str = "Solar Irradiance",
                             vmin: Optional[float] = None,
                             vmax: Optional[float] = None,
                             units: str = "W/m²") -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a solar irradiance map.
        
        Args:
            irradiance_data: 2D array of irradiance values
            lons: 1D or 2D array of longitude coordinates
            lats: 1D or 2D array of latitude coordinates
            extent: Map extent as (min_lon, max_lon, min_lat, max_lat)
            title: Map title
            vmin: Minimum value for color scale (auto if None)
            vmax: Maximum value for color scale (auto if None)
            units: Units for the colorbar label
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Validate inputs
        if not validate_extent(extent):
            raise ValueError("Invalid extent provided")
        
        if irradiance_data.shape != lons.shape or irradiance_data.shape != lats.shape:
            if len(lons.shape) == 1 and len(lats.shape) == 1:
                # Create meshgrid if 1D coordinates provided
                lons, lats = np.meshgrid(lons, lats)
            else:
                raise ValueError("Irradiance data and coordinate arrays must have compatible shapes")
        
        # Create base map
        fig, ax = self.create_map(extent, title)
        
        # Set color scale limits
        if vmin is None:
            vmin = np.nanpercentile(irradiance_data, 2)  # 2nd percentile to avoid outliers
        if vmax is None:
            vmax = np.nanpercentile(irradiance_data, 98)  # 98th percentile to avoid outliers
        
        # Create the irradiance plot
        im = ax.pcolormesh(lons, lats, irradiance_data,
                          cmap=self.irradiance_colormap,
                          vmin=vmin, vmax=vmax,
                          transform=ccrs.PlateCarree(),
                          shading='auto')
        
        # Add colorbar
        cbar = self.add_colorbar(im, f'Solar Irradiance ({units})')
        
        # Add statistics text
        self._add_statistics_text(irradiance_data, units)
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        logger.info(f"Created solar irradiance map with range {vmin:.1f}-{vmax:.1f} {units}")
        
        return fig, ax
    
    def create_monthly_irradiance_map(self,
                                     monthly_data: Dict[str, np.ndarray],
                                     lons: np.ndarray,
                                     lats: np.ndarray,
                                     extent: Tuple[float, float, float, float],
                                     title_prefix: str = "Monthly Solar Irradiance",
                                     units: str = "W/m²") -> Dict[str, Tuple[plt.Figure, plt.Axes]]:
        """
        Create monthly solar irradiance maps.
        
        Args:
            monthly_data: Dictionary with month names as keys and irradiance arrays as values
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            title_prefix: Prefix for map titles
            units: Units for the colorbar label
            
        Returns:
            Dictionary of month names to (figure, axes) tuples
        """
        # Calculate global min/max for consistent color scaling
        all_data = np.concatenate([data.flatten() for data in monthly_data.values()])
        global_vmin = np.nanpercentile(all_data, 2)
        global_vmax = np.nanpercentile(all_data, 98)
        
        maps = {}
        
        for month, data in monthly_data.items():
            # Create new mapper instance for each month
            mapper = SolarIrradianceMapper(self.projection_name, self.figsize)
            
            title = f"{title_prefix} - {month}"
            fig, ax = mapper.create_irradiance_map(
                data, lons, lats, extent, title,
                vmin=global_vmin, vmax=global_vmax, units=units
            )
            
            maps[month] = (fig, ax)
        
        logger.info(f"Created {len(monthly_data)} monthly irradiance maps")
        
        return maps
    
    def create_seasonal_irradiance_map(self,
                                      seasonal_data: Dict[str, np.ndarray],
                                      lons: np.ndarray,
                                      lats: np.ndarray,
                                      extent: Tuple[float, float, float, float],
                                      title_prefix: str = "Seasonal Solar Irradiance",
                                      units: str = "W/m²") -> Dict[str, Tuple[plt.Figure, plt.Axes]]:
        """
        Create seasonal solar irradiance maps.
        
        Args:
            seasonal_data: Dictionary with season names as keys and irradiance arrays as values
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            title_prefix: Prefix for map titles
            units: Units for the colorbar label
            
        Returns:
            Dictionary of season names to (figure, axes) tuples
        """
        return self.create_monthly_irradiance_map(
            seasonal_data, lons, lats, extent, title_prefix, units
        )
    
    def create_irradiance_difference_map(self,
                                        data1: np.ndarray,
                                        data2: np.ndarray,
                                        lons: np.ndarray,
                                        lats: np.ndarray,
                                        extent: Tuple[float, float, float, float],
                                        title: str = "Solar Irradiance Difference",
                                        label1: str = "Dataset 1",
                                        label2: str = "Dataset 2",
                                        units: str = "W/m²") -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a map showing the difference between two irradiance datasets.
        
        Args:
            data1: First irradiance dataset
            data2: Second irradiance dataset
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            title: Map title
            label1: Label for first dataset
            label2: Label for second dataset
            units: Units for the colorbar label
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Calculate difference
        difference = data1 - data2
        
        # Create base map
        fig, ax = self.create_map(extent, f"{title} ({label1} - {label2})")
        
        # Create diverging colormap for differences
        diff_colormap = create_custom_colormap([
            '#313695', '#4575b4', '#74add1', '#abd9e9', '#e0f3f8',
            '#ffffff',
            '#fee090', '#fdae61', '#f46d43', '#d73027', '#a50026'
        ], 'difference')
        
        # Set symmetric color scale
        vmax = np.nanpercentile(np.abs(difference), 95)
        vmin = -vmax
        
        # Handle coordinate arrays
        if len(lons.shape) == 1 and len(lats.shape) == 1:
            lons, lats = np.meshgrid(lons, lats)
        
        # Create the difference plot
        im = ax.pcolormesh(lons, lats, difference,
                          cmap=diff_colormap,
                          vmin=vmin, vmax=vmax,
                          transform=ccrs.PlateCarree(),
                          shading='auto')
        
        # Add colorbar
        cbar = self.add_colorbar(im, f'Irradiance Difference ({units})')
        
        # Add zero contour line
        ax.contour(lons, lats, difference, levels=[0], colors='black', 
                  linewidths=1, transform=ccrs.PlateCarree())
        
        # Add statistics
        self._add_difference_statistics_text(difference, units)
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        return fig, ax
    
    def _add_statistics_text(self, data: np.ndarray, units: str):
        """
        Add statistics text box to the map.
        
        Args:
            data: Data array for statistics calculation
            units: Data units
        """
        # Calculate statistics
        valid_data = data[~np.isnan(data)]
        if len(valid_data) == 0:
            return
        
        stats_text = (
            f"Statistics:\n"
            f"Mean: {np.mean(valid_data):.1f} {units}\n"
            f"Std: {np.std(valid_data):.1f} {units}\n"
            f"Min: {np.min(valid_data):.1f} {units}\n"
            f"Max: {np.max(valid_data):.1f} {units}\n"
            f"Valid pixels: {len(valid_data):,}"
        )
        
        # Add text box
        self.ax.text(0.02, 0.98, stats_text,
                    transform=self.ax.transAxes,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                    fontsize=9)
    
    def _add_difference_statistics_text(self, difference: np.ndarray, units: str):
        """
        Add difference statistics text box to the map.
        
        Args:
            difference: Difference array
            units: Data units
        """
        valid_diff = difference[~np.isnan(difference)]
        if len(valid_diff) == 0:
            return
        
        stats_text = (
            f"Difference Statistics:\n"
            f"Mean: {np.mean(valid_diff):.1f} {units}\n"
            f"RMSE: {np.sqrt(np.mean(valid_diff**2)):.1f} {units}\n"
            f"Min: {np.min(valid_diff):.1f} {units}\n"
            f"Max: {np.max(valid_diff):.1f} {units}\n"
            f"Valid pixels: {len(valid_diff):,}"
        )
        
        self.ax.text(0.02, 0.98, stats_text,
                    transform=self.ax.transAxes,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                    fontsize=9)


def create_irradiance_histogram(irradiance_data: np.ndarray,
                               title: str = "Solar Irradiance Distribution",
                               units: str = "W/m²",
                               bins: int = 50,
                               figsize: Tuple[float, float] = (10, 6)) -> Tuple[plt.Figure, plt.Axes]:
    """
    Create a histogram of solar irradiance values.
    
    Args:
        irradiance_data: Array of irradiance values
        title: Plot title
        units: Data units
        bins: Number of histogram bins
        figsize: Figure size
        
    Returns:
        Tuple of (figure, axes) objects
    """
    # Remove NaN values
    valid_data = irradiance_data[~np.isnan(irradiance_data)]
    
    if len(valid_data) == 0:
        raise ValueError("No valid data points found")
    
    # Create figure
    fig, ax = plt.subplots(figsize=figsize)
    
    # Create histogram
    n, bins_edges, patches = ax.hist(valid_data, bins=bins, alpha=0.7, 
                                    color='orange', edgecolor='black')
    
    # Add statistics lines
    mean_val = np.mean(valid_data)
    median_val = np.median(valid_data)
    
    ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, 
              label=f'Mean: {mean_val:.1f} {units}')
    ax.axvline(median_val, color='blue', linestyle='--', linewidth=2, 
              label=f'Median: {median_val:.1f} {units}')
    
    # Formatting
    ax.set_xlabel(f'Solar Irradiance ({units})', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Add statistics text
    stats_text = (
        f"Statistics:\n"
        f"Count: {len(valid_data):,}\n"
        f"Mean: {mean_val:.1f} {units}\n"
        f"Std: {np.std(valid_data):.1f} {units}\n"
        f"Min: {np.min(valid_data):.1f} {units}\n"
        f"Max: {np.max(valid_data):.1f} {units}"
    )
    
    ax.text(0.98, 0.98, stats_text,
           transform=ax.transAxes,
           verticalalignment='top',
           horizontalalignment='right',
           bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
           fontsize=10)
    
    plt.tight_layout()
    
    return fig, ax


def get_irradiance_color_levels(vmin: float, vmax: float, num_levels: int = 10) -> np.ndarray:
    """
    Get appropriate color levels for irradiance visualization.
    
    Args:
        vmin: Minimum irradiance value
        vmax: Maximum irradiance value
        num_levels: Number of color levels
        
    Returns:
        Array of color level values
    """
    return np.linspace(vmin, vmax, num_levels)


def validate_irradiance_data(data: np.ndarray, 
                           min_valid: float = 0.0, 
                           max_valid: float = 1500.0) -> Tuple[bool, str]:
    """
    Validate solar irradiance data for reasonable values.
    
    Args:
        data: Irradiance data array
        min_valid: Minimum valid irradiance value
        max_valid: Maximum valid irradiance value
        
    Returns:
        Tuple of (is_valid, message)
    """
    if data.size == 0:
        return False, "Empty data array"
    
    valid_data = data[~np.isnan(data)]
    
    if len(valid_data) == 0:
        return False, "No valid (non-NaN) data points"
    
    if np.any(valid_data < min_valid):
        return False, f"Data contains values below {min_valid}"
    
    if np.any(valid_data > max_valid):
        return False, f"Data contains values above {max_valid}"
    
    return True, "Data validation passed"