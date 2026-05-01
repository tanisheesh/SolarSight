"""
Suitability map generation for the solar energy mapping system.

This module provides functions to create final suitability assessment maps
highlighting optimal solar installation zones with appropriate visualizations.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize, BoundaryNorm
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from typing import Tuple, Optional, Dict, Any, List
import logging

from .base_mapping import BaseMapper, create_custom_colormap, validate_extent

logger = logging.getLogger(__name__)


class SuitabilityMapper(BaseMapper):
    """
    Specialized mapper for solar suitability visualization.
    
    Provides functionality to create suitability assessment maps with
    categorical classifications and highlighting of optimal zones.
    """
    
    def __init__(self, projection: str = 'PlateCarree', figsize: Tuple[float, float] = (14, 10)):
        """
        Initialize the suitability mapper.
        
        Args:
            projection: Cartopy projection name
            figsize: Figure size as (width, height) in inches
        """
        super().__init__(projection, figsize)
        self.suitability_colormap = self._create_suitability_colormap()
        self.categorical_colormap = self._create_categorical_colormap()
    
    def _create_suitability_colormap(self) -> LinearSegmentedColormap:
        """
        Create a custom colormap for continuous suitability scores.
        
        Returns:
            Custom colormap for suitability scores (0-1 range)
        """
        # Define colors from low to high suitability
        colors = [
            '#8B0000',  # Dark red (very low suitability)
            '#DC143C',  # Crimson (low suitability)
            '#FF6347',  # Tomato (medium-low suitability)
            '#FFA500',  # Orange (medium suitability)
            '#FFD700',  # Gold (medium-high suitability)
            '#ADFF2F',  # Green yellow (high suitability)
            '#32CD32',  # Lime green (very high suitability)
            '#006400'   # Dark green (excellent suitability)
        ]
        
        return create_custom_colormap(colors, 'suitability_continuous')
    
    def _create_categorical_colormap(self) -> LinearSegmentedColormap:
        """
        Create a discrete colormap for categorical suitability classes.
        
        Returns:
            Discrete colormap for suitability categories
        """
        # Define colors for categories: Low, Medium, High
        colors = [
            '#DC143C',  # Crimson (low suitability)
            '#FFA500',  # Orange (medium suitability)
            '#32CD32'   # Lime green (high suitability)
        ]
        
        return create_custom_colormap(colors, 'suitability_categorical')
    
    def create_suitability_map(self,
                              suitability_data: np.ndarray,
                              lons: np.ndarray,
                              lats: np.ndarray,
                              extent: Tuple[float, float, float, float],
                              title: str = "Solar Installation Suitability",
                              continuous: bool = True,
                              thresholds: Tuple[float, float] = (0.4, 0.7)) -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a solar installation suitability map.
        
        Args:
            suitability_data: 2D array of suitability scores (0-1)
            lons: 1D or 2D array of longitude coordinates
            lats: 1D or 2D array of latitude coordinates
            extent: Map extent as (min_lon, max_lon, min_lat, max_lat)
            title: Map title
            continuous: If True, use continuous color scale; if False, use categorical
            thresholds: Thresholds for low/medium and medium/high categories
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Validate inputs
        if not validate_extent(extent):
            raise ValueError("Invalid extent provided")
        
        if suitability_data.shape != lons.shape or suitability_data.shape != lats.shape:
            if len(lons.shape) == 1 and len(lats.shape) == 1:
                # Create meshgrid if 1D coordinates provided
                lons, lats = np.meshgrid(lons, lats)
            else:
                raise ValueError("Suitability data and coordinate arrays must have compatible shapes")
        
        # Create base map
        fig, ax = self.create_map(extent, title)
        
        if continuous:
            im = self._create_continuous_suitability_plot(suitability_data, lons, lats)
        else:
            im = self._create_categorical_suitability_plot(suitability_data, lons, lats, thresholds)
        
        # Add colorbar
        if continuous:
            cbar = self.add_colorbar(im, 'Suitability Score')
        else:
            cbar = self._add_categorical_colorbar(im, thresholds)
        
        # Add suitability statistics
        self._add_suitability_statistics_text(suitability_data, thresholds)
        
        # Highlight optimal zones
        self._highlight_optimal_zones(suitability_data, lons, lats, thresholds[1])
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        logger.info(f"Created suitability map ({'continuous' if continuous else 'categorical'})")
        
        return fig, ax
    
    def create_optimal_zones_map(self,
                                suitability_data: np.ndarray,
                                lons: np.ndarray,
                                lats: np.ndarray,
                                extent: Tuple[float, float, float, float],
                                threshold: float = 0.7,
                                title: str = "Optimal Solar Installation Zones") -> Tuple[plt.Figure, plt.Axes]:
        """
        Create a map highlighting only the optimal solar installation zones.
        
        Args:
            suitability_data: 2D array of suitability scores
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            threshold: Minimum suitability score for optimal zones
            title: Map title
            
        Returns:
            Tuple of (figure, axes) objects
        """
        # Validate inputs
        if not validate_extent(extent):
            raise ValueError("Invalid extent provided")
        
        if suitability_data.shape != lons.shape or suitability_data.shape != lats.shape:
            if len(lons.shape) == 1 and len(lats.shape) == 1:
                lons, lats = np.meshgrid(lons, lats)
            else:
                raise ValueError("Suitability data and coordinate arrays must have compatible shapes")
        
        # Create base map
        fig, ax = self.create_map(extent, title)
        
        # Create binary mask for optimal zones
        optimal_mask = suitability_data >= threshold
        
        # Create masked array for visualization
        optimal_zones = np.ma.masked_where(~optimal_mask, suitability_data)
        
        # Plot optimal zones with continuous color scale
        im = ax.contourf(lons, lats, optimal_zones, 
                        levels=np.linspace(threshold, 1.0, 20),
                        cmap=self.suitability_colormap,
                        transform=ccrs.PlateCarree(),
                        extend='max')
        
        # Add colorbar
        cbar = self.add_colorbar(im, 'Suitability Score (Optimal Zones)')
        
        # Add statistics text
        total_pixels = suitability_data.size
        optimal_pixels = np.sum(optimal_mask)
        optimal_percentage = (optimal_pixels / total_pixels) * 100
        
        stats_text = f"Optimal zones (≥{threshold:.1f}): {optimal_percentage:.1f}% of area"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8),
                verticalalignment='top', fontsize=10, fontweight='bold')
        
        # Add contour lines for better definition
        contour_lines = ax.contour(lons, lats, optimal_zones,
                                  levels=[threshold, 0.8, 0.9],
                                  colors='black', linewidths=0.5,
                                  transform=ccrs.PlateCarree())
        ax.clabel(contour_lines, inline=True, fontsize=8, fmt='%.1f')
        
        # Add scale bar and north arrow
        self.add_scale_bar()
        self.add_north_arrow()
        
        logger.info(f"Created optimal zones map with threshold {threshold}")
        
        return fig, ax
    
    def _create_continuous_suitability_plot(self, suitability_data: np.ndarray,
                                          lons: np.ndarray, lats: np.ndarray):
        """Create continuous suitability plot."""
        # Create filled contour plot
        levels = np.linspace(0, 1, 21)  # 20 levels from 0 to 1
        im = self.ax.contourf(lons, lats, suitability_data,
                             levels=levels,
                             cmap=self.suitability_colormap,
                             transform=ccrs.PlateCarree(),
                             extend='both')
        
        # Add contour lines for better readability
        contour_lines = self.ax.contour(lons, lats, suitability_data,
                                       levels=[0.2, 0.4, 0.6, 0.8],
                                       colors='black', linewidths=0.3,
                                       alpha=0.6, transform=ccrs.PlateCarree())
        
        return im
    
    def _create_categorical_suitability_plot(self, suitability_data: np.ndarray,
                                           lons: np.ndarray, lats: np.ndarray,
                                           thresholds: Tuple[float, float]):
        """Create categorical suitability plot."""
        # Create classification map
        low_threshold, high_threshold = thresholds
        
        # Initialize classification array
        classification = np.zeros_like(suitability_data)
        
        # Assign categories: 0=low, 1=medium, 2=high
        classification[suitability_data <= low_threshold] = 0
        classification[(suitability_data > low_threshold) & 
                      (suitability_data <= high_threshold)] = 1
        classification[suitability_data > high_threshold] = 2
        
        # Create discrete colormap
        colors = ['#DC143C', '#FFA500', '#32CD32']  # Red, Orange, Green
        n_bins = 3
        cmap = mcolors.ListedColormap(colors)
        norm = BoundaryNorm(boundaries=[-0.5, 0.5, 1.5, 2.5], ncolors=3)
        
        # Plot categorical data
        im = self.ax.contourf(lons, lats, classification,
                             levels=[-0.5, 0.5, 1.5, 2.5],
                             colors=colors,
                             transform=ccrs.PlateCarree())
        
        return im
    
    def _add_categorical_colorbar(self, im, thresholds: Tuple[float, float]):
        """Add categorical colorbar with proper labels."""
        low_threshold, high_threshold = thresholds
        
        # Create colorbar
        cbar = plt.colorbar(im, ax=self.ax, orientation='vertical',
                           shrink=0.8, pad=0.05)
        
        # Set custom labels
        cbar.set_ticks([0, 1, 2])
        cbar.set_ticklabels([
            f'Low (≤{low_threshold:.1f})',
            f'Medium ({low_threshold:.1f}-{high_threshold:.1f})',
            f'High (>{high_threshold:.1f})'
        ])
        cbar.set_label('Suitability Category', fontsize=12, fontweight='bold')
        cbar.ax.tick_params(labelsize=10)
        
        return cbar
    
    def _add_suitability_statistics_text(self, suitability_data: np.ndarray,
                                        thresholds: Tuple[float, float]):
        """Add statistics text box to the map."""
        # Calculate statistics
        valid_data = suitability_data[np.isfinite(suitability_data)]
        
        if len(valid_data) == 0:
            return
        
        low_threshold, high_threshold = thresholds
        
        # Calculate category percentages
        total_pixels = len(valid_data)
        high_pixels = np.sum(valid_data > high_threshold)
        medium_pixels = np.sum((valid_data > low_threshold) & (valid_data <= high_threshold))
        low_pixels = np.sum(valid_data <= low_threshold)
        
        high_pct = (high_pixels / total_pixels) * 100
        medium_pct = (medium_pixels / total_pixels) * 100
        low_pct = (low_pixels / total_pixels) * 100
        
        # Create statistics text
        stats_text = (f"Suitability Distribution:\n"
                      f"High: {high_pct:.1f}% ({high_pixels:,} pixels)\n"
                      f"Medium: {medium_pct:.1f}% ({medium_pixels:,} pixels)\n"
                      f"Low: {low_pct:.1f}% ({low_pixels:,} pixels)\n"
                      f"Mean Score: {np.mean(valid_data):.3f}")
        
        # Add text box
        self.ax.text(0.02, 0.02, stats_text, transform=self.ax.transAxes,
                    bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.9),
                    verticalalignment='bottom', fontsize=9,
                    fontfamily='monospace')
    
    def _highlight_optimal_zones(self, suitability_data: np.ndarray,
                                lons: np.ndarray, lats: np.ndarray,
                                threshold: float):
        """Add highlighting for optimal zones."""
        # Create contour lines for optimal zones
        optimal_contours = self.ax.contour(lons, lats, suitability_data,
                                          levels=[threshold],
                                          colors='red', linewidths=2,
                                          linestyles='--',
                                          transform=ccrs.PlateCarree())
        
        # Add label for optimal zone boundary (without fontweight parameter)
        self.ax.clabel(optimal_contours, inline=True, fontsize=10,
                      fmt=f'Optimal Zone (≥{threshold:.1f})',
                      colors='red')
    
    def create_comparison_map(self,
                             suitability_data_list: List[np.ndarray],
                             lons: np.ndarray,
                             lats: np.ndarray,
                             extent: Tuple[float, float, float, float],
                             titles: List[str],
                             threshold: float = 0.7) -> Tuple[plt.Figure, List[plt.Axes]]:
        """
        Create a comparison map showing multiple suitability scenarios.
        
        Args:
            suitability_data_list: List of suitability data arrays
            lons: Longitude coordinates
            lats: Latitude coordinates
            extent: Map extent
            titles: List of subplot titles
            threshold: Threshold for optimal zones
            
        Returns:
            Tuple of (figure, list of axes)
        """
        n_maps = len(suitability_data_list)
        
        if n_maps != len(titles):
            raise ValueError("Number of data arrays must match number of titles")
        
        # Create subplot layout
        if n_maps <= 2:
            rows, cols = 1, n_maps
            figsize = (7 * n_maps, 6)
        elif n_maps <= 4:
            rows, cols = 2, 2
            figsize = (14, 12)
        else:
            rows = int(np.ceil(n_maps / 3))
            cols = 3
            figsize = (21, 6 * rows)
        
        # Create figure with subplots
        fig, axes = plt.subplots(rows, cols, figsize=figsize,
                                subplot_kw={'projection': self.projection})
        
        if n_maps == 1:
            axes = [axes]
        elif rows == 1 or cols == 1:
            axes = axes.flatten()
        else:
            axes = axes.flatten()
        
        # Create individual maps
        for i, (data, title) in enumerate(zip(suitability_data_list, titles)):
            ax = axes[i]
            
            # Set extent and add features
            ax.set_extent(extent, crs=ccrs.PlateCarree())
            ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
            ax.add_feature(cfeature.BORDERS, linewidth=0.3)
            ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.3)
            
            # Create suitability plot
            if len(lons.shape) == 1 and len(lats.shape) == 1:
                lon_grid, lat_grid = np.meshgrid(lons, lats)
            else:
                lon_grid, lat_grid = lons, lats
            
            im = ax.contourf(lon_grid, lat_grid, data,
                            levels=np.linspace(0, 1, 21),
                            cmap=self.suitability_colormap,
                            transform=ccrs.PlateCarree(),
                            extend='both')
            
            # Add optimal zone contour
            optimal_contour = ax.contour(lon_grid, lat_grid, data,
                                        levels=[threshold],
                                        colors='red', linewidths=1.5,
                                        linestyles='--',
                                        transform=ccrs.PlateCarree())
            
            # Set title
            ax.set_title(title, fontsize=12, fontweight='bold')
            
            # Add colorbar for each subplot
            cbar = plt.colorbar(im, ax=ax, orientation='vertical',
                               shrink=0.7, pad=0.05)
            cbar.set_label('Suitability Score', fontsize=10)
            cbar.ax.tick_params(labelsize=8)
        
        # Hide unused subplots
        for i in range(n_maps, len(axes)):
            axes[i].set_visible(False)
        
        plt.tight_layout()
        
        logger.info(f"Created comparison map with {n_maps} scenarios")
        
        return fig, axes[:n_maps]


def create_suitability_mapper(projection: str = 'PlateCarree',
                             figsize: Tuple[float, float] = (14, 10)) -> SuitabilityMapper:
    """
    Convenience function to create a suitability mapper.
    
    Args:
        projection: Cartopy projection name
        figsize: Figure size as (width, height) in inches
        
    Returns:
        SuitabilityMapper: Initialized mapper
    """
    return SuitabilityMapper(projection=projection, figsize=figsize)


def create_simple_suitability_map(suitability_data: np.ndarray,
                                 lons: np.ndarray,
                                 lats: np.ndarray,
                                 extent: Tuple[float, float, float, float],
                                 output_path: Optional[str] = None,
                                 title: str = "Solar Installation Suitability",
                                 continuous: bool = True) -> Tuple[plt.Figure, plt.Axes]:
    """
    Simple convenience function to create a suitability map.
    
    Args:
        suitability_data: 2D array of suitability scores
        lons: Longitude coordinates
        lats: Latitude coordinates
        extent: Map extent
        output_path: Optional path to save the map
        title: Map title
        continuous: Use continuous or categorical visualization
        
    Returns:
        Tuple of (figure, axes) objects
    """
    mapper = SuitabilityMapper()
    fig, ax = mapper.create_suitability_map(
        suitability_data, lons, lats, extent, title, continuous
    )
    
    if output_path:
        mapper.save_map(output_path)
        
    return fig, ax