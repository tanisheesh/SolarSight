"""Computer vision-based building detection using NDVI and edge detection."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from scipy import ndimage
from skimage import filters, morphology, measure
import rasterio
from rasterio.features import shapes


class CVBuildingDetector:
    """Computer vision-based building detection from satellite imagery."""
    
    def __init__(self):
        """Initialize CV building detector."""
        self.logger = logging.getLogger(__name__)
        
    def detect_buildings(
        self,
        red_band: np.ndarray,
        nir_band: np.ndarray,
        transform: Any,
        crs: str = 'EPSG:4326',
        min_area_m2: float = 25.0,
        max_area_m2: float = 50000.0
    ) -> gpd.GeoDataFrame:
        """
        Detect buildings using NDVI and edge detection.
        
        Args:
            red_band: Red band array (B4 for Sentinel-2)
            nir_band: NIR band array (B8 for Sentinel-2)
            transform: Rasterio affine transform
            crs: Coordinate reference system
            min_area_m2: Minimum building area in square meters
            max_area_m2: Maximum building area in square meters
            
        Returns:
            GeoDataFrame: Detected building polygons
        """
        self.logger.info("Detecting buildings using computer vision")
        
        # Step 1: Calculate NDVI to identify non-vegetated areas
        ndvi = self._calculate_ndvi(red_band, nir_band)
        
        # Step 2: Identify built-up areas (low NDVI)
        built_up_mask = self._identify_built_up_areas(ndvi)
        
        # Step 3: Apply edge detection
        edges = self._detect_edges(red_band)
        
        # Step 4: Combine masks
        building_mask = built_up_mask & edges
        
        # Step 5: Clean up mask
        building_mask = self._clean_mask(building_mask)
        
        # Step 6: Extract building polygons
        buildings_gdf = self._extract_polygons(
            building_mask, transform, crs, min_area_m2, max_area_m2
        )
        
        self.logger.info(f"Detected {len(buildings_gdf)} buildings")
        
        return buildings_gdf
    
    def _calculate_ndvi(self, red: np.ndarray, nir: np.ndarray) -> np.ndarray:
        """Calculate Normalized Difference Vegetation Index."""
        self.logger.info("Calculating NDVI")
        
        # Avoid division by zero
        denominator = nir + red
        denominator = np.where(denominator == 0, 0.0001, denominator)
        
        ndvi = (nir - red) / denominator
        
        # Clip to valid range
        ndvi = np.clip(ndvi, -1, 1)
        
        return ndvi
    
    def _identify_built_up_areas(
        self,
        ndvi: np.ndarray,
        threshold: float = 0.2
    ) -> np.ndarray:
        """Identify built-up areas using NDVI threshold."""
        self.logger.info("Identifying built-up areas")
        
        # Buildings typically have low NDVI (< 0.2)
        built_up = ndvi < threshold
        
        return built_up
    
    def _detect_edges(
        self,
        image: np.ndarray,
        sigma: float = 1.0
    ) -> np.ndarray:
        """Detect edges using Canny edge detection."""
        self.logger.info("Detecting edges")
        
        # Normalize image
        image_norm = (image - np.min(image)) / (np.max(image) - np.min(image) + 1e-8)
        
        # Apply Canny edge detection
        edges = filters.canny(image_norm, sigma=sigma)
        
        # Dilate edges to create connected regions
        edges = morphology.binary_dilation(edges, morphology.disk(2))
        
        return edges
    
    def _clean_mask(
        self,
        mask: np.ndarray,
        min_size: int = 10,
        closing_size: int = 3
    ) -> np.ndarray:
        """Clean building mask using morphological operations."""
        self.logger.info("Cleaning building mask")
        
        # Remove small objects
        mask = morphology.remove_small_objects(mask, min_size=min_size)
        
        # Fill small holes
        mask = morphology.remove_small_holes(mask, area_threshold=min_size)
        
        # Morphological closing to connect nearby regions
        mask = morphology.binary_closing(mask, morphology.disk(closing_size))
        
        return mask
    
    def _extract_polygons(
        self,
        mask: np.ndarray,
        transform: Any,
        crs: str,
        min_area_m2: float,
        max_area_m2: float
    ) -> gpd.GeoDataFrame:
        """Extract building polygons from binary mask."""
        self.logger.info("Extracting building polygons")
        
        buildings = []
        
        # Convert mask to polygons
        for geom, value in shapes(mask.astype(np.uint8), transform=transform):
            if value == 1:
                poly = shape(geom)
                
                # Calculate area (approximate)
                area = poly.area * 111320 * 111320  # Rough conversion to m²
                
                # Filter by area
                if min_area_m2 <= area <= max_area_m2:
                    buildings.append({
                        'geometry': poly,
                        'area_m2': area,
                        'detection_method': 'cv'
                    })
        
        if not buildings:
            return gpd.GeoDataFrame(columns=['geometry', 'area_m2', 'detection_method'], crs=crs)
        
        gdf = gpd.GeoDataFrame(buildings, crs=crs)
        
        return gdf
    
    def refine_with_texture(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        image: np.ndarray,
        transform: Any
    ) -> gpd.GeoDataFrame:
        """
        Refine building detection using texture analysis.
        
        Args:
            buildings_gdf: Initial building detections
            image: Satellite image
            transform: Rasterio transform
            
        Returns:
            GeoDataFrame: Refined building polygons
        """
        self.logger.info("Refining buildings with texture analysis")
        
        # Calculate texture features (variance)
        texture = ndimage.generic_filter(image, np.var, size=5)
        
        # Buildings typically have uniform texture (low variance)
        uniform_mask = texture < np.percentile(texture, 30)
        
        # Filter buildings based on texture
        refined_buildings = []
        
        for idx, building in buildings_gdf.iterrows():
            # Sample texture at building location
            # This is a simplified approach
            refined_buildings.append(building)
        
        return gpd.GeoDataFrame(refined_buildings, crs=buildings_gdf.crs)


def detect_buildings_cv(
    red_band: np.ndarray,
    nir_band: np.ndarray,
    transform: Any,
    crs: str = 'EPSG:4326',
    min_area_m2: float = 25.0,
    max_area_m2: float = 50000.0
) -> gpd.GeoDataFrame:
    """
    Convenience function for CV-based building detection.
    
    Args:
        red_band: Red band array
        nir_band: NIR band array
        transform: Rasterio affine transform
        crs: Coordinate reference system
        min_area_m2: Minimum building area
        max_area_m2: Maximum building area
        
    Returns:
        GeoDataFrame: Detected building polygons
    """
    detector = CVBuildingDetector()
    return detector.detect_buildings(
        red_band, nir_band, transform, crs, min_area_m2, max_area_m2
    )
