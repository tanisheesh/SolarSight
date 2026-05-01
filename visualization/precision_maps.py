"""High-precision visualization with building overlays."""

import logging
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
import geopandas as gpd
from typing import Dict, List, Optional, Tuple, Any
import cartopy.crs as ccrs
import cartopy.feature as cfeature


class PrecisionMapGenerator:
    """Generates high-precision maps with building-level detail."""
    
    def __init__(self, dpi: int = 300):
        """
        Initialize precision map generator.
        
        Args:
            dpi: Resolution for output images
        """
        self.logger = logging.getLogger(__name__)
        self.dpi = dpi
        
    def create_building_overlay_map(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        base_image: Optional[np.ndarray] = None,
        extent: Optional[Tuple[float, float, float, float]] = None,
        output_path: Optional[str] = None,
        title: str = "Building Solar Potential"
    ) -> plt.Figure:
        """
        Create map with color-coded building overlays.
        
        Args:
            buildings_gdf: Buildings with suitability scores
            base_image: Optional satellite imagery as background
            extent: Map extent (min_lon, max_lon, min_lat, max_lat)
            output_path: Path to save figure
            title: Map title
            
        Returns:
            Figure: Matplotlib figure
        """
        self.logger.info("Creating building overlay map")
        
        # Create figure
        fig, ax = plt.subplots(figsize=(12, 10), dpi=self.dpi)
        
        # Add base image if provided
        if base_image is not None and extent is not None:
            ax.imshow(base_image, extent=extent, aspect='auto', alpha=0.7)
        
        # Color buildings by suitability
        colors = self._get_suitability_colors(buildings_gdf)
        
        buildings_gdf.plot(
            ax=ax,
            color=colors,
            edgecolor='black',
            linewidth=0.5,
            alpha=0.8
        )
        
        # Add legend
        self._add_suitability_legend(ax)
        
        # Set title and labels
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Longitude', fontsize=10)
        ax.set_ylabel('Latitude', fontsize=10)
        
        # Add grid
        ax.grid(True, alpha=0.3, linestyle='--')
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
            self.logger.info(f"Saved map to {output_path}")
        
        return fig
    
    def create_rooftop_heatmap(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        metric: str = 'annual_energy_kwh',
        output_path: Optional[str] = None,
        title: str = "Rooftop Solar Potential Heatmap"
    ) -> plt.Figure:
        """
        Create rooftop-level heatmap showing exact panel placement zones.
        
        Args:
            buildings_gdf: Buildings with solar metrics
            metric: Metric to visualize
            output_path: Path to save figure
            title: Map title
            
        Returns:
            Figure: Matplotlib figure
        """
        self.logger.info(f"Creating rooftop heatmap for {metric}")
        
        fig, ax = plt.subplots(figsize=(12, 10), dpi=self.dpi)
        
        # Get metric values
        if metric not in buildings_gdf.columns:
            self.logger.warning(f"Metric {metric} not found, using suitability_score")
            metric = 'suitability_score'
        
        values = buildings_gdf[metric].fillna(0)
        
        # Create colormap
        cmap = plt.cm.YlOrRd
        norm = Normalize(vmin=values.min(), vmax=values.max())
        
        # Plot buildings with color based on metric
        buildings_gdf.plot(
            ax=ax,
            column=metric,
            cmap=cmap,
            edgecolor='black',
            linewidth=0.3,
            legend=True,
            legend_kwds={'label': metric.replace('_', ' ').title()}
        )
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Longitude', fontsize=10)
        ax.set_ylabel('Latitude', fontsize=10)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
            self.logger.info(f"Saved heatmap to {output_path}")
        
        return fig
    
    def create_building_detail_view(
        self,
        building: gpd.GeoSeries,
        nearby_buildings: gpd.GeoDataFrame,
        solar_analysis: Dict[str, Any],
        output_path: Optional[str] = None
    ) -> plt.Figure:
        """
        Create detailed view of a single building with solar analysis.
        
        Args:
            building: Target building
            nearby_buildings: Nearby buildings for context
            solar_analysis: Solar analysis results
            output_path: Path to save figure
            
        Returns:
            Figure: Matplotlib figure
        """
        self.logger.info("Creating building detail view")
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8), dpi=self.dpi)
        
        # Left panel: Building location with context
        nearby_buildings.plot(ax=ax1, color='lightgray', edgecolor='black', alpha=0.5)
        gpd.GeoDataFrame([building], geometry='geometry').plot(
            ax=ax1, color='red', edgecolor='black', linewidth=2
        )
        
        ax1.set_title('Building Location', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Longitude')
        ax1.set_ylabel('Latitude')
        ax1.grid(True, alpha=0.3)
        
        # Right panel: Solar analysis summary
        ax2.axis('off')
        
        # Create text summary
        summary_text = self._format_building_summary(building, solar_analysis)
        
        ax2.text(
            0.1, 0.9, summary_text,
            transform=ax2.transAxes,
            fontsize=10,
            verticalalignment='top',
            fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        )
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
            self.logger.info(f"Saved detail view to {output_path}")
        
        return fig
    
    def create_interactive_selection_map(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        selected_ids: Optional[List[str]] = None,
        output_path: Optional[str] = None
    ) -> plt.Figure:
        """
        Create map with building selection highlighting.
        
        Args:
            buildings_gdf: All buildings
            selected_ids: IDs of selected buildings
            output_path: Path to save figure
            
        Returns:
            Figure: Matplotlib figure
        """
        self.logger.info("Creating interactive selection map")
        
        fig, ax = plt.subplots(figsize=(12, 10), dpi=self.dpi)
        
        # Plot all buildings in gray
        buildings_gdf.plot(ax=ax, color='lightgray', edgecolor='black', alpha=0.5)
        
        # Highlight selected buildings
        if selected_ids:
            selected = buildings_gdf[buildings_gdf['building_id'].isin(selected_ids)]
            selected.plot(ax=ax, color='yellow', edgecolor='red', linewidth=2, alpha=0.8)
            
            ax.set_title(f'Selected Buildings ({len(selected)})', fontsize=14, fontweight='bold')
        else:
            ax.set_title('All Buildings', fontsize=14, fontweight='bold')
        
        ax.set_xlabel('Longitude')
        ax.set_ylabel('Latitude')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if output_path:
            fig.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
        
        return fig
    
    def _get_suitability_colors(self, buildings_gdf: gpd.GeoDataFrame) -> List[str]:
        """Get colors for buildings based on suitability class."""
        color_map = {
            'high': '#2ecc71',      # Green
            'medium': '#f39c12',    # Orange
            'low': '#e74c3c'        # Red
        }
        
        colors = []
        for _, building in buildings_gdf.iterrows():
            suitability_class = building.get('suitability_class', 'low')
            colors.append(color_map.get(suitability_class, '#95a5a6'))  # Gray default
        
        return colors
    
    def _add_suitability_legend(self, ax):
        """Add legend for suitability classes."""
        high_patch = mpatches.Patch(color='#2ecc71', label='High Potential')
        medium_patch = mpatches.Patch(color='#f39c12', label='Medium Potential')
        low_patch = mpatches.Patch(color='#e74c3c', label='Low Potential')
        
        ax.legend(
            handles=[high_patch, medium_patch, low_patch],
            loc='upper right',
            fontsize=10
        )
    
    def _format_building_summary(
        self,
        building: gpd.GeoSeries,
        solar_analysis: Dict[str, Any]
    ) -> str:
        """Format building analysis summary as text."""
        summary = f"""
BUILDING SOLAR POTENTIAL REPORT
{'=' * 40}

Building ID: {building.get('building_id', 'N/A')}
Type: {building.get('classification', 'Unknown')}

ROOFTOP CHARACTERISTICS
- Total Area: {building.get('rooftop_area_m2', 0):.1f} m²
- Usable Area: {building.get('usable_area_m2', 0):.1f} m²

SOLAR POTENTIAL
- Suitability Score: {building.get('suitability_score', 0):.2f}
- Suitability Class: {building.get('suitability_class', 'N/A')}
- Annual Energy: {solar_analysis.get('annual_energy_kwh', 0):.0f} kWh
- Panel Capacity: {solar_analysis.get('panel_capacity_kw', 0):.1f} kW
- Number of Panels: {solar_analysis.get('num_panels', 0)}

INSTALLATION FACTORS
- Irradiance: {solar_analysis.get('mean_irradiance_w_m2', 0):.1f} W/m²
- Shading Factor: {solar_analysis.get('shading_factor', 0):.2f}
- Accessibility: {building.get('accessibility_score', 0):.2f}
        """
        
        return summary.strip()


def create_precision_map(
    buildings_gdf: gpd.GeoDataFrame,
    map_type: str = 'overlay',
    output_path: Optional[str] = None,
    **kwargs
) -> plt.Figure:
    """
    Convenience function to create precision maps.
    
    Args:
        buildings_gdf: Buildings with analysis
        map_type: Type of map ('overlay', 'heatmap', 'selection')
        output_path: Path to save figure
        **kwargs: Additional arguments for specific map types
        
    Returns:
        Figure: Matplotlib figure
    """
    generator = PrecisionMapGenerator()
    
    if map_type == 'overlay':
        return generator.create_building_overlay_map(buildings_gdf, output_path=output_path, **kwargs)
    elif map_type == 'heatmap':
        return generator.create_rooftop_heatmap(buildings_gdf, output_path=output_path, **kwargs)
    elif map_type == 'selection':
        return generator.create_interactive_selection_map(buildings_gdf, output_path=output_path, **kwargs)
    else:
        raise ValueError(f"Unknown map type: {map_type}")
