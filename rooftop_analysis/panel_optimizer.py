"""Solar panel placement optimization."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from shapely.geometry import Point, Polygon, box
from shapely.affinity import rotate, translate


class PanelOptimizer:
    """Optimizes solar panel placement on rooftops."""
    
    def __init__(
        self,
        panel_width_m: float = 1.0,
        panel_height_m: float = 1.7,
        panel_spacing_m: float = 0.1
    ):
        """
        Initialize panel optimizer.
        
        Args:
            panel_width_m: Panel width in meters
            panel_height_m: Panel height in meters
            panel_spacing_m: Spacing between panels in meters
        """
        self.logger = logging.getLogger(__name__)
        self.panel_width = panel_width_m
        self.panel_height = panel_height_m
        self.panel_spacing = panel_spacing_m
        self.panel_area = panel_width_m * panel_height_m
        
    def optimize_panel_placement(
        self,
        building_geometry: Polygon,
        usable_area_m2: float,
        orientation_azimuth: float = 180.0
    ) -> Dict[str, Any]:
        """
        Optimize panel placement for a building rooftop.
        
        Args:
            building_geometry: Building footprint polygon
            usable_area_m2: Usable rooftop area
            orientation_azimuth: Optimal panel orientation (degrees)
            
        Returns:
            dict: Panel placement optimization results
        """
        self.logger.info("Optimizing panel placement")
        
        # Calculate maximum number of panels
        max_panels = int(usable_area_m2 / self.panel_area)
        
        # Calculate panel layout
        layout = self._calculate_panel_layout(
            building_geometry, max_panels, orientation_azimuth
        )
        
        # Calculate panel positions
        panel_positions = self._generate_panel_positions(
            building_geometry, layout, orientation_azimuth
        )
        
        result = {
            'max_panels': max_panels,
            'placed_panels': len(panel_positions),
            'layout_rows': layout['rows'],
            'layout_cols': layout['cols'],
            'panel_positions': panel_positions,
            'total_panel_area_m2': len(panel_positions) * self.panel_area,
            'coverage_efficiency': len(panel_positions) / max_panels if max_panels > 0 else 0
        }
        
        return result
    
    def _calculate_panel_layout(
        self,
        building_geometry: Polygon,
        max_panels: int,
        orientation: float
    ) -> Dict[str, int]:
        """Calculate optimal panel layout (rows and columns)."""
        # Get building bounds
        bounds = building_geometry.bounds
        width = bounds[2] - bounds[0]
        height = bounds[3] - bounds[1]
        
        # Convert to meters (approximate)
        width_m = width * 111320 * np.cos(np.radians((bounds[1] + bounds[3]) / 2))
        height_m = height * 111320
        
        # Calculate number of panels that fit
        panels_width = int(width_m / (self.panel_width + self.panel_spacing))
        panels_height = int(height_m / (self.panel_height + self.panel_spacing))
        
        # Limit to max panels
        total_panels = panels_width * panels_height
        if total_panels > max_panels:
            # Reduce proportionally
            scale = np.sqrt(max_panels / total_panels)
            panels_width = int(panels_width * scale)
            panels_height = int(panels_height * scale)
        
        return {
            'rows': panels_height,
            'cols': panels_width
        }
    
    def _generate_panel_positions(
        self,
        building_geometry: Polygon,
        layout: Dict[str, int],
        orientation: float
    ) -> List[Dict[str, Any]]:
        """Generate individual panel positions."""
        positions = []
        
        # Get building centroid
        centroid = building_geometry.centroid
        
        # Calculate starting position
        total_width = layout['cols'] * (self.panel_width + self.panel_spacing)
        total_height = layout['rows'] * (self.panel_height + self.panel_spacing)
        
        # Convert to degrees (approximate)
        start_x = centroid.x - (total_width / 2) / 111320
        start_y = centroid.y - (total_height / 2) / 111320
        
        # Generate panel positions
        for row in range(layout['rows']):
            for col in range(layout['cols']):
                x = start_x + col * (self.panel_width + self.panel_spacing) / 111320
                y = start_y + row * (self.panel_height + self.panel_spacing) / 111320
                
                panel_center = Point(x, y)
                
                # Check if panel is within building
                if building_geometry.contains(panel_center):
                    positions.append({
                        'row': row,
                        'col': col,
                        'center_lon': x,
                        'center_lat': y,
                        'azimuth': orientation
                    })
        
        return positions
    
    def calculate_exact_panel_count(
        self,
        usable_area_m2: float,
        shading_factor: float = 1.0
    ) -> int:
        """
        Calculate exact number of panels accounting for shading.
        
        Args:
            usable_area_m2: Usable rooftop area
            shading_factor: Factor for shading (0-1, where 1 = no shading)
            
        Returns:
            int: Number of panels
        """
        effective_area = usable_area_m2 * shading_factor
        num_panels = int(effective_area / self.panel_area)
        
        return num_panels


def optimize_panel_placement(
    building_geometry: Polygon,
    usable_area_m2: float,
    orientation_azimuth: float = 180.0,
    panel_width_m: float = 1.0,
    panel_height_m: float = 1.7
) -> Dict[str, Any]:
    """
    Convenience function for panel placement optimization.
    
    Args:
        building_geometry: Building footprint
        usable_area_m2: Usable rooftop area
        orientation_azimuth: Panel orientation
        panel_width_m: Panel width
        panel_height_m: Panel height
        
    Returns:
        dict: Optimization results
    """
    optimizer = PanelOptimizer(panel_width_m, panel_height_m)
    return optimizer.optimize_panel_placement(
        building_geometry, usable_area_m2, orientation_azimuth
    )
