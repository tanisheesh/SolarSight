"""Change detection for building and urban development tracking."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import Polygon
from datetime import datetime


class ChangeDetector:
    """Detects changes in buildings and urban development over time."""
    
    def __init__(self):
        """Initialize change detector."""
        self.logger = logging.getLogger(__name__)
        
    def detect_building_changes(
        self,
        buildings_t1: gpd.GeoDataFrame,
        buildings_t2: gpd.GeoDataFrame,
        date_t1: str,
        date_t2: str
    ) -> Dict[str, Any]:
        """
        Detect changes between two building datasets.
        
        Args:
            buildings_t1: Buildings at time 1
            buildings_t2: Buildings at time 2
            date_t1: Date of first dataset
            date_t2: Date of second dataset
            
        Returns:
            dict: Change detection results
        """
        self.logger.info(f"Detecting changes from {date_t1} to {date_t2}")
        
        # Find new buildings (in t2 but not t1)
        new_buildings = self._find_new_buildings(buildings_t1, buildings_t2)
        
        # Find demolished buildings (in t1 but not t2)
        demolished_buildings = self._find_demolished_buildings(buildings_t1, buildings_t2)
        
        # Find modified buildings
        modified_buildings = self._find_modified_buildings(buildings_t1, buildings_t2)
        
        change_summary = {
            'period': (date_t1, date_t2),
            'total_buildings_t1': len(buildings_t1),
            'total_buildings_t2': len(buildings_t2),
            'new_buildings': len(new_buildings),
            'demolished_buildings': len(demolished_buildings),
            'modified_buildings': len(modified_buildings),
            'net_change': len(buildings_t2) - len(buildings_t1),
            'new_buildings_gdf': new_buildings,
            'demolished_buildings_gdf': demolished_buildings,
            'modified_buildings_gdf': modified_buildings
        }
        
        self.logger.info(f"Changes detected: {len(new_buildings)} new, "
                        f"{len(demolished_buildings)} demolished, "
                        f"{len(modified_buildings)} modified")
        
        return change_summary
    
    def _find_new_buildings(
        self,
        buildings_t1: gpd.GeoDataFrame,
        buildings_t2: gpd.GeoDataFrame,
        overlap_threshold: float = 0.5
    ) -> gpd.GeoDataFrame:
        """Find buildings that appear in t2 but not in t1."""
        new_buildings = []
        
        for idx, building_t2 in buildings_t2.iterrows():
            geom_t2 = building_t2.geometry
            
            # Check if this building overlaps significantly with any t1 building
            overlaps = buildings_t1.geometry.intersects(geom_t2)
            
            if not overlaps.any():
                # No overlap - this is a new building
                new_buildings.append(building_t2)
            else:
                # Check overlap percentage
                overlapping_buildings = buildings_t1[overlaps]
                max_overlap = 0
                
                for _, building_t1 in overlapping_buildings.iterrows():
                    intersection = geom_t2.intersection(building_t1.geometry).area
                    overlap_pct = intersection / geom_t2.area
                    max_overlap = max(max_overlap, overlap_pct)
                
                if max_overlap < overlap_threshold:
                    new_buildings.append(building_t2)
        
        if new_buildings:
            return gpd.GeoDataFrame(new_buildings, crs=buildings_t2.crs)
        else:
            return gpd.GeoDataFrame(columns=buildings_t2.columns, crs=buildings_t2.crs)
    
    def _find_demolished_buildings(
        self,
        buildings_t1: gpd.GeoDataFrame,
        buildings_t2: gpd.GeoDataFrame,
        overlap_threshold: float = 0.5
    ) -> gpd.GeoDataFrame:
        """Find buildings that appear in t1 but not in t2."""
        # Demolished buildings are "new" buildings when comparing t2 to t1
        return self._find_new_buildings(buildings_t2, buildings_t1, overlap_threshold)
    
    def _find_modified_buildings(
        self,
        buildings_t1: gpd.GeoDataFrame,
        buildings_t2: gpd.GeoDataFrame,
        area_change_threshold: float = 0.2
    ) -> gpd.GeoDataFrame:
        """Find buildings that have been modified (area change)."""
        modified_buildings = []
        
        for idx, building_t2 in buildings_t2.iterrows():
            geom_t2 = building_t2.geometry
            
            # Find overlapping buildings in t1
            overlaps = buildings_t1.geometry.intersects(geom_t2)
            
            if overlaps.any():
                overlapping_buildings = buildings_t1[overlaps]
                
                for _, building_t1 in overlapping_buildings.iterrows():
                    geom_t1 = building_t1.geometry
                    
                    # Calculate area change
                    area_t1 = geom_t1.area
                    area_t2 = geom_t2.area
                    
                    if area_t1 > 0:
                        area_change_pct = abs(area_t2 - area_t1) / area_t1
                        
                        if area_change_pct > area_change_threshold:
                            building_t2_copy = building_t2.copy()
                            building_t2_copy['area_change_pct'] = area_change_pct
                            building_t2_copy['previous_area'] = area_t1
                            modified_buildings.append(building_t2_copy)
                            break
        
        if modified_buildings:
            return gpd.GeoDataFrame(modified_buildings, crs=buildings_t2.crs)
        else:
            return gpd.GeoDataFrame(columns=buildings_t2.columns, crs=buildings_t2.crs)
    
    def create_before_after_comparison(
        self,
        buildings_t1: gpd.GeoDataFrame,
        buildings_t2: gpd.GeoDataFrame,
        date_t1: str,
        date_t2: str
    ) -> Dict[str, Any]:
        """
        Create comprehensive before/after comparison.
        
        Args:
            buildings_t1: Buildings at time 1
            buildings_t2: Buildings at time 2
            date_t1: Date of first dataset
            date_t2: Date of second dataset
            
        Returns:
            dict: Comparison results
        """
        self.logger.info("Creating before/after comparison")
        
        # Detect changes
        changes = self.detect_building_changes(buildings_t1, buildings_t2, date_t1, date_t2)
        
        # Calculate statistics
        total_area_t1 = buildings_t1.geometry.area.sum()
        total_area_t2 = buildings_t2.geometry.area.sum()
        
        comparison = {
            'dates': (date_t1, date_t2),
            'building_count_change': len(buildings_t2) - len(buildings_t1),
            'building_count_change_pct': ((len(buildings_t2) - len(buildings_t1)) / len(buildings_t1) * 100) 
                                         if len(buildings_t1) > 0 else 0,
            'total_area_change': total_area_t2 - total_area_t1,
            'total_area_change_pct': ((total_area_t2 - total_area_t1) / total_area_t1 * 100) 
                                     if total_area_t1 > 0 else 0,
            'changes': changes
        }
        
        return comparison


def detect_building_changes(
    buildings_t1: gpd.GeoDataFrame,
    buildings_t2: gpd.GeoDataFrame,
    date_t1: str,
    date_t2: str
) -> Dict[str, Any]:
    """
    Convenience function for change detection.
    
    Args:
        buildings_t1: Buildings at time 1
        buildings_t2: Buildings at time 2
        date_t1: Date of first dataset
        date_t2: Date of second dataset
        
    Returns:
        dict: Change detection results
    """
    detector = ChangeDetector()
    return detector.detect_building_changes(buildings_t1, buildings_t2, date_t1, date_t2)
