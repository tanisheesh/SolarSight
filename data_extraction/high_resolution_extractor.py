"""High-resolution satellite data extraction for precision mapping (10m resolution)."""

import ee
import logging
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path

from .gee_auth import GEEAuthenticator


class HighResolutionExtractor:
    """Handles high-resolution satellite data extraction for building-level precision mapping."""
    
    def __init__(self, authenticator: GEEAuthenticator):
        """
        Initialize high-resolution extractor.
        
        Args:
            authenticator: Authenticated GEE instance
        """
        self.authenticator = authenticator
        self.logger = logging.getLogger(__name__)
        
        # High-resolution dataset IDs
        self.S2_SR_ID = 'COPERNICUS/S2_SR_HARMONIZED'  # Sentinel-2 10m resolution
        self.S2_CLOUD_PROBABILITY_ID = 'COPERNICUS/S2_CLOUD_PROBABILITY'
        self.NICFI_ID = 'projects/planet-nicfi/assets/basemaps/americas'  # NICFI 4.77m
        
    def fetch_sentinel2_10m(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        cloud_filter: float = 20.0,
        select_latest: bool = True
    ) -> ee.Image:
        """
        Fetch Sentinel-2 data at 10m resolution (B2, B3, B4, B8 bands).
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            cloud_filter: Maximum cloud cover percentage
            select_latest: If True, select the latest available image
            
        Returns:
            ee.Image: Sentinel-2 composite at 10m resolution
        """
        self.authenticator.ensure_authenticated()
        
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        self.logger.info(f"Fetching Sentinel-2 10m data from {start_str} to {end_str}")
        
        try:
            # Fetch collection with 10m bands
            collection = (ee.ImageCollection(self.S2_SR_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area)
                         .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', cloud_filter))
                         .select(['B2', 'B3', 'B4', 'B8']))  # 10m bands only
            
            size = collection.size().getInfo()
            self.logger.info(f"Found {size} Sentinel-2 images")
            
            if size == 0:
                raise ValueError("No Sentinel-2 images found for the specified criteria")
            
            if select_latest:
                # Get the most recent image
                image = collection.sort('system:time_start', False).first()
                image_date = datetime.fromtimestamp(
                    image.get('system:time_start').getInfo() / 1000
                ).strftime('%Y-%m-%d')
                self.logger.info(f"Selected latest image from {image_date}")
            else:
                # Create median composite
                image = collection.median()
                self.logger.info("Created median composite")
            
            return image
            
        except Exception as e:
            self.logger.error(f"Failed to fetch Sentinel-2 10m data: {str(e)}")
            raise
    
    def fetch_latest_imagery_date(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        cloud_filter: float = 20.0
    ) -> Optional[str]:
        """
        Detect the latest available imagery date for the study area.
        
        Args:
            study_area: Geographic bounds
            start_date: Start date for search
            end_date: End date for search
            cloud_filter: Maximum cloud cover percentage
            
        Returns:
            str: Latest image date in 'YYYY-MM-DD' format, or None if no images found
        """
        self.authenticator.ensure_authenticated()
        
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        self.logger.info("Detecting latest imagery date")
        
        try:
            collection = (ee.ImageCollection(self.S2_SR_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area)
                         .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', cloud_filter)))
            
            size = collection.size().getInfo()
            
            if size == 0:
                self.logger.warning("No images found")
                return None
            
            latest_image = collection.sort('system:time_start', False).first()
            latest_date = datetime.fromtimestamp(
                latest_image.get('system:time_start').getInfo() / 1000
            ).strftime('%Y-%m-%d')
            
            self.logger.info(f"Latest imagery date: {latest_date}")
            return latest_date
            
        except Exception as e:
            self.logger.error(f"Failed to detect latest imagery date: {str(e)}")
            return None

    def fetch_high_resolution_composite(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        cloud_prob_threshold: float = 40.0,
        resolution: int = 10
    ) -> ee.Image:
        """
        Create cloud-free high-resolution composite with automatic latest imagery selection.
        
        Args:
            study_area: Geographic bounds
            start_date: Start date
            end_date: End date
            cloud_prob_threshold: Cloud probability threshold for masking
            resolution: Target resolution in meters (default: 10)
            
        Returns:
            ee.Image: Cloud-free composite at specified resolution
        """
        self.authenticator.ensure_authenticated()
        
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        self.logger.info(f"Creating high-resolution composite at {resolution}m")
        
        try:
            # Fetch Sentinel-2 collection
            s2_collection = (ee.ImageCollection(self.S2_SR_ID)
                            .filterDate(start_str, end_str)
                            .filterBounds(study_area)
                            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60)))
            
            # Fetch cloud probability
            cloud_collection = (ee.ImageCollection(self.S2_CLOUD_PROBABILITY_ID)
                               .filterDate(start_str, end_str)
                               .filterBounds(study_area))
            
            # Join collections
            joined = self._join_s2_with_clouds(s2_collection, cloud_collection)
            
            # Apply cloud masking
            def mask_clouds(image):
                cloud_prob = ee.Image(image.get('cloud_prob')).select('probability')
                is_cloud = cloud_prob.gt(cloud_prob_threshold)
                return image.updateMask(is_cloud.Not())
            
            masked = joined.map(mask_clouds)
            
            # Select 10m bands and create composite
            composite = masked.select(['B2', 'B3', 'B4', 'B8']).median()
            
            self.logger.info("High-resolution composite created successfully")
            return composite
            
        except Exception as e:
            self.logger.error(f"Failed to create high-resolution composite: {str(e)}")
            raise
    
    def fetch_gee_basemap(
        self,
        study_area: ee.Geometry,
        resolution: int = 10
    ) -> ee.Image:
        """
        Fetch Google Earth Engine high-resolution basemap overlay.
        
        Args:
            study_area: Geographic bounds
            resolution: Target resolution in meters
            
        Returns:
            ee.Image: High-resolution basemap
        """
        self.authenticator.ensure_authenticated()
        
        self.logger.info("Fetching GEE high-resolution basemap")
        
        try:
            # Use Sentinel-2 mosaic as basemap
            basemap = (ee.ImageCollection(self.S2_SR_ID)
                      .filterBounds(study_area)
                      .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
                      .select(['B4', 'B3', 'B2'])  # RGB
                      .median())
            
            self.logger.info("Basemap fetched successfully")
            return basemap
            
        except Exception as e:
            self.logger.error(f"Failed to fetch basemap: {str(e)}")
            raise
    
    def get_imagery_quality_assessment(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime]
    ) -> Dict[str, any]:
        """
        Assess imagery quality for the study area.
        
        Args:
            study_area: Geographic bounds
            start_date: Start date
            end_date: End date
            
        Returns:
            dict: Quality assessment metrics
        """
        self.authenticator.ensure_authenticated()
        
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        self.logger.info("Assessing imagery quality")
        
        try:
            collection = (ee.ImageCollection(self.S2_SR_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area))
            
            size = collection.size().getInfo()
            
            if size == 0:
                return {
                    'total_images': 0,
                    'cloud_free_images': 0,
                    'average_cloud_cover': None,
                    'latest_date': None
                }
            
            # Calculate statistics
            cloud_covers = collection.aggregate_array('CLOUDY_PIXEL_PERCENTAGE').getInfo()
            cloud_free_count = len([c for c in cloud_covers if c < 20])
            avg_cloud = sum(cloud_covers) / len(cloud_covers)
            
            latest_image = collection.sort('system:time_start', False).first()
            latest_date = datetime.fromtimestamp(
                latest_image.get('system:time_start').getInfo() / 1000
            ).strftime('%Y-%m-%d')
            
            quality_assessment = {
                'total_images': size,
                'cloud_free_images': cloud_free_count,
                'average_cloud_cover': avg_cloud,
                'latest_date': latest_date,
                'min_cloud_cover': min(cloud_covers),
                'max_cloud_cover': max(cloud_covers)
            }
            
            self.logger.info(f"Quality assessment: {cloud_free_count}/{size} cloud-free images")
            return quality_assessment
            
        except Exception as e:
            self.logger.error(f"Failed to assess imagery quality: {str(e)}")
            raise
    
    def _join_s2_with_clouds(
        self,
        s2_collection: ee.ImageCollection,
        cloud_collection: ee.ImageCollection
    ) -> ee.ImageCollection:
        """Join Sentinel-2 with cloud probability data."""
        join_filter = ee.Filter.equals(
            leftField='system:index',
            rightField='system:index'
        )
        
        joined = ee.ImageCollection(
            ee.Join.saveFirst('cloud_prob').apply(
                primary=s2_collection,
                secondary=cloud_collection,
                condition=join_filter
            )
        )
        
        return joined
    
    def _format_date(self, date_input: Union[str, date, datetime]) -> str:
        """Format date to 'YYYY-MM-DD' string."""
        if isinstance(date_input, str):
            return date_input
        elif isinstance(date_input, (date, datetime)):
            return date_input.strftime('%Y-%m-%d')
        else:
            raise ValueError(f"Unsupported date format: {type(date_input)}")


def create_high_resolution_extractor(
    service_account_key: Optional[str] = None
) -> HighResolutionExtractor:
    """
    Convenience function to create a high-resolution extractor with authentication.
    
    Args:
        service_account_key: Path to service account JSON key file
        
    Returns:
        HighResolutionExtractor: Initialized high-resolution extractor
    """
    from .gee_auth import GEEAuthenticator
    authenticator = GEEAuthenticator(service_account_key)
    authenticator.ensure_authenticated()
    return HighResolutionExtractor(authenticator)
