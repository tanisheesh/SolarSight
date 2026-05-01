"""
Base mapping functions for geographic visualization using matplotlib and cartopy.

This module provides core functionality for creating geographic maps with proper
projections, coordinate handling, and reference features for the solar energy
mapping system.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER
import cartopy.io.img_tiles as cimgt
from typing import Tuple, Optional, Dict, Any, List, Union
import logging

logger = logging.getLogger(__name__)


class BaseMapper:
    """
    Base class for creating geographic maps with cartopy and matplotlib.
    
    Provides common functionality for projection handling, coordinate systems,
    and geographic reference features.
    """
    
    def __init__(self, projection: str = 'PlateCarree', figsize: Tuple[float, float] = (12, 8)):
        """
        Initialize the base mapper.
        
        Args:
            projection: Cartopy projection name (default: 'PlateCarree')
            figsize: Figure size as (width, height) in inches
        """
        self.projection_name = projection
        self.figsize = figsize
        self.projection = self._get_projection(projection)
        self.fig = None
        self.ax = None
        
    def _get_projection(self, projection_name: str) -> ccrs.Projection:
        """
        Get cartopy projection object from name.
        
        Args:
            projection_name: Name of the projection
            
        Returns:
            Cartopy projection object
        """
        projections = {
            'PlateCarree': ccrs.PlateCarree(),
            'Mercator': ccrs.Mercator(),
            'Robinson': ccrs.Robinson(),
            'Mollweide': ccrs.Mollweide(),
            'Orthographic': ccrs.Orthographic(),
            'LambertConformal': ccrs.LambertConformal()
        }
        
        if projection_name not in projections:
            logger.warning(f"Unknown projection '{projection_name}', using PlateCarree")
            return ccrs.PlateCarree()
            
        return projections[projection_name]
    
    def create_map(self, extent: Tuple[float, float, float, float], 
                   title: str = "") -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a base map with geographic features.
        
        Args:
            extent: Map extent as (min_lon, max_lon, min_lat, max_lat)
            title: Map title
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Create figure and axes
        self.fig, self.ax = plt.subplots(
            figsize=self.figsize,
            subplot_kw={'projection': self.projection}
        )
        
        # Set map extent
        self.ax.set_extent(extent, crs=ccrs.PlateCarree())
        
        # Add geographic features
        self._add_geographic_features()
        
        # Add coordinate grid
        self._add_coordinate_grid()
        
        # Set title
        if title:
            self.ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
            
        return self.fig, self.ax
    
    def _add_geographic_features(self):
        """Add standard geographic features to the map."""
        # Add coastlines and borders
        self.ax.add_feature(cfeature.COASTLINE, linewidth=0.8, color='black')
        self.ax.add_feature(cfeature.BORDERS, linewidth=0.6, color='gray')
        self.ax.add_feature(cfeature.STATES, linewidth=0.4, color='lightgray')
        
        # Add natural features
        self.ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.3)
        self.ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.3)
        self.ax.add_feature(cfeature.LAKES, color='lightblue', alpha=0.5)
        self.ax.add_feature(cfeature.RIVERS, color='blue', alpha=0.5, linewidth=0.3)
    
    def _add_coordinate_grid(self):
        """Add coordinate grid lines and labels."""
        gl = self.ax.gridlines(
            crs=ccrs.PlateCarree(),
            draw_labels=True,
            linewidth=0.5,
            color='gray',
            alpha=0.7,
            linestyle='--'
        )
        
        # Configure grid labels
        gl.top_labels = False
        gl.right_labels = False
        gl.xformatter = LONGITUDE_FORMATTER
        gl.yformatter = LATITUDE_FORMATTER
        gl.xlabel_style = {'size': 10}
        gl.ylabel_style = {'size': 10}
    
    def add_scale_bar(self, location: str = 'lower right', length_km: float = 100):
        """
        Add a scale bar to the map.
        
        Args:
            location: Scale bar location ('lower right', 'lower left', etc.)
            length_km: Length of scale bar in kilometers
        """
        # Get map extent
        extent = self.ax.get_extent(crs=ccrs.PlateCarree())
        
        # Calculate scale bar position
        positions = {
            'lower right': (extent[1] - 0.15 * (extent[1] - extent[0]), 
                           extent[2] + 0.05 * (extent[3] - extent[2])),
            'lower left': (extent[0] + 0.05 * (extent[1] - extent[0]), 
                          extent[2] + 0.05 * (extent[3] - extent[2])),
            'upper right': (extent[1] - 0.15 * (extent[1] - extent[0]), 
                           extent[3] - 0.1 * (extent[3] - extent[2])),
            'upper left': (extent[0] + 0.05 * (extent[1] - extent[0]), 
                          extent[3] - 0.1 * (extent[3] - extent[2]))
        }
        
        if location not in positions:
            location = 'lower right'
            
        x, y = positions[location]
        
        # Calculate scale bar length in degrees (approximate)
        # 1 degree longitude ≈ 111 km at equator
        lat_center = (extent[2] + extent[3]) / 2
        km_per_degree = 111 * np.cos(np.radians(lat_center))
        scale_length_deg = length_km / km_per_degree
        
        # Add scale bar line
        self.ax.plot([x, x + scale_length_deg], [y, y], 
                    color='black', linewidth=3, transform=ccrs.PlateCarree())
        
        # Add scale bar text
        self.ax.text(x + scale_length_deg/2, y - 0.02 * (extent[3] - extent[2]), 
                    f'{length_km} km', 
                    ha='center', va='top', fontsize=10, fontweight='bold',
                    transform=ccrs.PlateCarree())
    
    def add_north_arrow(self, location: str = 'upper right'):
        """
        Add a north arrow to the map.
        
        Args:
            location: North arrow location ('upper right', 'upper left', etc.)
        """
        # Get map extent
        extent = self.ax.get_extent(crs=ccrs.PlateCarree())
        
        # Calculate north arrow position
        positions = {
            'upper right': (extent[1] - 0.05 * (extent[1] - extent[0]), 
                           extent[3] - 0.05 * (extent[3] - extent[2])),
            'upper left': (extent[0] + 0.05 * (extent[1] - extent[0]), 
                          extent[3] - 0.05 * (extent[3] - extent[2])),
            'lower right': (extent[1] - 0.05 * (extent[1] - extent[0]), 
                           extent[2] + 0.15 * (extent[3] - extent[2])),
            'lower left': (extent[0] + 0.05 * (extent[1] - extent[0]), 
                          extent[2] + 0.15 * (extent[3] - extent[2]))
        }
        
        if location not in positions:
            location = 'upper right'
            
        x, y = positions[location]
        
        # Create north arrow
        arrow_length = 0.03 * (extent[3] - extent[2])
        
        # Add arrow
        self.ax.annotate('', xy=(x, y), xytext=(x, y - arrow_length),
                        arrowprops=dict(arrowstyle='->', lw=2, color='black'),
                        transform=ccrs.PlateCarree())
        
        # Add 'N' label
        self.ax.text(x, y + 0.01 * (extent[3] - extent[2]), 'N', 
                    ha='center', va='bottom', fontsize=12, fontweight='bold',
                    transform=ccrs.PlateCarree())
    
    def add_colorbar(self, mappable, label: str, orientation: str = 'vertical',
                    shrink: float = 0.8, pad: float = 0.05) -> plt.colorbar:
        """
        Add a colorbar to the map.
        
        Args:
            mappable: Matplotlib mappable object (e.g., from imshow, contourf)
            label: Colorbar label
            orientation: 'vertical' or 'horizontal'
            shrink: Shrink factor for colorbar size
            pad: Padding between map and colorbar
            
        Returns:
            Colorbar object
        """
        cbar = plt.colorbar(mappable, ax=self.ax, orientation=orientation,
                           shrink=shrink, pad=pad)
        cbar.set_label(label, fontsize=12, fontweight='bold')
        cbar.ax.tick_params(labelsize=10)
        
        return cbar
    
    def save_map(self, filename: str, dpi: int = 300, bbox_inches: str = 'tight',
                facecolor: str = 'white', edgecolor: str = 'none'):
        """
        Save the map to file.
        
        Args:
            filename: Output filename
            dpi: Resolution in dots per inch
            bbox_inches: Bounding box specification
            facecolor: Figure face color
            edgecolor: Figure edge color
        """
        if self.fig is None:
            raise ValueError("No map created yet. Call create_map() first.")
            
        self.fig.savefig(filename, dpi=dpi, bbox_inches=bbox_inches,
                        facecolor=facecolor, edgecolor=edgecolor)
        logger.info(f"Map saved to {filename}")
    
    def export_high_resolution(self, 
                              filename: str,
                              formats: Union[str, List[str]] = 'png',
                              dpi: Union[int, str] = 'publication',
                              output_dir: Optional[str] = None,
                              custom_settings: Optional[Dict[str, Any]] = None) -> List[str]:
        """
        Export map in high resolution using the export utilities.
        
        Args:
            filename: Base filename (without extension)
            formats: Format(s) to export ('png', 'pdf', 'svg', etc.)
            dpi: DPI setting (int or preset name)
            output_dir: Output directory (uses current directory if None)
            custom_settings: Custom export settings
            
        Returns:
            List of exported file paths
        """
        if self.fig is None:
            raise ValueError("No map created yet. Call create_map() first.")
        
        # Import here to avoid circular imports
        from .export_utils import HighResolutionExporter
        
        exporter = HighResolutionExporter(output_dir)
        return exporter.export_figure(self.fig, filename, formats, dpi, custom_settings)


def create_custom_colormap(colors: list, name: str = 'custom') -> LinearSegmentedColormap:
    """
    Create a custom colormap from a list of colors.
    
    Args:
        colors: List of color specifications (hex, RGB, or named colors)
        name: Name for the colormap
        
    Returns:
        Custom colormap object
    """
    return LinearSegmentedColormap.from_list(name, colors)


def get_india_extent() -> Tuple[float, float, float, float]:
    """
    Get the geographic extent for India.
    
    Returns:
        Extent as (min_lon, max_lon, min_lat, max_lat)
    """
    return (68.0, 97.5, 6.0, 37.5)


def get_optimal_projection(extent: Tuple[float, float, float, float]) -> ccrs.Projection:
    """
    Get optimal projection for a given geographic extent.
    
    Args:
        extent: Geographic extent as (min_lon, max_lon, min_lat, max_lat)
        
    Returns:
        Optimal cartopy projection
    """
    min_lon, max_lon, min_lat, max_lat = extent
    
    # For small areas, use UTM-like projection
    if (max_lon - min_lon) < 10 and (max_lat - min_lat) < 10:
        central_lon = (min_lon + max_lon) / 2
        central_lat = (min_lat + max_lat) / 2
        return ccrs.LambertConformal(central_longitude=central_lon,
                                   central_latitude=central_lat)
    
    # For larger areas, use PlateCarree
    return ccrs.PlateCarree()


def validate_extent(extent: Tuple[float, float, float, float]) -> bool:
    """
    Validate geographic extent values.
    
    Args:
        extent: Geographic extent as (min_lon, max_lon, min_lat, max_lat)
        
    Returns:
        True if extent is valid, False otherwise
    """
    min_lon, max_lon, min_lat, max_lat = extent
    
    # Check longitude bounds
    if not (-180 <= min_lon <= 180) or not (-180 <= max_lon <= 180):
        return False
    
    # Check latitude bounds
    if not (-90 <= min_lat <= 90) or not (-90 <= max_lat <= 90):
        return False
    
    # Check that min < max
    if min_lon >= max_lon or min_lat >= max_lat:
        return False
    
    return True