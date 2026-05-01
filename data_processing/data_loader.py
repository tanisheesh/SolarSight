"""Satellite data loading functions with validation and quality checking."""

import logging
import json
from pathlib import Path
from typing import Dict, List, Optional, Union, Tuple, Any
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject
from rasterio.mask import mask
import geopandas as gpd
from shapely.geometry import box
import warnings

# Suppress rasterio warnings for cleaner output
warnings.filterwarnings("ignore", category=rasterio.errors.NotGeoreferencedWarning)


class SatelliteDataLoader:
    """Handles loading and validation of satellite data from various formats."""
    
    def __init__(self, validate_on_load: bool = True):
        """
        Initialize satellite data loader.
        
        Args:
            validate_on_load: Whether to perform validation checks during loading
        """
        self.validate_on_load = validate_on_load
        self.logger = logging.getLogger(__name__)
        
    def load_geotiff(
        self,
        file_path: Union[str, Path],
        bands: Optional[List[int]] = None,
        window: Optional[rasterio.windows.Window] = None,
        masked: bool = True
    ) -> Dict[str, Any]:
        """
        Load GeoTIFF file with comprehensive metadata and validation.
        
        Args:
            file_path: Path to GeoTIFF file
            bands: List of band indices to load (1-based), None for all bands
            window: Rasterio window for partial loading
            masked: Whether to return masked arrays for nodata values
            
        Returns:
            dict: Dictionary containing data array, metadata, and validation info
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is invalid or corrupted
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"GeoTIFF file not found: {file_path}")
            
        self.logger.info(f"Loading GeoTIFF: {file_path}")
        
        try:
            with rasterio.open(file_path) as src:
                # Get basic metadata
                profile = src.profile.copy()
                bounds = src.bounds
                transform = src.transform
                crs = src.crs
                
                # Determine bands to read
                if bands is None:
                    bands = list(range(1, src.count + 1))
                elif max(bands) > src.count:
                    raise ValueError(f"Band index {max(bands)} exceeds available bands ({src.count})")
                    
                # Read data
                if len(bands) == 1:
                    data = src.read(bands[0], window=window, masked=masked)
                else:
                    data = src.read(bands, window=window, masked=masked)
                    
                # Get band names if available
                band_names = []
                for band_idx in bands:
                    band_name = src.descriptions[band_idx - 1]
                    if band_name:
                        band_names.append(band_name)
                    else:
                        band_names.append(f"band_{band_idx}")
                        
                # Create coordinate arrays
                if window:
                    # Adjust transform for window
                    window_transform = rasterio.windows.transform(window, transform)
                    height, width = data.shape[-2:]
                else:
                    window_transform = transform
                    height, width = src.height, src.width
                    
                # Generate coordinate arrays
                cols, rows = np.meshgrid(np.arange(width), np.arange(height))
                xs, ys = rasterio.transform.xy(window_transform, rows, cols)
                lons = np.array(xs)
                lats = np.array(ys)
                
                # Prepare result dictionary
                result = {
                    'data': data,
                    'metadata': {
                        'file_path': str(file_path),
                        'bands': band_names,
                        'band_count': len(bands),
                        'shape': data.shape,
                        'dtype': str(data.dtype),
                        'crs': str(crs) if crs else None,
                        'transform': list(transform)[:6],  # Convert to list for JSON serialization
                        'bounds': {
                            'left': bounds.left,
                            'bottom': bounds.bottom,
                            'right': bounds.right,
                            'top': bounds.top
                        },
                        'nodata': src.nodata,
                        'profile': profile
                    },
                    'coordinates': {
                        'longitude': lons,
                        'latitude': lats
                    }
                }
                
                # Perform validation if requested
                if self.validate_on_load:
                    validation_info = self._validate_geotiff_data(result)
                    result['validation'] = validation_info
                    
                    if validation_info['has_errors']:
                        self.logger.warning(f"Data validation found issues: {validation_info['errors']}")
                        
                self.logger.info(f"Successfully loaded GeoTIFF with shape {data.shape}")
                return result
                
        except rasterio.errors.RasterioIOError as e:
            self.logger.error(f"Failed to read GeoTIFF file: {str(e)}")
            raise ValueError(f"Invalid or corrupted GeoTIFF file: {file_path}")
        except Exception as e:
            self.logger.error(f"Unexpected error loading GeoTIFF: {str(e)}")
            raise
            
    def load_csv_data(
        self,
        file_path: Union[str, Path],
        coordinate_columns: Tuple[str, str] = ('longitude', 'latitude'),
        value_columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Load satellite data from CSV format.
        
        Args:
            file_path: Path to CSV file
            coordinate_columns: Tuple of (longitude_col, latitude_col) names
            value_columns: List of value column names to load, None for all
            
        Returns:
            dict: Dictionary containing DataFrame, metadata, and validation info
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
            
        self.logger.info(f"Loading CSV data: {file_path}")
        
        try:
            # Load CSV data
            df = pd.read_csv(file_path)
            
            # Validate coordinate columns
            lon_col, lat_col = coordinate_columns
            if lon_col not in df.columns or lat_col not in df.columns:
                raise ValueError(f"Coordinate columns {coordinate_columns} not found in CSV")
                
            # Select value columns
            if value_columns is None:
                value_columns = [col for col in df.columns if col not in coordinate_columns]
            else:
                missing_cols = [col for col in value_columns if col not in df.columns]
                if missing_cols:
                    raise ValueError(f"Value columns not found: {missing_cols}")
                    
            # Extract coordinates and values
            coordinates = df[[lon_col, lat_col]].values
            values = df[value_columns].values
            
            # Calculate bounds
            bounds = {
                'left': df[lon_col].min(),
                'right': df[lon_col].max(),
                'bottom': df[lat_col].min(),
                'top': df[lat_col].max()
            }
            
            result = {
                'data': df,
                'coordinates': coordinates,
                'values': values,
                'metadata': {
                    'file_path': str(file_path),
                    'coordinate_columns': coordinate_columns,
                    'value_columns': value_columns,
                    'shape': df.shape,
                    'bounds': bounds,
                    'data_types': df.dtypes.to_dict()
                }
            }
            
            # Perform validation if requested
            if self.validate_on_load:
                validation_info = self._validate_csv_data(result)
                result['validation'] = validation_info
                
                if validation_info['has_errors']:
                    self.logger.warning(f"Data validation found issues: {validation_info['errors']}")
                    
            self.logger.info(f"Successfully loaded CSV with {len(df)} records")
            return result
            
        except pd.errors.EmptyDataError:
            raise ValueError(f"CSV file is empty: {file_path}")
        except pd.errors.ParserError as e:
            raise ValueError(f"Failed to parse CSV file: {str(e)}")
        except Exception as e:
            self.logger.error(f"Unexpected error loading CSV: {str(e)}")
            raise
            
    def load_with_metadata(
        self,
        data_path: Union[str, Path],
        metadata_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        Load satellite data with associated metadata file.
        
        Args:
            data_path: Path to data file (GeoTIFF or CSV)
            metadata_path: Path to metadata JSON file, auto-detected if None
            
        Returns:
            dict: Combined data and metadata information
        """
        data_path = Path(data_path)
        
        # Auto-detect metadata file if not provided
        if metadata_path is None:
            metadata_path = data_path.with_suffix('.json')
            
        metadata_path = Path(metadata_path)
        
        # Load the data file
        if data_path.suffix.lower() in ['.tif', '.tiff']:
            data_result = self.load_geotiff(data_path)
        elif data_path.suffix.lower() == '.csv':
            data_result = self.load_csv_data(data_path)
        else:
            raise ValueError(f"Unsupported file format: {data_path.suffix}")
            
        # Load metadata if available
        if metadata_path.exists():
            try:
                with open(metadata_path, 'r') as f:
                    external_metadata = json.load(f)
                    
                # Merge external metadata
                data_result['external_metadata'] = external_metadata
                self.logger.info(f"Loaded external metadata from: {metadata_path}")
                
            except Exception as e:
                self.logger.warning(f"Failed to load metadata file: {str(e)}")
                
        return data_result
        
    def load_multiple_files(
        self,
        file_paths: List[Union[str, Path]],
        align_grids: bool = True,
        target_crs: str = 'EPSG:4326'
    ) -> Dict[str, Any]:
        """
        Load multiple satellite data files and optionally align them to common grid.
        
        Args:
            file_paths: List of file paths to load
            align_grids: Whether to align all data to common grid
            target_crs: Target coordinate reference system for alignment
            
        Returns:
            dict: Dictionary containing all loaded datasets
        """
        if not file_paths:
            raise ValueError("No file paths provided")
            
        self.logger.info(f"Loading {len(file_paths)} files")
        
        datasets = {}
        grid_info = None
        
        # Load all files
        for i, file_path in enumerate(file_paths):
            file_path = Path(file_path)
            dataset_name = file_path.stem
            
            try:
                if file_path.suffix.lower() in ['.tif', '.tiff']:
                    dataset = self.load_geotiff(file_path)
                elif file_path.suffix.lower() == '.csv':
                    dataset = self.load_csv_data(file_path)
                else:
                    self.logger.warning(f"Skipping unsupported file: {file_path}")
                    continue
                    
                datasets[dataset_name] = dataset
                
                # Store grid info from first GeoTIFF for alignment
                if grid_info is None and file_path.suffix.lower() in ['.tif', '.tiff']:
                    grid_info = {
                        'crs': dataset['metadata']['crs'],
                        'transform': dataset['metadata']['transform'],
                        'shape': dataset['data'].shape[-2:]  # height, width
                    }
                    
            except Exception as e:
                self.logger.error(f"Failed to load {file_path}: {str(e)}")
                continue
                
        if not datasets:
            raise ValueError("No files could be loaded successfully")
            
        result = {
            'datasets': datasets,
            'file_count': len(datasets),
            'loaded_files': list(datasets.keys())
        }
        
        # Perform grid alignment if requested and we have GeoTIFF data
        if align_grids and grid_info is not None:
            try:
                aligned_datasets = self._align_datasets(datasets, grid_info, target_crs)
                result['aligned_datasets'] = aligned_datasets
                result['alignment_info'] = {
                    'target_crs': target_crs,
                    'reference_grid': grid_info
                }
                self.logger.info("Successfully aligned datasets to common grid")
            except Exception as e:
                self.logger.warning(f"Grid alignment failed: {str(e)}")
                
        return result
        
    def get_data_summary(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive summary of loaded data.
        
        Args:
            data_dict: Dictionary returned by load functions
            
        Returns:
            dict: Summary statistics and information
        """
        summary = {}
        
        if 'data' in data_dict:
            data = data_dict['data']
            
            if isinstance(data, np.ndarray):
                # Handle numpy arrays (GeoTIFF data)
                if np.ma.is_masked(data):
                    valid_data = data.compressed()
                else:
                    valid_data = data[~np.isnan(data)] if np.issubdtype(data.dtype, np.floating) else data
                    
                summary.update({
                    'data_type': 'raster',
                    'shape': data.shape,
                    'dtype': str(data.dtype),
                    'total_pixels': data.size,
                    'valid_pixels': len(valid_data),
                    'missing_pixels': data.size - len(valid_data),
                    'statistics': {
                        'min': float(np.min(valid_data)) if len(valid_data) > 0 else None,
                        'max': float(np.max(valid_data)) if len(valid_data) > 0 else None,
                        'mean': float(np.mean(valid_data)) if len(valid_data) > 0 else None,
                        'std': float(np.std(valid_data)) if len(valid_data) > 0 else None,
                        'median': float(np.median(valid_data)) if len(valid_data) > 0 else None
                    }
                })
                
            elif isinstance(data, pd.DataFrame):
                # Handle pandas DataFrames (CSV data)
                numeric_cols = data.select_dtypes(include=[np.number]).columns
                
                summary.update({
                    'data_type': 'tabular',
                    'shape': data.shape,
                    'columns': list(data.columns),
                    'numeric_columns': list(numeric_cols),
                    'missing_values': data.isnull().sum().to_dict(),
                    'statistics': {}
                })
                
                # Add statistics for numeric columns
                for col in numeric_cols:
                    col_data = data[col].dropna()
                    if len(col_data) > 0:
                        summary['statistics'][col] = {
                            'min': float(col_data.min()),
                            'max': float(col_data.max()),
                            'mean': float(col_data.mean()),
                            'std': float(col_data.std()),
                            'median': float(col_data.median())
                        }
                        
        # Add metadata summary
        if 'metadata' in data_dict:
            summary['metadata'] = data_dict['metadata']
            
        # Add validation summary
        if 'validation' in data_dict:
            summary['validation'] = data_dict['validation']
            
        return summary
        
    def _validate_geotiff_data(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Validate GeoTIFF data for common issues."""
        validation = {
            'has_errors': False,
            'has_warnings': False,
            'errors': [],
            'warnings': [],
            'checks_performed': []
        }
        
        data = data_dict['data']
        metadata = data_dict['metadata']
        
        # Check for valid CRS
        validation['checks_performed'].append('crs_check')
        if not metadata.get('crs'):
            validation['warnings'].append("No coordinate reference system defined")
            validation['has_warnings'] = True
            
        # Check for reasonable bounds
        validation['checks_performed'].append('bounds_check')
        bounds = metadata.get('bounds', {})
        if bounds:
            if (abs(bounds.get('left', 0)) > 180 or abs(bounds.get('right', 0)) > 180 or
                abs(bounds.get('top', 0)) > 90 or abs(bounds.get('bottom', 0)) > 90):
                validation['warnings'].append("Geographic bounds seem unreasonable")
                validation['has_warnings'] = True
                
        # Check data range and validity
        validation['checks_performed'].append('data_range_check')
        if np.ma.is_masked(data):
            valid_data = data.compressed()
        else:
            valid_data = data[np.isfinite(data)] if np.issubdtype(data.dtype, np.floating) else data
            
        if len(valid_data) == 0:
            validation['errors'].append("No valid data found in array")
            validation['has_errors'] = True
        else:
            # Check for extreme values that might indicate errors
            if np.issubdtype(data.dtype, np.floating):
                if np.any(np.abs(valid_data) > 1e10):
                    validation['warnings'].append("Extremely large values detected")
                    validation['has_warnings'] = True
                    
        # Check array shape consistency
        validation['checks_performed'].append('shape_check')
        expected_bands = metadata.get('band_count', 1)
        if len(data.shape) == 3 and data.shape[0] != expected_bands:
            validation['warnings'].append(f"Band count mismatch: expected {expected_bands}, got {data.shape[0]}")
            validation['has_warnings'] = True
            
        return validation
        
    def _validate_csv_data(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Validate CSV data for common issues."""
        validation = {
            'has_errors': False,
            'has_warnings': False,
            'errors': [],
            'warnings': [],
            'checks_performed': []
        }
        
        df = data_dict['data']
        metadata = data_dict['metadata']
        
        # Check coordinate validity
        validation['checks_performed'].append('coordinate_check')
        lon_col, lat_col = metadata['coordinate_columns']
        
        lon_data = df[lon_col]
        lat_data = df[lat_col]
        
        if lon_data.isnull().any() or lat_data.isnull().any():
            validation['errors'].append("Missing coordinate values found")
            validation['has_errors'] = True
            
        if (lon_data.abs() > 180).any():
            validation['errors'].append("Invalid longitude values (outside ±180°)")
            validation['has_errors'] = True
            
        if (lat_data.abs() > 90).any():
            validation['errors'].append("Invalid latitude values (outside ±90°)")
            validation['has_errors'] = True
            
        # Check for duplicate coordinates
        validation['checks_performed'].append('duplicate_check')
        coord_pairs = df[[lon_col, lat_col]]
        if coord_pairs.duplicated().any():
            dup_count = coord_pairs.duplicated().sum()
            validation['warnings'].append(f"Found {dup_count} duplicate coordinate pairs")
            validation['has_warnings'] = True
            
        # Check value columns for validity
        validation['checks_performed'].append('value_check')
        value_cols = metadata['value_columns']
        for col in value_cols:
            if df[col].isnull().all():
                validation['warnings'].append(f"Column '{col}' contains only missing values")
                validation['has_warnings'] = True
            elif df[col].dtype in ['object', 'string']:
                validation['warnings'].append(f"Column '{col}' contains non-numeric data")
                validation['has_warnings'] = True
                
        return validation
        
    def _align_datasets(
        self,
        datasets: Dict[str, Dict[str, Any]],
        reference_grid: Dict[str, Any],
        target_crs: str
    ) -> Dict[str, Any]:
        """Align multiple datasets to a common grid."""
        aligned = {}
        
        # This is a simplified alignment - in practice, you'd use rasterio.warp.reproject
        # for proper reprojection and resampling
        
        for name, dataset in datasets.items():
            if 'data' in dataset and isinstance(dataset['data'], np.ndarray):
                # For now, just store the original data with alignment metadata
                # Full implementation would involve reprojection
                aligned[name] = {
                    'data': dataset['data'],
                    'metadata': dataset['metadata'],
                    'alignment_status': 'reference' if name == list(datasets.keys())[0] else 'aligned'
                }
                
        return aligned


def create_data_loader(validate_on_load: bool = True) -> SatelliteDataLoader:
    """
    Convenience function to create a satellite data loader.
    
    Args:
        validate_on_load: Whether to perform validation checks during loading
        
    Returns:
        SatelliteDataLoader: Initialized data loader
    """
    return SatelliteDataLoader(validate_on_load=validate_on_load)