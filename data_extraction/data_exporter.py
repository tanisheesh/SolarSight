"""Data export functionality for Google Earth Engine data with metadata preservation."""

import ee
import logging
import json
import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union, Any, Tuple
import pandas as pd
import numpy as np

from .gee_auth import GEEAuthenticator


class DataExporter:
    """Handles data export from Google Earth Engine with metadata preservation."""
    
    def __init__(self, authenticator: GEEAuthenticator):
        """
        Initialize data exporter.
        
        Args:
            authenticator: Authenticated GEE instance
        """
        self.authenticator = authenticator
        self.logger = logging.getLogger(__name__)
        
    def export_to_geotiff(
        self,
        image: ee.Image,
        output_path: Union[str, Path],
        study_area: ee.Geometry,
        scale: float = 1000.0,
        crs: str = 'EPSG:4326',
        max_pixels: int = 1e9,
        file_per_band: bool = False,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export Google Earth Engine image to GeoTIFF format.
        
        Args:
            image: ee.Image to export
            output_path: Path for output GeoTIFF file
            study_area: Geographic bounds for export
            scale: Pixel resolution in meters
            crs: Coordinate reference system
            max_pixels: Maximum number of pixels to export
            file_per_band: Whether to export each band as separate file
            metadata: Additional metadata to preserve
            
        Returns:
            dict: Export task information and metadata
        """
        self.authenticator.ensure_authenticated()
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Exporting image to GeoTIFF: {output_path}")
        
        try:
            # Get image information
            image_info = self._get_image_info(image)
            
            # Prepare export parameters
            export_params = {
                'image': image,
                'description': f'export_{output_path.stem}',
                'folder': 'solar_energy_mapping',
                'fileNamePrefix': output_path.stem,
                'scale': scale,
                'region': study_area,
                'crs': crs,
                'maxPixels': int(max_pixels)
            }
            
            # Add filePerBand only if True (GEE doesn't accept False)
            if file_per_band:
                export_params['filePerBand'] = True
            
            # Start export task
            task = ee.batch.Export.image.toDrive(**export_params)
            task.start()
            
            # Prepare metadata
            export_metadata = {
                'export_info': {
                    'output_path': str(output_path),
                    'export_time': datetime.now().isoformat(),
                    'scale': scale,
                    'crs': crs,
                    'max_pixels': max_pixels,
                    'file_per_band': file_per_band
                },
                'image_info': image_info,
                'task_info': {
                    'task_id': task.id,
                    'task_status': task.status()['state']
                }
            }
            
            # Add custom metadata if provided
            if metadata:
                export_metadata['custom_metadata'] = metadata
                
            # Save metadata to JSON file
            metadata_path = output_path.with_suffix('.json')
            self._save_metadata(export_metadata, metadata_path)
            
            self.logger.info(f"Export task started with ID: {task.id}")
            self.logger.info(f"Metadata saved to: {metadata_path}")
            
            return export_metadata
            
        except Exception as e:
            self.logger.error(f"Failed to export GeoTIFF: {str(e)}")
            raise
            
    def export_collection_to_geotiff(
        self,
        collection: ee.ImageCollection,
        output_dir: Union[str, Path],
        study_area: ee.Geometry,
        scale: float = 1000.0,
        crs: str = 'EPSG:4326',
        max_pixels: int = 1e9,
        composite_method: str = 'median',
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export image collection to GeoTIFF, either as composite or individual images.
        
        Args:
            collection: ee.ImageCollection to export
            output_dir: Directory for output files
            study_area: Geographic bounds for export
            scale: Pixel resolution in meters
            crs: Coordinate reference system
            max_pixels: Maximum number of pixels to export
            composite_method: Method for creating composite ('median', 'mean', 'max', 'min')
            metadata: Additional metadata to preserve
            
        Returns:
            dict: Export information and metadata
        """
        self.authenticator.ensure_authenticated()
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Exporting collection to GeoTIFF in: {output_dir}")
        
        try:
            # Get collection information
            collection_info = self._get_collection_info(collection)
            
            # Create composite image
            if composite_method == 'median':
                composite = collection.median()
            elif composite_method == 'mean':
                composite = collection.mean()
            elif composite_method == 'max':
                composite = collection.max()
            elif composite_method == 'min':
                composite = collection.min()
            else:
                raise ValueError(f"Unsupported composite method: {composite_method}")
                
            # Export composite
            composite_path = output_dir / f"composite_{composite_method}.tif"
            composite_metadata = self.export_to_geotiff(
                composite, composite_path, study_area, scale, crs, max_pixels,
                metadata={'composite_method': composite_method, 'source': 'collection'}
            )
            
            # Prepare collection metadata
            export_metadata = {
                'collection_info': collection_info,
                'composite_info': composite_metadata,
                'export_settings': {
                    'output_dir': str(output_dir),
                    'composite_method': composite_method,
                    'scale': scale,
                    'crs': crs
                }
            }
            
            # Add custom metadata if provided
            if metadata:
                export_metadata['custom_metadata'] = metadata
                
            # Save collection metadata
            metadata_path = output_dir / "collection_metadata.json"
            self._save_metadata(export_metadata, metadata_path)
            
            self.logger.info(f"Collection export completed: {output_dir}")
            
            return export_metadata
            
        except Exception as e:
            self.logger.error(f"Failed to export collection: {str(e)}")
            raise
            
    def export_to_csv(
        self,
        image: ee.Image,
        output_path: Union[str, Path],
        study_area: ee.Geometry,
        scale: float = 1000.0,
        max_pixels: int = 1e6,
        include_coordinates: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export Google Earth Engine image data to CSV format.
        
        Args:
            image: ee.Image to export
            output_path: Path for output CSV file
            study_area: Geographic bounds for export
            scale: Pixel resolution in meters
            max_pixels: Maximum number of pixels to export
            include_coordinates: Whether to include lat/lon coordinates
            metadata: Additional metadata to preserve
            
        Returns:
            dict: Export information and metadata
        """
        self.authenticator.ensure_authenticated()
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Exporting image to CSV: {output_path}")
        
        try:
            # Add coordinates if requested
            if include_coordinates:
                # Add longitude and latitude bands
                coords = ee.Image.pixelLonLat()
                image_with_coords = image.addBands(coords)
            else:
                image_with_coords = image
                
            # Sample the image to get pixel values
            sample = image_with_coords.sample(
                region=study_area,
                scale=scale,
                numPixels=int(max_pixels),
                geometries=True
            )
            
            # Get the data as a list of features
            sample_list = sample.getInfo()
            
            # Convert to pandas DataFrame
            data_rows = []
            for feature in sample_list['features']:
                properties = feature['properties']
                if include_coordinates and 'geometry' in feature:
                    coords = feature['geometry']['coordinates']
                    properties['longitude'] = coords[0]
                    properties['latitude'] = coords[1]
                data_rows.append(properties)
                
            df = pd.DataFrame(data_rows)
            
            # Save to CSV
            df.to_csv(output_path, index=False)
            
            # Get image information
            image_info = self._get_image_info(image)
            
            # Prepare metadata
            export_metadata = {
                'export_info': {
                    'output_path': str(output_path),
                    'export_time': datetime.now().isoformat(),
                    'format': 'CSV',
                    'scale': scale,
                    'max_pixels': max_pixels,
                    'include_coordinates': include_coordinates,
                    'total_pixels_exported': len(df)
                },
                'image_info': image_info,
                'data_summary': {
                    'columns': list(df.columns),
                    'row_count': len(df),
                    'data_types': df.dtypes.to_dict()
                }
            }
            
            # Add custom metadata if provided
            if metadata:
                export_metadata['custom_metadata'] = metadata
                
            # Save metadata
            metadata_path = output_path.with_suffix('.json')
            self._save_metadata(export_metadata, metadata_path)
            
            self.logger.info(f"CSV export completed: {output_path}")
            self.logger.info(f"Exported {len(df)} pixels with {len(df.columns)} bands")
            
            return export_metadata
            
        except Exception as e:
            self.logger.error(f"Failed to export CSV: {str(e)}")
            raise
            
    def export_collection_to_csv(
        self,
        collection: ee.ImageCollection,
        output_path: Union[str, Path],
        study_area: ee.Geometry,
        scale: float = 1000.0,
        max_pixels: int = 1e6,
        temporal_aggregation: str = 'median',
        include_coordinates: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export image collection to CSV format with temporal aggregation.
        
        Args:
            collection: ee.ImageCollection to export
            output_path: Path for output CSV file
            study_area: Geographic bounds for export
            scale: Pixel resolution in meters
            max_pixels: Maximum number of pixels to export
            temporal_aggregation: Temporal aggregation method
            include_coordinates: Whether to include lat/lon coordinates
            metadata: Additional metadata to preserve
            
        Returns:
            dict: Export information and metadata
        """
        self.logger.info(f"Exporting collection to CSV with {temporal_aggregation} aggregation")
        
        try:
            # Create temporal composite
            if temporal_aggregation == 'median':
                composite = collection.median()
            elif temporal_aggregation == 'mean':
                composite = collection.mean()
            elif temporal_aggregation == 'max':
                composite = collection.max()
            elif temporal_aggregation == 'min':
                composite = collection.min()
            else:
                raise ValueError(f"Unsupported aggregation method: {temporal_aggregation}")
                
            # Export composite to CSV
            composite_metadata = self.export_to_csv(
                composite, output_path, study_area, scale, max_pixels,
                include_coordinates, metadata
            )
            
            # Add collection-specific metadata
            collection_info = self._get_collection_info(collection)
            composite_metadata['collection_info'] = collection_info
            composite_metadata['temporal_aggregation'] = temporal_aggregation
            
            return composite_metadata
            
        except Exception as e:
            self.logger.error(f"Failed to export collection to CSV: {str(e)}")
            raise
            
    def export_with_quality_flags(
        self,
        image: ee.Image,
        output_path: Union[str, Path],
        study_area: ee.Geometry,
        quality_bands: List[str],
        format_type: str = 'geotiff',
        scale: float = 1000.0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export image data with quality flags preserved.
        
        Args:
            image: ee.Image to export
            output_path: Path for output file
            study_area: Geographic bounds for export
            quality_bands: List of quality/QC band names to preserve
            format_type: Export format ('geotiff' or 'csv')
            scale: Pixel resolution in meters
            metadata: Additional metadata to preserve
            
        Returns:
            dict: Export information and metadata
        """
        self.logger.info(f"Exporting with quality flags: {quality_bands}")
        
        try:
            # Ensure quality bands are included in the image
            all_bands = image.bandNames().getInfo()
            available_quality_bands = [band for band in quality_bands if band in all_bands]
            
            if not available_quality_bands:
                self.logger.warning("No quality bands found in image")
            else:
                self.logger.info(f"Including quality bands: {available_quality_bands}")
                
            # Add quality flag information to metadata
            quality_metadata = {
                'quality_bands_requested': quality_bands,
                'quality_bands_available': available_quality_bands,
                'all_bands': all_bands
            }
            
            if metadata:
                metadata.update(quality_metadata)
            else:
                metadata = quality_metadata
                
            # Export based on format type
            if format_type.lower() == 'geotiff':
                return self.export_to_geotiff(
                    image, output_path, study_area, scale, metadata=metadata
                )
            elif format_type.lower() == 'csv':
                return self.export_to_csv(
                    image, output_path, study_area, scale, metadata=metadata
                )
            else:
                raise ValueError(f"Unsupported format type: {format_type}")
                
        except Exception as e:
            self.logger.error(f"Failed to export with quality flags: {str(e)}")
            raise
            
    def check_export_status(self, task_id: str) -> Dict[str, Any]:
        """
        Check the status of an export task.
        
        Args:
            task_id: Google Earth Engine task ID
            
        Returns:
            dict: Task status information
        """
        self.authenticator.ensure_authenticated()
        
        try:
            # Get all tasks and find the one with matching ID
            tasks = ee.batch.Task.list()
            
            for task in tasks:
                if task.id == task_id:
                    status_info = {
                        'task_id': task.id,
                        'status': task.status(),
                        'creation_time': task.status().get('creation_timestamp_ms', 0) / 1000,
                        'update_time': task.status().get('update_timestamp_ms', 0) / 1000
                    }
                    
                    self.logger.info(f"Task {task_id} status: {status_info['status']['state']}")
                    return status_info
                    
            raise ValueError(f"Task with ID {task_id} not found")
            
        except Exception as e:
            self.logger.error(f"Failed to check export status: {str(e)}")
            raise
            
    def _get_image_info(self, image: ee.Image) -> Dict[str, Any]:
        """Get comprehensive information about an ee.Image."""
        try:
            band_names = image.bandNames().getInfo()
            
            # Get image properties
            properties = image.propertyNames().getInfo()
            image_properties = {}
            
            # Safely get properties that might exist
            common_properties = [
                'system:time_start', 'system:time_end', 'system:index',
                'CLOUDY_PIXEL_PERCENTAGE', 'CLOUD_COVERAGE_ASSESSMENT'
            ]
            
            for prop in common_properties:
                if prop in properties:
                    try:
                        image_properties[prop] = image.get(prop).getInfo()
                    except:
                        image_properties[prop] = None
                        
            info = {
                'bands': band_names,
                'band_count': len(band_names),
                'properties': image_properties,
                'all_property_names': properties
            }
            
            return info
            
        except Exception as e:
            self.logger.warning(f"Could not get complete image info: {str(e)}")
            return {'bands': [], 'band_count': 0, 'properties': {}}
            
    def _get_collection_info(self, collection: ee.ImageCollection) -> Dict[str, Any]:
        """Get comprehensive information about an ee.ImageCollection."""
        try:
            size = collection.size().getInfo()
            
            if size > 0:
                first_image = ee.Image(collection.first())
                band_names = first_image.bandNames().getInfo()
                
                # Get date range
                dates = collection.aggregate_array('system:time_start').getInfo()
                if dates:
                    start_date = min(dates)
                    end_date = max(dates)
                    date_range = (
                        datetime.fromtimestamp(start_date / 1000).strftime('%Y-%m-%d'),
                        datetime.fromtimestamp(end_date / 1000).strftime('%Y-%m-%d')
                    )
                else:
                    date_range = None
                    
                info = {
                    'size': size,
                    'bands': band_names,
                    'band_count': len(band_names),
                    'date_range': date_range
                }
            else:
                info = {
                    'size': 0,
                    'bands': [],
                    'band_count': 0,
                    'date_range': None
                }
                
            return info
            
        except Exception as e:
            self.logger.warning(f"Could not get complete collection info: {str(e)}")
            return {'size': 0, 'bands': [], 'band_count': 0, 'date_range': None}
            
    def _save_metadata(self, metadata: Dict[str, Any], output_path: Path) -> None:
        """Save metadata to JSON file."""
        try:
            with open(output_path, 'w') as f:
                json.dump(metadata, f, indent=2, default=str)
            self.logger.debug(f"Metadata saved to: {output_path}")
        except Exception as e:
            self.logger.error(f"Failed to save metadata: {str(e)}")
            raise


def create_data_exporter(service_account_key: Optional[str] = None) -> DataExporter:
    """
    Convenience function to create a data exporter with authentication.
    
    Args:
        service_account_key: Path to service account JSON key file
        
    Returns:
        DataExporter: Initialized data exporter
        
    Raises:
        RuntimeError: If authentication fails
    """
    from .gee_auth import GEEAuthenticator
    
    authenticator = GEEAuthenticator(service_account_key)
    authenticator.ensure_authenticated()
    return DataExporter(authenticator)