"""OpenStreetMap building footprint integration."""

import logging
import requests
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon, shape
import time


class OSMBuildingFetcher:
    """Fetches building footprints from OpenStreetMap using Overpass API."""
    
    # Multiple Overpass API mirrors for fallback
    OVERPASS_SERVERS = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    ]
    
    def __init__(self, overpass_url: str = None):
        self.overpass_url = overpass_url  # kept for compatibility, ignored now
        self.logger = logging.getLogger(__name__)
        
    def fetch_buildings(
        self,
        bounds: Tuple[float, float, float, float],
        building_types: Optional[List[str]] = None,
        timeout: int = 45,
        max_retries: int = 1
    ) -> gpd.GeoDataFrame:
        """
        Fetch building footprints from OSM for the specified area.
        Tries multiple Overpass servers automatically on failure.
        """
        min_lon, min_lat, max_lon, max_lat = bounds
        self.logger.info(f"Fetching OSM buildings for bounds: {bounds}")

        # Warn if area is very large (will be slow / timeout)
        lat_span = max_lat - min_lat
        lon_span = max_lon - min_lon
        if lat_span > 0.1 or lon_span > 0.1:
            self.logger.warning(
                f"Large area requested ({lat_span:.3f}° x {lon_span:.3f}°). "
                "Consider using a smaller bounding box to avoid timeouts."
            )

        query = self._build_overpass_query(bounds, building_types, timeout)

        # Try each server in order
        last_error = None
        for server in self.OVERPASS_SERVERS:
            for attempt in range(max_retries):
                try:
                    self.logger.info(f"Trying {server} (attempt {attempt+1})")
                    response = requests.post(
                        server,
                        data={"data": query},
                        timeout=timeout + 30,
                        headers={"User-Agent": "SolarSight/1.0"},
                    )
                    response.raise_for_status()
                    data = response.json()
                    buildings_gdf = self._parse_osm_response(data)
                    self.logger.info(f"Fetched {len(buildings_gdf)} buildings from {server}")
                    return buildings_gdf
                except requests.exceptions.Timeout:
                    last_error = f"Timeout on {server}"
                    self.logger.warning(last_error)
                    break  # timeout → try next server immediately
                except requests.exceptions.RequestException as e:
                    last_error = str(e)
                    self.logger.warning(f"Attempt {attempt+1} on {server} failed: {last_error}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)

        self.logger.error(f"All servers failed. Last error: {last_error}")
        raise RuntimeError(f"OSM fetch failed on all servers: {last_error}")
    
    def _build_overpass_query(
        self,
        bounds: Tuple[float, float, float, float],
        building_types: Optional[List[str]],
        timeout: int
    ) -> str:
        """Build Overpass QL query for buildings."""
        min_lon, min_lat, max_lon, max_lat = bounds
        bbox = f"{min_lat},{min_lon},{max_lat},{max_lon}"
        
        if building_types:
            type_filter = '|'.join(building_types)
            building_filter = f'["building"~"{type_filter}"]'
        else:
            building_filter = '["building"]'
        
        # Use 'out body geom' for faster response vs 'out geom'
        query = (
            f"[out:json][timeout:{timeout}];"
            f"(way{building_filter}({bbox}););"
            f"out body geom qt;"
        )
        
        return query
    
    def _parse_osm_response(self, data: Dict) -> gpd.GeoDataFrame:
        """Parse OSM Overpass API response into GeoDataFrame."""
        buildings = []
        
        for element in data.get('elements', []):
            try:
                # Extract geometry
                if element['type'] == 'way':
                    coords = [(node['lon'], node['lat']) for node in element.get('geometry', [])]
                    if len(coords) >= 3:
                        geom = Polygon(coords)
                    else:
                        continue
                elif element['type'] == 'relation':
                    # Handle multipolygon relations
                    geom = self._parse_relation_geometry(element)
                    if geom is None:
                        continue
                else:
                    continue
                
                # Extract attributes
                tags = element.get('tags', {})
                building_data = {
                    'osm_id': element.get('id'),
                    'building_type': tags.get('building', 'yes'),
                    'name': tags.get('name'),
                    'height': self._parse_height(tags.get('height')),
                    'levels': self._parse_levels(tags.get('building:levels')),
                    'geometry': geom
                }
                
                buildings.append(building_data)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse element {element.get('id')}: {str(e)}")
                continue
        
        if not buildings:
            return gpd.GeoDataFrame(columns=['osm_id', 'building_type', 'name', 'height', 'levels', 'geometry'],
                                    crs='EPSG:4326')
        
        gdf = gpd.GeoDataFrame(buildings, crs='EPSG:4326')
        
        # Calculate rooftop area in projected CRS
        gdf_proj = gdf.to_crs('EPSG:3857')
        gdf['area_m2'] = gdf_proj.geometry.area
        
        return gdf
    
    def _parse_relation_geometry(self, relation: Dict) -> Optional[Polygon]:
        """Parse multipolygon relation geometry."""
        try:
            outer_ways = []
            inner_ways = []
            
            for member in relation.get('members', []):
                if member.get('role') == 'outer' and 'geometry' in member:
                    coords = [(node['lon'], node['lat']) for node in member['geometry']]
                    if len(coords) >= 3:
                        outer_ways.append(coords)
                elif member.get('role') == 'inner' and 'geometry' in member:
                    coords = [(node['lon'], node['lat']) for node in member['geometry']]
                    if len(coords) >= 3:
                        inner_ways.append(coords)
            
            if outer_ways:
                # Create polygon with holes
                exterior = outer_ways[0]
                interiors = inner_ways if inner_ways else None
                return Polygon(exterior, interiors)
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Failed to parse relation geometry: {str(e)}")
            return None
    
    def _parse_height(self, height_str: Optional[str]) -> Optional[float]:
        """Parse building height from OSM tag."""
        if not height_str:
            return None
        
        try:
            # Remove units and convert to float
            height_str = height_str.lower().replace('m', '').replace('ft', '').strip()
            return float(height_str)
        except (ValueError, AttributeError):
            return None
    
    def _parse_levels(self, levels_str: Optional[str]) -> Optional[int]:
        """Parse building levels from OSM tag."""
        if not levels_str:
            return None
        
        try:
            return int(float(levels_str))
        except (ValueError, AttributeError):
            return None
    
    def classify_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """
        Classify buildings into categories (residential, commercial, industrial).
        
        Args:
            buildings_gdf: GeoDataFrame with building footprints
            
        Returns:
            GeoDataFrame: Buildings with classification added
        """
        self.logger.info("Classifying buildings")
        
        def classify_building(row):
            building_type = str(row['building_type'] if 'building_type' in row.index else 'yes').lower()
            area = float(row['area_m2'] if 'area_m2' in row.index else 0) or 0

            if any(t in building_type for t in ['house', 'residential', 'apartments', 'detached', 'terrace']):
                return 'residential'
            elif any(t in building_type for t in ['commercial', 'retail', 'office', 'shop', 'mall']):
                return 'commercial'
            elif any(t in building_type for t in ['industrial', 'warehouse', 'factory', 'manufacture']):
                return 'industrial'
            elif any(t in building_type for t in ['school', 'hospital', 'university', 'government', 'public']):
                return 'institutional'
            else:
                if area > 5000:
                    return 'commercial'
                elif area > 1000:
                    return 'institutional'
                else:
                    return 'residential'

        buildings_gdf['classification'] = buildings_gdf.apply(classify_building, axis=1)
        
        self.logger.info(f"Classification complete: {buildings_gdf['classification'].value_counts().to_dict()}")
        
        return buildings_gdf


def fetch_osm_buildings(
    bounds: Tuple[float, float, float, float],
    building_types: Optional[List[str]] = None,
    classify: bool = True
) -> gpd.GeoDataFrame:
    """
    Convenience function to fetch and classify OSM buildings.
    
    Args:
        bounds: Bounding box (min_lon, min_lat, max_lon, max_lat)
        building_types: Filter by building types
        classify: Whether to classify buildings
        
    Returns:
        GeoDataFrame: Building footprints with attributes
    """
    fetcher = OSMBuildingFetcher()
    buildings = fetcher.fetch_buildings(bounds, building_types)
    
    if classify and len(buildings) > 0:
        buildings = fetcher.classify_buildings(buildings)
    
    return buildings
