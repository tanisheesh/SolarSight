"""
Reference data loading and alignment functions for validation.

This module provides functionality to load external solar radiation datasets
and align them spatially and temporally with computed results for validation.
"""

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
from typing import Dict, Tuple, Optional, Union
import logging
from pathlib import Path

# Optional import for NetCDF support
try:
    import xarray as xr
    HAS_XARRAY = True
except ImportError:
    HAS_XARRAY = False
    xr = None

logger = logging.getLogger(__name__)


class ReferenceDataLoader:
    """Handles loading and processing of reference solar radiation datasets."""
    
    def __init__(self):
        self.supported_formats = ['.tif', '.tiff', '.nc', '.csv', '.txt']
        
    def load_reference_data(self, 
                          data_path: Union[str, Path],
                          data_format: Optional[str] = None) -> Dict:
        """
        Load reference solar radiation data from various formats.
        
        Args:
            data_path: Path to reference data file
            data_format: Format specification ('geotiff', 'netcdf', 'csv', 'txt')
                        If None, inferred from file extension
            
        Returns:
            Dictionary containing:
                - data: numpy array of solar radiation values
                - coordinates: lat/lon coordinate arrays
                - metadata: dataset metadata
                - temporal_info: time dimension information if available
        """
        data_path = Path(data_path)
        
        if not data_path.exists():
            raise FileNotFoundError(f"Reference data file not found: {data_path}")
            
        # Infer format from extension if not provided
        if data_format is None:
            data_format = self._infer_format(data_path)
            
        logger.info(f"Loading reference data from {data_path} (format: {data_format})")
        
        if data_format == 'geotiff':
            return self._load_geotiff(data_path)
        elif data_format == 'netcdf':
            return self._load_netcdf(data_path)
        elif data_format in ['csv', 'txt']:
            return self._load_tabular(data_path)
        else:
            raise ValueError(f"Unsupported data format: {data_format}")
    
    def _infer_format(self, data_path: Path) -> str:
        """Infer data format from file extension."""
        suffix = data_path.suffix.lower()
        
        if suffix in ['.tif', '.tiff']:
            return 'geotiff'
        elif suffix == '.nc':
            return 'netcdf'
        elif suffix in ['.csv', '.txt']:
            return 'csv'
        else:
            raise ValueError(f"Cannot infer format from extension: {suffix}")
    
    def _load_geotiff(self, data_path: Path) -> Dict:
        """Load reference data from GeoTIFF format."""
        with rasterio.open(data_path) as src:
            data = src.read()
            transform = src.transform
            crs = src.crs
            
            # Handle multi-band data
            if data.shape[0] == 1:
                data = data[0]  # Remove single band dimension
            
            # Generate coordinate arrays
            height, width = data.shape[-2:]
            cols, rows = np.meshgrid(np.arange(width), np.arange(height))
            xs, ys = rasterio.transform.xy(transform, rows, cols)
            lons = np.array(xs)
            lats = np.array(ys)
            
            return {
                'data': data,
                'coordinates': {
                    'longitude': lons,
                    'latitude': lats
                },
                'metadata': {
                    'crs': crs,
                    'transform': transform,
                    'units': src.tags().get('units', 'unknown'),
                    'source': str(data_path)
                },
                'temporal_info': None  # GeoTIFF typically doesn't have time info
            }
    
    def _load_netcdf(self, data_path: Path) -> Dict:
        """Load reference data from NetCDF format."""
        if not HAS_XARRAY:
            raise ImportError("xarray is required for NetCDF support. Install with: pip install xarray")
        
        ds = xr.open_dataset(data_path)
        
        # Try to identify solar radiation variable
        solar_vars = ['solar_radiation', 'ghi', 'dni', 'dhi', 'irradiance', 'radiation']
        data_var = None
        
        for var in solar_vars:
            if var in ds.variables:
                data_var = var
                break
        
        if data_var is None:
            # Use first data variable if no standard name found
            data_vars = [v for v in ds.variables if len(ds[v].dims) >= 2]
            if data_vars:
                data_var = data_vars[0]
                logger.warning(f"No standard solar variable found, using: {data_var}")
            else:
                raise ValueError("No suitable data variable found in NetCDF file")
        
        data = ds[data_var].values
        
        # Extract coordinates
        lat_names = ['lat', 'latitude', 'y']
        lon_names = ['lon', 'longitude', 'x']
        
        lat_coord = None
        lon_coord = None
        
        for name in lat_names:
            if name in ds.coords:
                lat_coord = ds.coords[name].values
                break
                
        for name in lon_names:
            if name in ds.coords:
                lon_coord = ds.coords[name].values
                break
        
        if lat_coord is None or lon_coord is None:
            raise ValueError("Could not find latitude/longitude coordinates in NetCDF file")
        
        # Create coordinate grids
        if len(lat_coord.shape) == 1 and len(lon_coord.shape) == 1:
            lon_grid, lat_grid = np.meshgrid(lon_coord, lat_coord)
        else:
            lon_grid, lat_grid = lon_coord, lat_coord
        
        # Handle time dimension
        temporal_info = None
        if 'time' in ds.coords:
            temporal_info = {
                'time_values': ds.coords['time'].values,
                'time_units': ds.coords['time'].attrs.get('units', 'unknown')
            }
        
        ds.close()
        
        return {
            'data': data,
            'coordinates': {
                'longitude': lon_grid,
                'latitude': lat_grid
            },
            'metadata': {
                'variable': data_var,
                'units': ds[data_var].attrs.get('units', 'unknown'),
                'source': str(data_path),
                'attributes': dict(ds[data_var].attrs)
            },
            'temporal_info': temporal_info
        }
    
    def _load_tabular(self, data_path: Path) -> Dict:
        """Load reference data from CSV/text format."""
        # Try to read with pandas
        try:
            df = pd.read_csv(data_path)
        except Exception as e:
            raise ValueError(f"Could not read tabular data: {e}")
        
        # Look for standard column names
        lat_cols = ['lat', 'latitude', 'y']
        lon_cols = ['lon', 'longitude', 'x']
        solar_cols = ['solar_radiation', 'ghi', 'dni', 'dhi', 'irradiance', 'radiation', 'value']
        
        lat_col = None
        lon_col = None
        solar_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in lat_cols:
                lat_col = col
            elif col_lower in lon_cols:
                lon_col = col
            elif col_lower in solar_cols:
                solar_col = col
        
        if lat_col is None or lon_col is None or solar_col is None:
            raise ValueError(f"Could not identify required columns (lat, lon, solar) in: {list(df.columns)}")
        
        # Extract data
        lats = df[lat_col].values
        lons = df[lon_col].values
        solar_data = df[solar_col].values
        
        return {
            'data': solar_data,
            'coordinates': {
                'longitude': lons,
                'latitude': lats
            },
            'metadata': {
                'columns': list(df.columns),
                'source': str(data_path),
                'n_points': len(df)
            },
            'temporal_info': None
        }


class SpatialTemporalAligner:
    """Handles spatial and temporal alignment of reference data with computed results."""
    
    def __init__(self):
        self.default_resampling = Resampling.bilinear
        
    def align_datasets(self, 
                      computed_data: Dict,
                      reference_data: Dict,
                      method: str = 'bilinear') -> Dict:
        """
        Align reference data to match computed data grid and time period.
        
        Args:
            computed_data: Dictionary with computed solar metrics
            reference_data: Dictionary with reference data
            method: Resampling method ('bilinear', 'nearest', 'cubic')
            
        Returns:
            Dictionary with aligned reference data
        """
        logger.info("Aligning reference data to computed data grid")
        
        # Spatial alignment
        aligned_data = self._spatial_alignment(computed_data, reference_data, method)
        
        # Temporal alignment if both datasets have time information
        if (computed_data.get('temporal_info') is not None and 
            reference_data.get('temporal_info') is not None):
            aligned_data = self._temporal_alignment(computed_data, aligned_data)
        
        return aligned_data
    
    def _spatial_alignment(self, 
                          computed_data: Dict,
                          reference_data: Dict,
                          method: str) -> Dict:
        """Align reference data spatially to computed data grid."""
        
        # Get target grid from computed data
        target_lons = computed_data['coordinates']['longitude']
        target_lats = computed_data['coordinates']['latitude']
        
        # Get source data
        source_data = reference_data['data']
        source_lons = reference_data['coordinates']['longitude']
        source_lats = reference_data['coordinates']['latitude']
        
        # Handle different data structures
        if len(source_data.shape) == 1:  # Point data (CSV format)
            aligned_data = self._interpolate_point_data(
                source_data, source_lons, source_lats,
                target_lons, target_lats, method
            )
        else:  # Grid data (GeoTIFF/NetCDF format)
            aligned_data = self._regrid_data(
                source_data, source_lons, source_lats,
                target_lons, target_lats, method
            )
        
        # Create aligned dataset
        aligned_reference = reference_data.copy()
        aligned_reference['data'] = aligned_data
        aligned_reference['coordinates'] = {
            'longitude': target_lons,
            'latitude': target_lats
        }
        aligned_reference['metadata']['aligned'] = True
        aligned_reference['metadata']['alignment_method'] = method
        
        return aligned_reference
    
    def _interpolate_point_data(self, 
                               source_data: np.ndarray,
                               source_lons: np.ndarray,
                               source_lats: np.ndarray,
                               target_lons: np.ndarray,
                               target_lats: np.ndarray,
                               method: str) -> np.ndarray:
        """Interpolate point data to target grid."""
        from scipy.interpolate import griddata
        
        # Create source points
        source_points = np.column_stack((source_lons.flatten(), source_lats.flatten()))
        
        # Create target points
        target_points = np.column_stack((target_lons.flatten(), target_lats.flatten()))
        
        # Interpolate
        interpolated = griddata(
            source_points, source_data.flatten(),
            target_points, method=method, fill_value=np.nan
        )
        
        # Reshape to target grid
        return interpolated.reshape(target_lons.shape)
    
    def _regrid_data(self,
                    source_data: np.ndarray,
                    source_lons: np.ndarray,
                    source_lats: np.ndarray,
                    target_lons: np.ndarray,
                    target_lats: np.ndarray,
                    method: str) -> np.ndarray:
        """Regrid data from source to target grid."""
        from scipy.interpolate import RegularGridInterpolator
        
        # Handle 2D vs 3D data
        if len(source_data.shape) == 2:
            # 2D spatial data
            return self._regrid_2d(source_data, source_lons, source_lats,
                                 target_lons, target_lats, method)
        elif len(source_data.shape) == 3:
            # 3D data with time dimension
            aligned_data = np.zeros((source_data.shape[0],) + target_lons.shape)
            for t in range(source_data.shape[0]):
                aligned_data[t] = self._regrid_2d(
                    source_data[t], source_lons, source_lats,
                    target_lons, target_lats, method
                )
            return aligned_data
        else:
            raise ValueError(f"Unsupported data dimensions: {source_data.shape}")
    
    def _regrid_2d(self,
                  source_data: np.ndarray,
                  source_lons: np.ndarray,
                  source_lats: np.ndarray,
                  target_lons: np.ndarray,
                  target_lats: np.ndarray,
                  method: str) -> np.ndarray:
        """Regrid 2D data array."""
        from scipy.interpolate import RegularGridInterpolator
        
        # Create interpolator
        if len(source_lons.shape) == 1 and len(source_lats.shape) == 1:
            # Regular grid coordinates
            interpolator = RegularGridInterpolator(
                (source_lats, source_lons), source_data,
                method=method, bounds_error=False, fill_value=np.nan
            )
            
            # Create target coordinate arrays
            target_points = np.column_stack((
                target_lats.flatten(),
                target_lons.flatten()
            ))
            
            # Interpolate
            interpolated = interpolator(target_points)
            return interpolated.reshape(target_lons.shape)
        else:
            # Irregular grid - fall back to griddata
            from scipy.interpolate import griddata
            
            source_points = np.column_stack((
                source_lons.flatten(),
                source_lats.flatten()
            ))
            target_points = np.column_stack((
                target_lons.flatten(),
                target_lats.flatten()
            ))
            
            interpolated = griddata(
                source_points, source_data.flatten(),
                target_points, method=method, fill_value=np.nan
            )
            
            return interpolated.reshape(target_lons.shape)
    
    def _temporal_alignment(self, 
                           computed_data: Dict,
                           reference_data: Dict) -> Dict:
        """Align reference data temporally to computed data."""
        
        # Get time information
        computed_times = computed_data['temporal_info']['time_values']
        reference_times = reference_data['temporal_info']['time_values']
        
        # Convert to pandas datetime for easier handling
        computed_times = pd.to_datetime(computed_times)
        reference_times = pd.to_datetime(reference_times)
        
        # Find overlapping time period
        start_time = max(computed_times.min(), reference_times.min())
        end_time = min(computed_times.max(), reference_times.max())
        
        logger.info(f"Temporal alignment period: {start_time} to {end_time}")
        
        # Select data for overlapping period
        computed_mask = (computed_times >= start_time) & (computed_times <= end_time)
        reference_mask = (reference_times >= start_time) & (reference_times <= end_time)
        
        # Update datasets
        aligned_reference = reference_data.copy()
        
        if len(reference_data['data'].shape) == 3:  # Time dimension present
            aligned_reference['data'] = reference_data['data'][reference_mask]
            aligned_reference['temporal_info']['time_values'] = reference_times[reference_mask]
        
        aligned_reference['metadata']['temporal_alignment'] = {
            'start_time': start_time,
            'end_time': end_time,
            'n_timesteps': np.sum(reference_mask)
        }
        
        return aligned_reference
    
    def calculate_alignment_quality(self,
                                  computed_data: Dict,
                                  aligned_reference: Dict) -> Dict:
        """Calculate metrics to assess alignment quality."""
        
        quality_metrics = {}
        
        # Spatial coverage assessment
        computed_valid = ~np.isnan(computed_data['data'])
        reference_valid = ~np.isnan(aligned_reference['data'])
        
        if len(computed_data['data'].shape) == 3:
            # Handle time dimension
            computed_valid = np.any(computed_valid, axis=0)
            reference_valid = np.any(reference_valid, axis=0)
        
        overlap = computed_valid & reference_valid
        
        quality_metrics['spatial_coverage'] = {
            'computed_valid_fraction': np.mean(computed_valid),
            'reference_valid_fraction': np.mean(reference_valid),
            'overlap_fraction': np.mean(overlap),
            'n_overlap_pixels': np.sum(overlap)
        }
        
        # Coordinate range comparison
        comp_lons = computed_data['coordinates']['longitude']
        comp_lats = computed_data['coordinates']['latitude']
        ref_lons = aligned_reference['coordinates']['longitude']
        ref_lats = aligned_reference['coordinates']['latitude']
        
        quality_metrics['coordinate_ranges'] = {
            'computed_lon_range': (comp_lons.min(), comp_lons.max()),
            'computed_lat_range': (comp_lats.min(), comp_lats.max()),
            'reference_lon_range': (ref_lons.min(), ref_lons.max()),
            'reference_lat_range': (ref_lats.min(), ref_lats.max())
        }
        
        return quality_metrics