"""Shading effects calculation for rooftop solar analysis."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import Point, Polygon
from scipy.spatial import cKDTree


class ShadingCalculator:
    """Calculates shading effects from nearby buildings and trees."""
    
    def __init__(self):
        """Initialize shading calculator."""
        self.logger = logging.getLogger(__name__)
        
    def calculate_building_shading(
        self,
        target_building: gpd.GeoSeries,
        nearby_buildings: gpd.GeoDataFrame,
        sun_altitude: float = 45.0,
        sun_azimuth: float = 180.0,
        search_radius_m: float = 100.0
    ) -> Dict[str, Any]:
        """
        Calculate shading effects on a target building from nearby buildings.
        
        Args:
            target_building: Target building to analyze
            nearby_buildings: GeoDataFrame of nearby buildings
            sun_altitude: Sun altitude angle in degrees
            sun_azimuth: Sun azimuth angle in degrees
            search_radius_m: Search radius for nearby buildings
            
        Returns:
            dict: Shading analysis results
        """
        self.logger.info("Calculating building shading effects")
        
        # Find nearby buildings within search radius
        target_geom = target_building.geometry
        target_centroid = target_geom.centroid
        
        # Filter nearby buildings
        nearby = self._find_nearby_buildings(
            target_centroid, nearby_buildings, search_radius_m
        )
        
        if len(nearby) == 0:
            return {
                'shading_factor': 1.0,
                'shaded_area_percentage': 0.0,
                'num_shading_buildings': 0,
                'shading_sources': []
            }
        
        # Calculate shading from each nearby building
        shading_sources = []
        total_shading = 0.0
        
        for idx, building in nearby.iterrows():
            # Skip if same building
            if building.geometry.equals(target_geom):
                continue
            
            # Calculate shading contribution
            shading_contrib = self._calculate_shading_contribution(
                target_building, building, sun_altitude, sun_azimuth
            )
            
            if shading_contrib > 0:
                shading_sources.append({
                    'building_id': building.get('building_id', f'nearby_{idx}'),
                    'shading_percentage': shading_contrib,
                    'distance_m': target_centroid.distance(building.geometry.centroid) * 111320
                })
                
                total_shading += shading_contrib
        
        # Calculate overall shading factor
        shaded_percentage = min(total_shading, 100.0)
        shading_factor = 1.0 - (shaded_percentage / 100.0)
        
        result = {
            'shading_factor': shading_factor,
            'shaded_area_percentage': shaded_percentage,
            'num_shading_buildings': len(shading_sources),
            'shading_sources': shading_sources
        }
        
        return result
    
    def _find_nearby_buildings(
        self,
        target_point: Point,
        buildings_gdf: gpd.GeoDataFrame,
        radius_m: float
    ) -> gpd.GeoDataFrame:
        """Find buildings within radius of target point."""
        # Convert radius to degrees (approximate)
        radius_deg = radius_m / 111320
        
        # Create buffer around target
        buffer = target_point.buffer(radius_deg)
        
        # Filter buildings
        nearby = buildings_gdf[buildings_gdf.geometry.intersects(buffer)]
        
        return nearby
    
    def _calculate_shading_contribution(
        self,
        target_building: gpd.GeoSeries,
        shading_building: gpd.GeoSeries,
        sun_altitude: float,
        sun_azimuth: float
    ) -> float:
        """Calculate shading contribution from one building to another."""
        # Get building heights with proper None handling
        target_height = target_building.get('height')
        if target_height is None or str(target_height) in ('nan', 'None', ''):
            target_height = 10.0
        else:
            try:
                target_height = float(target_height)
            except (ValueError, TypeError):
                target_height = 10.0
        
        shading_height = shading_building.get('height')
        if shading_height is None or str(shading_height) in ('nan', 'None', ''):
            shading_height = 10.0
        else:
            try:
                shading_height = float(shading_height)
            except (ValueError, TypeError):
                shading_height = 10.0
        
        # If shading building is not taller, no shading
        if shading_height <= target_height:
            return 0.0
        
        # Calculate relative position
        target_centroid = target_building.geometry.centroid
        shading_centroid = shading_building.geometry.centroid
        
        # Calculate azimuth from shading to target
        dx = target_centroid.x - shading_centroid.x
        dy = target_centroid.y - shading_centroid.y
        azimuth_to_target = np.degrees(np.arctan2(dx, dy)) % 360
        
        # Calculate angle difference from sun azimuth
        angle_diff = abs(azimuth_to_target - sun_azimuth)
        if angle_diff > 180:
            angle_diff = 360 - angle_diff
        
        # If building is not in direction of sun, minimal shading
        if angle_diff > 90:
            return 0.0
        
        # Calculate distance
        distance = target_centroid.distance(shading_centroid) * 111320  # Convert to meters
        
        # Calculate shadow length
        height_diff = shading_height - target_height
        shadow_length = height_diff / np.tan(np.radians(sun_altitude))
        
        # If shadow doesn't reach target, no shading
        if shadow_length < distance:
            return 0.0
        
        # Calculate shading percentage based on geometry
        # Simplified: assume proportional to height difference and inverse distance
        shading_percentage = min(
            (height_diff / target_height) * (shadow_length / distance) * 20,
            50.0  # Cap at 50% from single building
        )
        
        return shading_percentage
    
    def calculate_seasonal_shading(
        self,
        target_building: gpd.GeoSeries,
        nearby_buildings: gpd.GeoDataFrame,
        latitude: float
    ) -> Dict[str, Any]:
        """
        Calculate seasonal shading variations.
        
        Args:
            target_building: Target building
            nearby_buildings: Nearby buildings
            latitude: Latitude for sun angle calculations
            
        Returns:
            dict: Seasonal shading analysis
        """
        self.logger.info("Calculating seasonal shading")
        
        # Define seasonal sun angles (simplified)
        seasons = {
            'summer': {'altitude': 70, 'azimuth': 180},
            'winter': {'altitude': 30, 'azimuth': 180},
            'spring': {'altitude': 50, 'azimuth': 180},
            'fall': {'altitude': 50, 'azimuth': 180}
        }
        
        seasonal_results = {}
        
        for season, sun_angles in seasons.items():
            shading = self.calculate_building_shading(
                target_building,
                nearby_buildings,
                sun_altitude=sun_angles['altitude'],
                sun_azimuth=sun_angles['azimuth']
            )
            
            seasonal_results[season] = shading
        
        # Calculate annual average
        avg_shading_factor = np.mean([
            s['shading_factor'] for s in seasonal_results.values()
        ])
        
        result = {
            'seasonal_shading': seasonal_results,
            'annual_average_shading_factor': float(avg_shading_factor)
        }
        
        return result
    
    def estimate_tree_shading(
        self,
        building_geometry: Polygon,
        ndvi_array: Optional[np.ndarray] = None,
        transform: Optional[Any] = None
    ) -> float:
        """
        Estimate shading from trees using NDVI.
        
        Args:
            building_geometry: Building footprint
            ndvi_array: NDVI raster array
            transform: Rasterio transform
            
        Returns:
            float: Tree shading factor (0-1)
        """
        if ndvi_array is None or transform is None:
            # Default assumption: 10% tree shading
            return 0.90
        
        # Extract NDVI around building
        from rasterio.features import geometry_mask
        
        # Create buffer around building
        buffer = building_geometry.buffer(0.0001)  # ~10m buffer
        
        try:
            mask_array = geometry_mask(
                [buffer],
                out_shape=ndvi_array.shape,
                transform=transform,
                invert=True
            )
            
            # Extract NDVI values
            ndvi_values = ndvi_array[mask_array]
            
            # High NDVI indicates vegetation
            vegetation_percentage = np.sum(ndvi_values > 0.5) / len(ndvi_values) * 100
            
            # Estimate shading based on vegetation
            tree_shading_factor = 1.0 - (vegetation_percentage * 0.003)  # 0.3% shading per 1% vegetation
            tree_shading_factor = max(0.7, min(1.0, tree_shading_factor))
            
            return tree_shading_factor
            
        except Exception as e:
            self.logger.warning(f"Failed to estimate tree shading: {str(e)}")
            return 0.90


def calculate_shading_effects(
    target_building: gpd.GeoSeries,
    nearby_buildings: gpd.GeoDataFrame,
    sun_altitude: float = 45.0,
    sun_azimuth: float = 180.0
) -> Dict[str, Any]:
    """
    Convenience function for shading calculation.
    
    Args:
        target_building: Target building
        nearby_buildings: Nearby buildings
        sun_altitude: Sun altitude angle
        sun_azimuth: Sun azimuth angle
        
    Returns:
        dict: Shading analysis results
    """
    calculator = ShadingCalculator()
    return calculator.calculate_building_shading(
        target_building, nearby_buildings, sun_altitude, sun_azimuth
    )
