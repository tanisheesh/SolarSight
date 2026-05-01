"""MODIS data extraction functions for solar energy mapping."""

import ee
import logging
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path

from .gee_auth import GEEAuthenticator


class MODISExtractor:
    """Handles MODIS data extraction from Google Earth Engine."""
    
    def __init__(self, authenticator: GEEAuthenticator):
        """
        Initialize MODIS extractor.
        
        Args:
            authenticator: Authenticated GEE instance
        """
        self.authenticator = authenticator
        self.logger = logging.getLogger(__name__)
        
        # MODIS dataset IDs (using latest versions)
        self.MOD11A1_ID = 'MODIS/061/MOD11A1'  # Terra LST (updated to v061)
        self.MYD11A1_ID = 'MODIS/061/MYD11A1'  # Aqua LST (updated to v061)
        
    def fetch_mod11a1_data(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        bands: Optional[List[str]] = None
    ) -> ee.ImageCollection:
        """
        Fetch MOD11A1 (Terra) Land Surface Temperature data.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            bands: List of bands to select (default: LST_Day_1km, LST_Night_1km, QC_Day, QC_Night)
            
        Returns:
            ee.ImageCollection: Filtered MODIS Terra LST collection
        """
        self.authenticator.ensure_authenticated()
        
        if bands is None:
            bands = ['LST_Day_1km', 'LST_Night_1km', 'QC_Day', 'QC_Night']
            
        self.logger.info(f"Fetching MOD11A1 data from {start_date} to {end_date}")
        
        # Convert dates to strings if needed
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        try:
            collection = (ee.ImageCollection(self.MOD11A1_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area)
                         .select(bands))
            
            # Log collection size for verification
            size = collection.size().getInfo()
            self.logger.info(f"MOD11A1 collection contains {size} images")
            
            return collection
            
        except Exception as e:
            self.logger.error(f"Failed to fetch MOD11A1 data: {str(e)}")
            raise
            
    def fetch_myd11a1_data(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        bands: Optional[List[str]] = None
    ) -> ee.ImageCollection:
        """
        Fetch MYD11A1 (Aqua) Land Surface Temperature data.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            bands: List of bands to select (default: LST_Day_1km, LST_Night_1km, QC_Day, QC_Night)
            
        Returns:
            ee.ImageCollection: Filtered MODIS Aqua LST collection
        """
        self.authenticator.ensure_authenticated()
        
        if bands is None:
            bands = ['LST_Day_1km', 'LST_Night_1km', 'QC_Day', 'QC_Night']
            
        self.logger.info(f"Fetching MYD11A1 data from {start_date} to {end_date}")
        
        # Convert dates to strings if needed
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        try:
            collection = (ee.ImageCollection(self.MYD11A1_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area)
                         .select(bands))
            
            # Log collection size for verification
            size = collection.size().getInfo()
            self.logger.info(f"MYD11A1 collection contains {size} images")
            
            return collection
            
        except Exception as e:
            self.logger.error(f"Failed to fetch MYD11A1 data: {str(e)}")
            raise
            
    def fetch_combined_modis_data(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        bands: Optional[List[str]] = None
    ) -> Dict[str, ee.ImageCollection]:
        """
        Fetch both MOD11A1 and MYD11A1 data for comprehensive coverage.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            bands: List of bands to select
            
        Returns:
            dict: Dictionary with 'terra' and 'aqua' collections
        """
        self.logger.info("Fetching combined MODIS Terra and Aqua data")
        
        terra_collection = self.fetch_mod11a1_data(study_area, start_date, end_date, bands)
        aqua_collection = self.fetch_myd11a1_data(study_area, start_date, end_date, bands)
        
        return {
            'terra': terra_collection,
            'aqua': aqua_collection
        }
        
    def merge_terra_aqua_collections(
        self,
        terra_collection: ee.ImageCollection,
        aqua_collection: ee.ImageCollection
    ) -> ee.ImageCollection:
        """
        Merge Terra and Aqua collections for increased temporal coverage.
        
        Args:
            terra_collection: MOD11A1 collection
            aqua_collection: MYD11A1 collection
            
        Returns:
            ee.ImageCollection: Merged collection with both Terra and Aqua data
        """
        self.logger.info("Merging Terra and Aqua MODIS collections")
        
        try:
            # Add source property to distinguish between Terra and Aqua
            terra_with_source = terra_collection.map(
                lambda img: img.set('source', 'terra')
            )
            aqua_with_source = aqua_collection.map(
                lambda img: img.set('source', 'aqua')
            )
            
            # Merge collections
            merged = terra_with_source.merge(aqua_with_source)
            
            # Sort by acquisition time
            merged = merged.sort('system:time_start')
            
            size = merged.size().getInfo()
            self.logger.info(f"Merged collection contains {size} images")
            
            return merged
            
        except Exception as e:
            self.logger.error(f"Failed to merge collections: {str(e)}")
            raise
            
    def apply_quality_filtering(
        self,
        collection: ee.ImageCollection,
        quality_threshold: int = 2
    ) -> ee.ImageCollection:
        """
        Apply quality filtering to MODIS LST data based on QC flags.
        
        Args:
            collection: MODIS LST collection
            quality_threshold: Maximum acceptable quality level (0=best, 3=worst)
            
        Returns:
            ee.ImageCollection: Quality-filtered collection
        """
        self.logger.info(f"Applying quality filtering with threshold {quality_threshold}")
        
        def mask_poor_quality(image):
            """Mask pixels with poor quality."""
            # Extract QC bands
            qc_day = image.select('QC_Day')
            qc_night = image.select('QC_Night')
            
            # Quality flags are in bits 0-1 for both day and night
            # 0 = good quality, 1 = other quality, 2 = TBD, 3 = not produced
            day_quality = qc_day.bitwiseAnd(3)
            night_quality = qc_night.bitwiseAnd(3)
            
            # Create masks for acceptable quality
            day_mask = day_quality.lte(quality_threshold)
            night_mask = night_quality.lte(quality_threshold)
            
            # Apply masks to LST bands
            lst_day_masked = image.select('LST_Day_1km').updateMask(day_mask)
            lst_night_masked = image.select('LST_Night_1km').updateMask(night_mask)
            
            # Return image with masked LST bands and original QC bands
            return image.addBands(lst_day_masked, overwrite=True).addBands(lst_night_masked, overwrite=True)
            
        try:
            filtered_collection = collection.map(mask_poor_quality)
            self.logger.info("Quality filtering applied successfully")
            return filtered_collection
            
        except Exception as e:
            self.logger.error(f"Failed to apply quality filtering: {str(e)}")
            raise
            
    def create_study_area_geometry(
        self,
        bounds: Tuple[float, float, float, float]
    ) -> ee.Geometry:
        """
        Create ee.Geometry from bounding box coordinates.
        
        Args:
            bounds: Tuple of (min_lon, min_lat, max_lon, max_lat)
            
        Returns:
            ee.Geometry: Rectangle geometry for the study area
        """
        min_lon, min_lat, max_lon, max_lat = bounds
        
        self.logger.info(f"Creating study area geometry: {bounds}")
        
        try:
            geometry = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
            return geometry
            
        except Exception as e:
            self.logger.error(f"Failed to create geometry: {str(e)}")
            raise
            
    def get_collection_info(self, collection: ee.ImageCollection) -> Dict:
        """
        Get information about a MODIS collection.
        
        Args:
            collection: MODIS image collection
            
        Returns:
            dict: Collection information including size, date range, and bands
        """
        try:
            size = collection.size().getInfo()
            
            if size > 0:
                first_image = ee.Image(collection.first())
                last_image = ee.Image(collection.sort('system:time_start', False).first())
                
                first_date = datetime.fromtimestamp(
                    first_image.get('system:time_start').getInfo() / 1000
                ).strftime('%Y-%m-%d')
                
                last_date = datetime.fromtimestamp(
                    last_image.get('system:time_start').getInfo() / 1000
                ).strftime('%Y-%m-%d')
                
                band_names = first_image.bandNames().getInfo()
                
                info = {
                    'size': size,
                    'date_range': (first_date, last_date),
                    'bands': band_names
                }
            else:
                info = {
                    'size': 0,
                    'date_range': None,
                    'bands': []
                }
                
            return info
            
        except Exception as e:
            self.logger.error(f"Failed to get collection info: {str(e)}")
            raise
            
    def _format_date(self, date_input: Union[str, date, datetime]) -> str:
        """
        Format date input to string format expected by GEE.
        
        Args:
            date_input: Date in various formats
            
        Returns:
            str: Date formatted as 'YYYY-MM-DD'
        """
        if isinstance(date_input, str):
            return date_input
        elif isinstance(date_input, (date, datetime)):
            return date_input.strftime('%Y-%m-%d')
        else:
            raise ValueError(f"Unsupported date format: {type(date_input)}")


def create_modis_extractor(service_account_key: Optional[str] = None) -> MODISExtractor:
    """
    Convenience function to create a MODIS extractor with authentication.
    
    Args:
        service_account_key: Path to service account JSON key file
        
    Returns:
        MODISExtractor: Initialized MODIS extractor
        
    Raises:
        RuntimeError: If authentication fails
    """
    authenticator = GEEAuthenticator(service_account_key)
    authenticator.ensure_authenticated()
    return MODISExtractor(authenticator)