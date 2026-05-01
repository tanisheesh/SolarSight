"""Geocoding and address search functionality."""

import logging
import requests
from typing import Dict, List, Optional, Tuple, Any
from shapely.geometry import Point, box


class Geocoder:
    """Handles address/landmark search and geocoding."""
    
    def __init__(self, nominatim_url: str = "https://nominatim.openstreetmap.org"):
        """
        Initialize geocoder.
        
        Args:
            nominatim_url: Nominatim API endpoint
        """
        self.nominatim_url = nominatim_url
        self.logger = logging.getLogger(__name__)
        
    def geocode_address(
        self,
        address: str,
        country: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Geocode an address or landmark to coordinates.
        
        Args:
            address: Address or landmark name
            country: Country to limit search (optional)
            
        Returns:
            dict: Geocoding result with coordinates and bounds
        """
        self.logger.info(f"Geocoding address: {address}")
        
        params = {
            'q': address,
            'format': 'json',
            'limit': 1,
            'addressdetails': 1
        }
        
        if country:
            params['countrycodes'] = country
        
        try:
            response = requests.get(
                f"{self.nominatim_url}/search",
                params=params,
                headers={'User-Agent': 'SolarEnergyMapping/1.0'}
            )
            response.raise_for_status()
            
            results = response.json()
            
            if not results:
                self.logger.warning(f"No results found for: {address}")
                return None
            
            result = results[0]
            
            geocoded = {
                'address': result.get('display_name'),
                'latitude': float(result['lat']),
                'longitude': float(result['lon']),
                'bounds': self._parse_bounds(result.get('boundingbox')),
                'type': result.get('type'),
                'importance': result.get('importance')
            }
            
            self.logger.info(f"Geocoded to: {geocoded['latitude']}, {geocoded['longitude']}")
            
            return geocoded
            
        except Exception as e:
            self.logger.error(f"Geocoding failed: {str(e)}")
            return None
    
    def reverse_geocode(
        self,
        latitude: float,
        longitude: float
    ) -> Optional[Dict[str, Any]]:
        """
        Reverse geocode coordinates to address.
        
        Args:
            latitude: Latitude
            longitude: Longitude
            
        Returns:
            dict: Address information
        """
        self.logger.info(f"Reverse geocoding: {latitude}, {longitude}")
        
        params = {
            'lat': latitude,
            'lon': longitude,
            'format': 'json',
            'addressdetails': 1
        }
        
        try:
            response = requests.get(
                f"{self.nominatim_url}/reverse",
                params=params,
                headers={'User-Agent': 'SolarEnergyMapping/1.0'}
            )
            response.raise_for_status()
            
            result = response.json()
            
            address_info = {
                'display_name': result.get('display_name'),
                'address': result.get('address', {}),
                'latitude': latitude,
                'longitude': longitude
            }
            
            return address_info
            
        except Exception as e:
            self.logger.error(f"Reverse geocoding failed: {str(e)}")
            return None
    
    def search_landmarks(
        self,
        query: str,
        bounds: Optional[Tuple[float, float, float, float]] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for landmarks or places.
        
        Args:
            query: Search query
            bounds: Bounding box to limit search (min_lon, min_lat, max_lon, max_lat)
            limit: Maximum number of results
            
        Returns:
            list: List of matching landmarks
        """
        self.logger.info(f"Searching landmarks: {query}")
        
        params = {
            'q': query,
            'format': 'json',
            'limit': limit,
            'addressdetails': 1
        }
        
        if bounds:
            # Format: left,top,right,bottom
            params['viewbox'] = f"{bounds[0]},{bounds[3]},{bounds[2]},{bounds[1]}"
            params['bounded'] = 1
        
        try:
            response = requests.get(
                f"{self.nominatim_url}/search",
                params=params,
                headers={'User-Agent': 'SolarEnergyMapping/1.0'}
            )
            response.raise_for_status()
            
            results = response.json()
            
            landmarks = []
            for result in results:
                landmarks.append({
                    'name': result.get('display_name'),
                    'latitude': float(result['lat']),
                    'longitude': float(result['lon']),
                    'type': result.get('type'),
                    'importance': result.get('importance'),
                    'bounds': self._parse_bounds(result.get('boundingbox'))
                })
            
            self.logger.info(f"Found {len(landmarks)} landmarks")
            
            return landmarks
            
        except Exception as e:
            self.logger.error(f"Landmark search failed: {str(e)}")
            return []
    
    def _parse_bounds(self, boundingbox: Optional[List]) -> Optional[Tuple[float, float, float, float]]:
        """Parse bounding box from Nominatim format."""
        if not boundingbox or len(boundingbox) != 4:
            return None
        
        # Nominatim format: [min_lat, max_lat, min_lon, max_lon]
        # Convert to: (min_lon, min_lat, max_lon, max_lat)
        return (
            float(boundingbox[2]),  # min_lon
            float(boundingbox[0]),  # min_lat
            float(boundingbox[3]),  # max_lon
            float(boundingbox[1])   # max_lat
        )


def geocode_address(
    address: str,
    country: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Convenience function to geocode an address.
    
    Args:
        address: Address or landmark
        country: Country code
        
    Returns:
        dict: Geocoding result
    """
    geocoder = Geocoder()
    return geocoder.geocode_address(address, country)


def reverse_geocode(
    latitude: float,
    longitude: float
) -> Optional[Dict[str, Any]]:
    """
    Convenience function for reverse geocoding.
    
    Args:
        latitude: Latitude
        longitude: Longitude
        
    Returns:
        dict: Address information
    """
    geocoder = Geocoder()
    return geocoder.reverse_geocode(latitude, longitude)
