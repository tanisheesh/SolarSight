"""Rooftop-level solar potential analysis."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import Point
import rasterio
from rasterio.mask import mask


class RooftopAnalyzer:
    """Analyzes solar potential at individual rooftop level."""
    
    def __init__(self, panel_efficiency: float = 0.20, panel_size_m2: float = 1.7):
        """
        Initialize rooftop analyzer.
        
        Args:
            panel_efficiency: Solar panel efficiency (default: 20%)
            panel_size_m2: Standard panel size in square meters
        """
        self.logger = logging.getLogger(__name__)
        self.panel_efficiency = panel_efficiency
        self.panel_size_m2 = panel_size_m2
        
    def analyze_building_solar_potential(
        self,
        building: gpd.GeoSeries,
        solar_irradiance_array: np.ndarray,
        transform: Any,
        cloud_frequency: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Analyze solar potential for a single building.
        
        Args:
            building: Building geometry and attributes
            solar_irradiance_array: Solar irradiance raster (W/m²)
            transform: Rasterio affine transform
            cloud_frequency: Cloud frequency for this location (0-1)
            
        Returns:
            dict: Building solar potential analysis
        """
        try:
            # Extract irradiance at building location
            building_irradiance = self._extract_building_irradiance(
                building.geometry, solar_irradiance_array, transform
            )
            
            # Get rooftop area
            rooftop_area = building.get('rooftop_area_m2', building.get('area_m2', 0))
            usable_area = building.get('usable_area_m2', rooftop_area * 0.7)
            
            # Calculate orientation factor (simplified - assume optimal)
            orientation_factor = 0.85  # 85% of optimal due to non-ideal orientation
            
            # Calculate tilt factor (simplified - assume flat or optimal tilt)
            tilt_factor = 0.90  # 90% efficiency
            
            # Calculate shading factor (will be refined with shading analysis)
            shading_factor = 0.80  # Assume 20% shading loss
            
            # Calculate effective irradiance
            effective_irradiance = (
                building_irradiance * 
                orientation_factor * 
                tilt_factor * 
                shading_factor
            )
            
            # Account for cloud frequency
            if cloud_frequency is not None:
                effective_irradiance *= (1 - cloud_frequency)
            
            # Calculate annual energy production
            # Irradiance is in W/m², convert to kWh/m²/year
            # Assume 8 peak sun hours per day on average
            annual_irradiance_kwh = effective_irradiance * 8 * 365 / 1000
            
            # Calculate total energy production
            annual_energy_kwh = annual_irradiance_kwh * usable_area * self.panel_efficiency
            
            # Calculate number of panels
            num_panels = int(usable_area / self.panel_size_m2)
            
            # Calculate panel capacity using panel wattage derived from size
            # Standard: panel_size_m2 * ~200 W/m² efficiency proxy → use 0.35kW per 1.7m² panel
            panel_watt_per_panel = self.panel_size_m2 * (self.panel_efficiency / 0.20) * 350
            panel_capacity_kw = num_panels * panel_watt_per_panel / 1000
            
            result = {
                'building_id': building.get('building_id', 'unknown'),
                'rooftop_area_m2': rooftop_area,
                'usable_area_m2': usable_area,
                'mean_irradiance_w_m2': float(building_irradiance),
                'effective_irradiance_w_m2': float(effective_irradiance),
                'annual_energy_kwh': float(annual_energy_kwh),
                'num_panels': num_panels,
                'panel_capacity_kw': float(panel_capacity_kw),
                'orientation_factor': orientation_factor,
                'tilt_factor': tilt_factor,
                'shading_factor': shading_factor
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to analyze building: {str(e)}")
            return {
                'building_id': building.get('building_id', 'unknown'),
                'error': str(e)
            }
    
    def batch_analyze_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        solar_irradiance_array: np.ndarray,
        transform: Any,
        cloud_frequency_array: Optional[np.ndarray] = None
    ) -> gpd.GeoDataFrame:
        """
        Analyze solar potential for multiple buildings.
        
        Args:
            buildings_gdf: GeoDataFrame with building footprints
            solar_irradiance_array: Solar irradiance raster
            transform: Rasterio affine transform
            cloud_frequency_array: Cloud frequency raster (optional)
            
        Returns:
            GeoDataFrame: Buildings with solar potential analysis
        """
        self.logger.info(f"Analyzing solar potential for {len(buildings_gdf)} buildings")
        
        results = []
        
        for idx, building in buildings_gdf.iterrows():
            # Get cloud frequency for this building if available
            cloud_freq = None
            if cloud_frequency_array is not None:
                cloud_freq = self._extract_building_irradiance(
                    building.geometry, cloud_frequency_array, transform
                )
            
            # Analyze building
            result = self.analyze_building_solar_potential(
                building, solar_irradiance_array, transform, cloud_freq
            )
            
            results.append(result)
        
        # Add results to GeoDataFrame
        for key in results[0].keys():
            if key != 'building_id':
                buildings_gdf[key] = [r.get(key) for r in results]
        
        self.logger.info("Batch analysis complete")
        
        return buildings_gdf
    
    def _extract_building_irradiance(
        self,
        geometry: Any,
        raster_array: np.ndarray,
        transform: Any
    ) -> float:
        """Extract mean raster value at building location."""
        try:
            # Convert geometry to raster coordinates
            from rasterio.features import geometry_mask
            
            # Create mask for building
            mask_array = geometry_mask(
                [geometry],
                out_shape=raster_array.shape,
                transform=transform,
                invert=True
            )
            
            # Extract values
            building_values = raster_array[mask_array]
            
            # Calculate mean, ignoring NaN
            if len(building_values) > 0:
                mean_value = np.nanmean(building_values)
                return float(mean_value) if not np.isnan(mean_value) else 0.0
            else:
                return 0.0
                
        except Exception as e:
            self.logger.warning(f"Failed to extract building irradiance: {str(e)}")
            return 0.0
    
    def estimate_rooftop_orientation(
        self,
        building: gpd.GeoSeries
    ) -> Dict[str, float]:
        """
        Estimate rooftop orientation from building geometry.
        
        Args:
            building: Building geometry
            
        Returns:
            dict: Orientation estimates (azimuth, tilt)
        """
        # Simplified orientation estimation
        # In reality, this would use DSM/DTM data
        
        geom = building.geometry
        
        # Get building orientation from longest edge
        if geom.geom_type == 'Polygon':
            coords = list(geom.exterior.coords)
            
            # Find longest edge
            max_length = 0
            azimuth = 180  # Default south-facing
            
            for i in range(len(coords) - 1):
                p1 = coords[i]
                p2 = coords[i + 1]
                
                length = ((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)**0.5
                
                if length > max_length:
                    max_length = length
                    # Calculate azimuth
                    dx = p2[0] - p1[0]
                    dy = p2[1] - p1[1]
                    azimuth = np.degrees(np.arctan2(dx, dy)) % 360
        else:
            azimuth = 180
        
        # Estimate tilt (assume flat or low-slope roofs)
        tilt = 10  # degrees
        
        return {
            'azimuth_degrees': azimuth,
            'tilt_degrees': tilt
        }
    
    def calculate_usable_rooftop_area(
        self,
        rooftop_area_m2: float,
        building_type: str = 'residential'
    ) -> float:
        """
        Calculate usable rooftop area excluding obstructions.
        
        Args:
            rooftop_area_m2: Total rooftop area
            building_type: Type of building
            
        Returns:
            float: Usable area in square meters
        """
        # Obstruction factors by building type
        obstruction_factors = {
            'residential': 0.70,  # 30% obstructions (chimneys, vents, etc.)
            'commercial': 0.75,   # 25% obstructions (HVAC, etc.)
            'industrial': 0.80,   # 20% obstructions
            'institutional': 0.70,
            'unknown': 0.65
        }
        
        factor = obstruction_factors.get(building_type, 0.65)
        usable_area = rooftop_area_m2 * factor
        
        return usable_area


def create_rooftop_analyzer(
    panel_efficiency: float = 0.20,
    panel_size_m2: float = 1.7
) -> RooftopAnalyzer:
    """
    Convenience function to create a rooftop analyzer.
    
    Args:
        panel_efficiency: Solar panel efficiency
        panel_size_m2: Standard panel size
        
    Returns:
        RooftopAnalyzer: Initialized rooftop analyzer
    """
    return RooftopAnalyzer(panel_efficiency, panel_size_m2)


def analyze_rooftop_potential(
    buildings_gdf: gpd.GeoDataFrame,
    solar_irradiance_array: np.ndarray,
    transform: Any,
    cloud_frequency_array: Optional[np.ndarray] = None,
    panel_efficiency: float = 0.20
) -> gpd.GeoDataFrame:
    """
    Convenience function for rooftop solar potential analysis.
    
    Args:
        buildings_gdf: Buildings to analyze
        solar_irradiance_array: Solar irradiance raster
        transform: Rasterio transform
        cloud_frequency_array: Cloud frequency raster
        panel_efficiency: Panel efficiency
        
    Returns:
        GeoDataFrame: Buildings with solar potential
    """
    analyzer = create_rooftop_analyzer(panel_efficiency=panel_efficiency)
    return analyzer.batch_analyze_buildings(
        buildings_gdf, solar_irradiance_array, transform, cloud_frequency_array
    )
