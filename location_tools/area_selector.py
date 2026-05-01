"""Area selection and boundary drawing tools."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from shapely.geometry import Point, Polygon, box
import geopandas as gpd


class AreaSelector:
    """Tools for selecting custom areas of interest."""
    
    def __init__(self):
        """Initialize area selector."""
        self.logger = logging.getLogger(__name__)
        
    def create_bounding_box(
        self,
        center_lat: float,
        center_lon: float,
        width_km: float,
        height_km: float
    ) -> Tuple[float, float, float, float]:
        """
        Create bounding box around a center point.
        
        Args:
            center_lat: Center latitude
            center_lon: Center longitude
            width_km: Width in kilometers
            height_km: Height in kilometers
            
        Returns:
            tuple: Bounding box (min_lon, min_lat, max_lon, max_lat)
        """
        self.logger.info(f"Creating bounding box: {width_km}x{height_km} km")
        
        # Convert km to degrees (approximate)
        lat_degree_km = 111.32
        lon_degree_km = 111.32 * np.cos(np.radians(center_lat))
        
        half_width_deg = (width_km / 2) / lon_degree_km
        half_height_deg = (height_km / 2) / lat_degree_km
        
        bounds = (
            center_lon - half_width_deg,  # min_lon
            center_lat - half_height_deg,  # min_lat
            center_lon + half_width_deg,  # max_lon
            center_lat + half_height_deg   # max_lat
        )
        
        return bounds
    
    def create_circular_area(
        self,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        num_points: int = 64
    ) -> Polygon:
        """
        Create circular area around a point.
        
        Args:
            center_lat: Center latitude
            center_lon: Center longitude
            radius_km: Radius in kilometers
            num_points: Number of points for circle approximation
            
        Returns:
            Polygon: Circular area
        """
        self.logger.info(f"Creating circular area with radius {radius_km} km")
        
        # Convert radius to degrees
        lat_degree_km = 111.32
        lon_degree_km = 111.32 * np.cos(np.radians(center_lat))
        
        radius_lat = radius_km / lat_degree_km
        radius_lon = radius_km / lon_degree_km
        
        # Generate circle points
        angles = np.linspace(0, 2 * np.pi, num_points)
        lats = center_lat + radius_lat * np.sin(angles)
        lons = center_lon + radius_lon * np.cos(angles)
        
        coords = list(zip(lons, lats))
        circle = Polygon(coords)
        
        return circle
    
    def create_custom_polygon(
        self,
        coordinates: List[Tuple[float, float]]
    ) -> Polygon:
        """
        Create custom polygon from coordinates.
        
        Args:
            coordinates: List of (lon, lat) tuples
            
        Returns:
            Polygon: Custom area
        """
        self.logger.info(f"Creating custom polygon with {len(coordinates)} points")
        
        if len(coordinates) < 3:
            raise ValueError("Polygon requires at least 3 points")
        
        polygon = Polygon(coordinates)
        
        if not polygon.is_valid:
            self.logger.warning("Invalid polygon, attempting to fix")
            polygon = polygon.buffer(0)
        
        return polygon
    
    def select_area_by_click(
        self,
        click_lat: float,
        click_lon: float,
        buffer_km: float = 1.0
    ) -> Tuple[float, float, float, float]:
        """
        Select area around a clicked location.
        
        Args:
            click_lat: Clicked latitude
            click_lon: Clicked longitude
            buffer_km: Buffer distance in kilometers
            
        Returns:
            tuple: Bounding box around clicked point
        """
        self.logger.info(f"Selecting area around click: {click_lat}, {click_lon}")
        
        bounds = self.create_bounding_box(
            click_lat, click_lon,
            width_km=buffer_km * 2,
            height_km=buffer_km * 2
        )
        
        return bounds
    
    def detect_farm_boundary(
        self,
        center_lat: float,
        center_lon: float,
        search_radius_km: float = 2.0
    ) -> Optional[Polygon]:
        """
        Detect farm/park/campus boundary using land use data.
        
        Args:
            center_lat: Center latitude
            center_lon: Center longitude
            search_radius_km: Search radius
            
        Returns:
            Polygon: Detected boundary (simplified implementation)
        """
        self.logger.info("Detecting area boundary")
        
        # Simplified: create circular boundary
        # In production, this would query OSM for land use polygons
        boundary = self.create_circular_area(
            center_lat, center_lon, search_radius_km
        )
        
        return boundary
    
    def extract_area_of_interest(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        area_geometry: Polygon
    ) -> gpd.GeoDataFrame:
        """
        Extract buildings within area of interest.
        
        Args:
            buildings_gdf: All buildings
            area_geometry: Area of interest polygon
            
        Returns:
            GeoDataFrame: Buildings within area
        """
        self.logger.info("Extracting buildings in area of interest")
        
        # Filter buildings within area
        within_area = buildings_gdf[buildings_gdf.geometry.within(area_geometry)]
        
        self.logger.info(f"Found {len(within_area)} buildings in area")
        
        return within_area
    
    def create_grid_cells(
        self,
        bounds: Tuple[float, float, float, float],
        cell_size_km: float = 1.0
    ) -> gpd.GeoDataFrame:
        """
        Create grid cells for systematic area coverage.
        
        Args:
            bounds: Bounding box
            cell_size_km: Grid cell size in kilometers
            
        Returns:
            GeoDataFrame: Grid cells
        """
        self.logger.info(f"Creating grid with {cell_size_km} km cells")
        
        min_lon, min_lat, max_lon, max_lat = bounds
        
        # Convert cell size to degrees
        lat_degree_km = 111.32
        lon_degree_km = 111.32 * np.cos(np.radians((min_lat + max_lat) / 2))
        
        cell_size_lat = cell_size_km / lat_degree_km
        cell_size_lon = cell_size_km / lon_degree_km
        
        # Generate grid
        lats = np.arange(min_lat, max_lat, cell_size_lat)
        lons = np.arange(min_lon, max_lon, cell_size_lon)
        
        cells = []
        for i, lat in enumerate(lats):
            for j, lon in enumerate(lons):
                cell = box(lon, lat, lon + cell_size_lon, lat + cell_size_lat)
                cells.append({
                    'geometry': cell,
                    'cell_id': f"cell_{i}_{j}",
                    'center_lat': lat + cell_size_lat / 2,
                    'center_lon': lon + cell_size_lon / 2
                })
        
        grid_gdf = gpd.GeoDataFrame(cells, crs='EPSG:4326')
        
        self.logger.info(f"Created {len(grid_gdf)} grid cells")
        
        return grid_gdf


def select_area_by_click(
    click_lat: float,
    click_lon: float,
    buffer_km: float = 1.0
) -> Tuple[float, float, float, float]:
    """
    Convenience function for click-based area selection.
    
    Args:
        click_lat: Clicked latitude
        click_lon: Clicked longitude
        buffer_km: Buffer distance
        
    Returns:
        tuple: Bounding box
    """
    selector = AreaSelector()
    return selector.select_area_by_click(click_lat, click_lon, buffer_km)


def draw_custom_boundary(
    coordinates: List[Tuple[float, float]]
) -> Polygon:
    """
    Convenience function for custom boundary drawing.
    
    Args:
        coordinates: List of (lon, lat) points
        
    Returns:
        Polygon: Custom boundary
    """
    selector = AreaSelector()
    return selector.create_custom_polygon(coordinates)
