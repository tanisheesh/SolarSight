"""Sentinel-2 data extraction functions with cloud masking for solar energy mapping."""

import ee
import logging
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path

from .gee_auth import GEEAuthenticator


class Sentinel2Extractor:
    """Handles Sentinel-2 data extraction from Google Earth Engine with cloud masking."""
    
    def __init__(self, authenticator: GEEAuthenticator):
        """
        Initialize Sentinel-2 extractor.
        
        Args:
            authenticator: Authenticated GEE instance
        """
        self.authenticator = authenticator
        self.logger = logging.getLogger(__name__)
        
        # Sentinel-2 dataset IDs
        self.S2_SR_ID = 'COPERNICUS/S2_SR_HARMONIZED'  # Sentinel-2 Level-2A Surface Reflectance
        self.S2_CLOUD_PROBABILITY_ID = 'COPERNICUS/S2_CLOUD_PROBABILITY'  # s2cloudless cloud probability
        
    def fetch_sentinel2_data(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        bands: Optional[List[str]] = None,
        cloud_filter: float = 60.0
    ) -> ee.ImageCollection:
        """
        Fetch Sentinel-2 Level-2A Surface Reflectance data.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            bands: List of bands to select (default: B2, B3, B4, B8, B11, B12, QA60, SCL)
            cloud_filter: Maximum cloud cover percentage for initial filtering
            
        Returns:
            ee.ImageCollection: Filtered Sentinel-2 collection
        """
        self.authenticator.ensure_authenticated()
        
        if bands is None:
            # Default bands for solar analysis: Blue, Green, Red, NIR, SWIR1, SWIR2, QA, Scene Classification
            bands = ['B2', 'B3', 'B4', 'B8', 'B11', 'B12', 'QA60', 'SCL']
            
        self.logger.info(f"Fetching Sentinel-2 data from {start_date} to {end_date} with cloud filter {cloud_filter}%")
        
        # Convert dates to strings if needed
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        try:
            collection = (ee.ImageCollection(self.S2_SR_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area)
                         .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', cloud_filter))
                         .select(bands))
            
            # Log collection size for verification
            size = collection.size().getInfo()
            self.logger.info(f"Sentinel-2 collection contains {size} images")
            
            return collection
            
        except Exception as e:
            self.logger.error(f"Failed to fetch Sentinel-2 data: {str(e)}")
            raise
            
    def fetch_cloud_probability_data(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime]
    ) -> ee.ImageCollection:
        """
        Fetch s2cloudless cloud probability data.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            
        Returns:
            ee.ImageCollection: s2cloudless cloud probability collection
        """
        self.authenticator.ensure_authenticated()
        
        self.logger.info(f"Fetching s2cloudless data from {start_date} to {end_date}")
        
        # Convert dates to strings if needed
        start_str = self._format_date(start_date)
        end_str = self._format_date(end_date)
        
        try:
            collection = (ee.ImageCollection(self.S2_CLOUD_PROBABILITY_ID)
                         .filterDate(start_str, end_str)
                         .filterBounds(study_area))
            
            # Log collection size for verification
            size = collection.size().getInfo()
            self.logger.info(f"s2cloudless collection contains {size} images")
            
            return collection
            
        except Exception as e:
            self.logger.error(f"Failed to fetch s2cloudless data: {str(e)}")
            raise
            
    def join_s2_with_cloud_probability(
        self,
        s2_collection: ee.ImageCollection,
        cloud_prob_collection: ee.ImageCollection
    ) -> ee.ImageCollection:
        """
        Join Sentinel-2 collection with corresponding cloud probability data.
        
        Args:
            s2_collection: Sentinel-2 surface reflectance collection
            cloud_prob_collection: s2cloudless cloud probability collection
            
        Returns:
            ee.ImageCollection: Joined collection with cloud probability band added
        """
        self.logger.info("Joining Sentinel-2 with cloud probability data")
        
        try:
            # Define join filter - match images by date and location
            join_filter = ee.Filter.equals(
                leftField='system:index',
                rightField='system:index'
            )
            
            # Create the join
            joined = ee.ImageCollection(
                ee.Join.saveFirst('cloud_prob').apply(
                    primary=s2_collection,
                    secondary=cloud_prob_collection,
                    condition=join_filter
                )
            )
            
            # Add cloud probability as a band to each image
            def add_cloud_prob_band(image):
                cloud_prob = ee.Image(image.get('cloud_prob')).select('probability')
                return image.addBands(cloud_prob.rename('cloud_probability'))
                
            joined_with_bands = joined.map(add_cloud_prob_band)
            
            size = joined_with_bands.size().getInfo()
            self.logger.info(f"Joined collection contains {size} images")
            
            return joined_with_bands
            
        except Exception as e:
            self.logger.error(f"Failed to join collections: {str(e)}")
            raise
            
    def fetch_sentinel2_with_cloud_masking(
        self,
        study_area: ee.Geometry,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
        bands: Optional[List[str]] = None,
        cloud_filter: float = 60.0,
        cloud_prob_threshold: float = 50.0,
        apply_cloud_mask: bool = True
    ) -> ee.ImageCollection:
        """
        Fetch Sentinel-2 data with integrated cloud masking using s2cloudless.
        
        Args:
            study_area: Geographic bounds as ee.Geometry
            start_date: Start date for temporal filtering
            end_date: End date for temporal filtering
            bands: List of bands to select
            cloud_filter: Maximum cloud cover percentage for initial filtering
            cloud_prob_threshold: Cloud probability threshold for masking (0-100)
            apply_cloud_mask: Whether to apply cloud mask to the data
            
        Returns:
            ee.ImageCollection: Sentinel-2 collection with cloud masking applied
        """
        self.logger.info("Fetching Sentinel-2 data with cloud masking")
        
        # Fetch Sentinel-2 data
        s2_collection = self.fetch_sentinel2_data(
            study_area, start_date, end_date, bands, cloud_filter
        )
        
        # Fetch cloud probability data
        cloud_prob_collection = self.fetch_cloud_probability_data(
            study_area, start_date, end_date
        )
        
        # Join collections
        joined_collection = self.join_s2_with_cloud_probability(
            s2_collection, cloud_prob_collection
        )
        
        if apply_cloud_mask:
            # Apply cloud masking
            masked_collection = self.apply_cloud_mask(
                joined_collection, cloud_prob_threshold
            )
            return masked_collection
        else:
            return joined_collection
            
    def apply_cloud_mask(
        self,
        collection: ee.ImageCollection,
        cloud_prob_threshold: float = 50.0,
        buffer_distance: int = 50
    ) -> ee.ImageCollection:
        """
        Apply cloud mask to Sentinel-2 collection using cloud probability.
        
        Args:
            collection: Sentinel-2 collection with cloud probability band
            cloud_prob_threshold: Cloud probability threshold for masking (0-100)
            buffer_distance: Buffer distance around clouds in meters
            
        Returns:
            ee.ImageCollection: Cloud-masked collection
        """
        self.logger.info(f"Applying cloud mask with threshold {cloud_prob_threshold}%")
        
        def mask_clouds(image):
            """Apply cloud mask to individual image."""
            # Get cloud probability
            cloud_prob = image.select('cloud_probability')
            
            # Create cloud mask
            is_cloud = cloud_prob.gt(cloud_prob_threshold)
            
            # Buffer clouds to account for cloud shadows and edge effects
            if buffer_distance > 0:
                is_cloud = is_cloud.focal_max(
                    radius=buffer_distance, 
                    kernelType='circle', 
                    units='meters'
                )
            
            # Create clear sky mask (inverse of cloud mask)
            clear_sky_mask = is_cloud.Not()
            
            # Apply mask to all bands except cloud_probability
            optical_bands = image.select(['B.*', 'QA60', 'SCL'])
            masked_optical = optical_bands.updateMask(clear_sky_mask)
            
            # Keep cloud probability band unmasked for analysis
            cloud_prob_band = image.select('cloud_probability')
            
            # Combine masked optical bands with cloud probability
            return masked_optical.addBands(cloud_prob_band)
            
        try:
            masked_collection = collection.map(mask_clouds)
            self.logger.info("Cloud masking applied successfully")
            return masked_collection
            
        except Exception as e:
            self.logger.error(f"Failed to apply cloud mask: {str(e)}")
            raise
            
    def calculate_cloud_frequency(
        self,
        collection: ee.ImageCollection,
        cloud_prob_threshold: float = 50.0
    ) -> ee.Image:
        """
        Calculate cloud cover frequency from Sentinel-2 collection.
        
        Args:
            collection: Sentinel-2 collection with cloud probability band
            cloud_prob_threshold: Cloud probability threshold for cloud detection
            
        Returns:
            ee.Image: Cloud frequency image (0-1, where 1 = always cloudy)
        """
        self.logger.info("Calculating cloud cover frequency")
        
        try:
            def identify_clouds(image):
                """Identify clouds in individual image."""
                cloud_prob = image.select('cloud_probability')
                is_cloud = cloud_prob.gt(cloud_prob_threshold)
                return is_cloud.rename('cloud_mask')
                
            # Map cloud identification over collection
            cloud_masks = collection.map(identify_clouds)
            
            # Calculate mean cloud frequency
            cloud_frequency = cloud_masks.mean().rename('cloud_frequency')
            
            self.logger.info("Cloud frequency calculation completed")
            return cloud_frequency
            
        except Exception as e:
            self.logger.error(f"Failed to calculate cloud frequency: {str(e)}")
            raise
            
    def apply_scene_classification_mask(
        self,
        collection: ee.ImageCollection,
        valid_classes: Optional[List[int]] = None
    ) -> ee.ImageCollection:
        """
        Apply Scene Classification Layer (SCL) mask to filter out unwanted pixels.
        
        Args:
            collection: Sentinel-2 collection with SCL band
            valid_classes: List of valid SCL class values (default: vegetation, bare soil, water)
            
        Returns:
            ee.ImageCollection: SCL-masked collection
        """
        if valid_classes is None:
            # Default valid classes: vegetation (4), bare soil (5), water (6), unclassified (7)
            valid_classes = [4, 5, 6, 7]
            
        self.logger.info(f"Applying SCL mask with valid classes: {valid_classes}")
        
        def apply_scl_mask(image):
            """Apply SCL mask to individual image."""
            scl = image.select('SCL')
            
            # Create mask for valid classes
            valid_mask = scl.eq(valid_classes[0])
            for class_val in valid_classes[1:]:
                valid_mask = valid_mask.Or(scl.eq(class_val))
                
            # Apply mask to all bands
            return image.updateMask(valid_mask)
            
        try:
            masked_collection = collection.map(apply_scl_mask)
            self.logger.info("SCL masking applied successfully")
            return masked_collection
            
        except Exception as e:
            self.logger.error(f"Failed to apply SCL mask: {str(e)}")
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
        Get information about a Sentinel-2 collection.
        
        Args:
            collection: Sentinel-2 image collection
            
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


def create_sentinel2_extractor(service_account_key: Optional[str] = None) -> Sentinel2Extractor:
    """
    Convenience function to create a Sentinel-2 extractor with authentication.
    
    Args:
        service_account_key: Path to service account JSON key file
        
    Returns:
        Sentinel2Extractor: Initialized Sentinel-2 extractor
        
    Raises:
        RuntimeError: If authentication fails
    """
    authenticator = GEEAuthenticator(service_account_key)
    authenticator.ensure_authenticated()
    return Sentinel2Extractor(authenticator)