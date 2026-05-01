"""Main building extraction module integrating OSM and CV detection."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import box
from shapely.ops import unary_union

from .osm_integration import OSMBuildingFetcher
from .cv_detection import CVBuildingDetector


class BuildingExtractor:
    """Comprehensive building extraction combining OSM and CV methods."""
    
    def __init__(self):
        """Initialize building extractor."""
        self.logger = logging.getLogger(__name__)
        self.osm_fetcher = OSMBuildingFetcher()
        self.cv_detector = CVBuildingDetector()
        
    def extract_buildings(
        self,
        bounds: Tuple[float, float, float, float],
        red_band: Optional[np.ndarray] = None,
        nir_band: Optional[np.ndarray] = None,
        transform: Optional[Any] = None,
        use_osm: bool = True,
        use_cv: bool = True,
        merge_results: bool = True
    ) -> gpd.GeoDataFrame:
        """
        Extract building footprints using OSM and/or CV detection.
        
        Args:
            bounds: Bounding box (min_lon, min_lat, max_lon, max_lat)
            red_band: Red band for CV detection
            nir_band: NIR band for CV detection
            transform: Rasterio transform for CV detection
            use_osm: Whether to use OSM data
            use_cv: Whether to use CV detection
            merge_results: Whether to merge OSM and CV results
            
        Returns:
            GeoDataFrame: Combined building footprints
        """
        self.logger.info("Extracting building footprints")
        
        buildings_list = []
        
        # Extract from OSM
        if use_osm:
            try:
                osm_buildings = self.osm_fetcher.fetch_buildings(bounds)
                osm_buildings = self.osm_fetcher.classify_buildings(osm_buildings)
                osm_buildings['source'] = 'osm'
                buildings_list.append(osm_buildings)
                self.logger.info(f"Extracted {len(osm_buildings)} buildings from OSM")
            except Exception as e:
                self.logger.warning(f"OSM extraction failed: {str(e)}")
        
        # Extract using CV
        if use_cv and red_band is not None and nir_band is not None and transform is not None:
            try:
                cv_buildings = self.cv_detector.detect_buildings(
                    red_band, nir_band, transform
                )
                cv_buildings['source'] = 'cv'
                cv_buildings['classification'] = 'unknown'
                buildings_list.append(cv_buildings)
                self.logger.info(f"Detected {len(cv_buildings)} buildings using CV")
            except Exception as e:
                self.logger.warning(f"CV detection failed: {str(e)}")
        
        # Combine results
        if not buildings_list:
            self.logger.warning("No buildings extracted")
            return gpd.GeoDataFrame(
                columns=['geometry', 'area_m2', 'source', 'classification'],
                crs='EPSG:4326'
            )
        
        if len(buildings_list) == 1:
            combined_buildings = buildings_list[0]
        elif merge_results:
            combined_buildings = self._merge_buildings(buildings_list)
        else:
            combined_buildings = gpd.GeoDataFrame(
                pd.concat(buildings_list, ignore_index=True),
                crs='EPSG:4326'
            )
        
        # Add unique IDs
        combined_buildings['building_id'] = [
            f"bldg_{i:06d}" for i in range(len(combined_buildings))
        ]
        
        # Calculate rooftop areas
        combined_buildings = self.calculate_rooftop_areas(combined_buildings)
        
        self.logger.info(f"Total buildings extracted: {len(combined_buildings)}")
        
        return combined_buildings
    
    def _merge_buildings(
        self,
        buildings_list: List[gpd.GeoDataFrame]
    ) -> gpd.GeoDataFrame:
        """
        Merge buildings from multiple sources, removing duplicates.
        
        Args:
            buildings_list: List of GeoDataFrames with buildings
            
        Returns:
            GeoDataFrame: Merged buildings
        """
        self.logger.info("Merging buildings from multiple sources")
        
        if len(buildings_list) == 1:
            return buildings_list[0]
        
        # Prioritize OSM data
        osm_buildings = [b for b in buildings_list if 'osm' in b['source'].iloc[0]]
        cv_buildings = [b for b in buildings_list if 'cv' in b['source'].iloc[0]]
        
        if not osm_buildings:
            return gpd.GeoDataFrame(
                pd.concat(cv_buildings, ignore_index=True),
                crs='EPSG:4326'
            )
        
        if not cv_buildings:
            return gpd.GeoDataFrame(
                pd.concat(osm_buildings, ignore_index=True),
                crs='EPSG:4326'
            )
        
        osm_gdf = osm_buildings[0]
        cv_gdf = cv_buildings[0]
        
        # Find CV buildings that don't overlap with OSM
        non_overlapping_cv = []
        
        for idx, cv_building in cv_gdf.iterrows():
            cv_geom = cv_building.geometry
            
            # Check overlap with OSM buildings
            overlaps = osm_gdf.geometry.intersects(cv_geom)
            
            if not overlaps.any():
                non_overlapping_cv.append(cv_building)
        
        # Combine OSM with non-overlapping CV buildings
        if non_overlapping_cv:
            import pandas as pd
            merged = gpd.GeoDataFrame(
                pd.concat([osm_gdf, gpd.GeoDataFrame(non_overlapping_cv)], ignore_index=True),
                crs='EPSG:4326'
            )
        else:
            merged = osm_gdf
        
        self.logger.info(f"Merged to {len(merged)} unique buildings")
        
        return merged
    
    def calculate_rooftop_areas(
        self,
        buildings_gdf: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """
        Calculate individual building rooftop areas.
        
        Args:
            buildings_gdf: GeoDataFrame with building footprints
            
        Returns:
            GeoDataFrame: Buildings with rooftop areas calculated
        """
        self.logger.info("Calculating rooftop areas")
        
        # Ensure CRS is set before projecting
        if buildings_gdf.crs is None:
            buildings_gdf = buildings_gdf.set_crs('EPSG:4326')
        
        # Convert to projected CRS for accurate area calculation
        buildings_projected = buildings_gdf.to_crs('EPSG:3857')
        
        # Calculate area in square meters
        buildings_gdf['rooftop_area_m2'] = buildings_projected.geometry.area
        
        # Estimate usable rooftop area (accounting for obstructions)
        # Assume 70% of rooftop is usable
        buildings_gdf['usable_area_m2'] = buildings_gdf['rooftop_area_m2'] * 0.7
        
        self.logger.info("Rooftop area calculation complete")
        
        return buildings_gdf
    
    def vectorize_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        simplify_tolerance: float = 0.5
    ) -> gpd.GeoDataFrame:
        """
        Vectorize and simplify building polygons.
        
        Args:
            buildings_gdf: GeoDataFrame with building footprints
            simplify_tolerance: Tolerance for polygon simplification
            
        Returns:
            GeoDataFrame: Simplified building polygons
        """
        self.logger.info("Vectorizing building polygons")
        
        # Simplify geometries
        buildings_gdf['geometry'] = buildings_gdf.geometry.simplify(
            simplify_tolerance, preserve_topology=True
        )
        
        # Remove invalid geometries
        buildings_gdf = buildings_gdf[buildings_gdf.geometry.is_valid]
        
        self.logger.info(f"Vectorization complete: {len(buildings_gdf)} valid buildings")
        
        return buildings_gdf


def create_building_extractor() -> BuildingExtractor:
    """
    Convenience function to create a building extractor.
    
    Returns:
        BuildingExtractor: Initialized building extractor
    """
    return BuildingExtractor()
