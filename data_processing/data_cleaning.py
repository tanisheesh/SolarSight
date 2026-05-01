"""Data cleaning and validation functions for satellite data processing."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any, Callable
from datetime import datetime
import warnings
from scipy import ndimage, stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN

# Suppress warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class DataCleaner:
    """Handles data cleaning and validation for satellite datasets."""
    
    def __init__(self, 
                 outlier_method: str = 'iqr',
                 outlier_threshold: float = 3.0,
                 fill_method: str = 'interpolate'):
        """
        Initialize data cleaner.
        
        Args:
            outlier_method: Method for outlier detection ('iqr', 'zscore', 'isolation')
            outlier_threshold: Threshold for outlier detection
            fill_method: Method for filling missing values ('interpolate', 'mean', 'median')
        """
        self.outlier_method = outlier_method
        self.outlier_threshold = outlier_threshold
        self.fill_method = fill_method
        self.logger = logging.getLogger(__name__)
        
        # Quality flag definitions
        self.QUALITY_FLAGS = {
            'GOOD': 0,
            'INTERPOLATED': 1,
            'OUTLIER_CORRECTED': 2,
            'POOR_QUALITY': 3,
            'MISSING': 4,
            'CLOUD_CONTAMINATED': 5,
            'SENSOR_ERROR': 6
        }
        
    def clean_satellite_data(
        self,
        data: np.ndarray,
        quality_flags: Optional[np.ndarray] = None,
        valid_range: Optional[Tuple[float, float]] = None,
        spatial_consistency_check: bool = True,
        temporal_consistency_check: bool = True
    ) -> Dict[str, Any]:
        """
        Comprehensive cleaning of satellite data.
        
        Args:
            data: Input data array (time, lat, lon) or (lat, lon)
            quality_flags: Optional quality flag array with same shape as data
            valid_range: Tuple of (min_value, max_value) for valid data range
            spatial_consistency_check: Whether to perform spatial consistency checks
            temporal_consistency_check: Whether to perform temporal consistency checks
            
        Returns:
            dict: Dictionary containing cleaned data and cleaning metadata
        """
        self.logger.info("Starting comprehensive data cleaning")
        
        # Validate input
        if not isinstance(data, np.ndarray):
            raise ValueError("Data must be a numpy array")
            
        original_shape = data.shape
        is_temporal = len(data.shape) == 3
        
        # Initialize cleaning metadata
        cleaning_stats = {
            'original_shape': original_shape,
            'is_temporal': is_temporal,
            'cleaning_steps': [],
            'pixels_modified': 0,
            'quality_improvements': {}
        }
        
        # Create working copy
        cleaned_data = data.copy()
        
        # Initialize or validate quality flags
        if quality_flags is None:
            quality_flags = np.full_like(cleaned_data, self.QUALITY_FLAGS['GOOD'], dtype=np.int8)
        else:
            if quality_flags.shape != data.shape:
                raise ValueError("Quality flags must have same shape as data")
            quality_flags = quality_flags.copy()
            
        # Step 1: Handle missing/invalid values
        missing_result = self._handle_missing_values(cleaned_data, quality_flags)
        cleaned_data = missing_result['data']
        quality_flags = missing_result['quality_flags']
        cleaning_stats['cleaning_steps'].append('missing_values')
        cleaning_stats['pixels_modified'] += missing_result['pixels_modified']
        
        # Step 2: Apply valid range constraints
        if valid_range is not None:
            range_result = self._apply_range_constraints(
                cleaned_data, quality_flags, valid_range
            )
            cleaned_data = range_result['data']
            quality_flags = range_result['quality_flags']
            cleaning_stats['cleaning_steps'].append('range_constraints')
            cleaning_stats['pixels_modified'] += range_result['pixels_modified']
            
        # Step 3: Outlier detection and correction
        outlier_result = self._detect_and_correct_outliers(cleaned_data, quality_flags)
        cleaned_data = outlier_result['data']
        quality_flags = outlier_result['quality_flags']
        cleaning_stats['cleaning_steps'].append('outlier_correction')
        cleaning_stats['pixels_modified'] += outlier_result['pixels_modified']
        
        # Step 4: Spatial consistency check
        if spatial_consistency_check:
            spatial_result = self._spatial_consistency_check(cleaned_data, quality_flags)
            cleaned_data = spatial_result['data']
            quality_flags = spatial_result['quality_flags']
            cleaning_stats['cleaning_steps'].append('spatial_consistency')
            cleaning_stats['pixels_modified'] += spatial_result['pixels_modified']
            
        # Step 5: Temporal consistency check (if temporal data)
        if temporal_consistency_check and is_temporal:
            temporal_result = self._temporal_consistency_check(cleaned_data, quality_flags)
            cleaned_data = temporal_result['data']
            quality_flags = temporal_result['quality_flags']
            cleaning_stats['cleaning_steps'].append('temporal_consistency')
            cleaning_stats['pixels_modified'] += temporal_result['pixels_modified']
            
        # Calculate final quality statistics
        quality_stats = self._calculate_quality_statistics(quality_flags)
        
        result = {
            'cleaned_data': cleaned_data,
            'quality_flags': quality_flags,
            'cleaning_statistics': cleaning_stats,
            'quality_statistics': quality_stats,
            'metadata': {
                'outlier_method': self.outlier_method,
                'outlier_threshold': self.outlier_threshold,
                'fill_method': self.fill_method,
                'cleaning_time': datetime.now().isoformat(),
                'data_shape': cleaned_data.shape,
                'total_pixels': cleaned_data.size
            }
        }
        
        self.logger.info(f"Data cleaning completed. Modified {cleaning_stats['pixels_modified']} pixels")
        return result
        
    def validate_data_quality(
        self,
        data: np.ndarray,
        quality_flags: Optional[np.ndarray] = None,
        reference_data: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Validate data quality and generate quality assessment report.
        
        Args:
            data: Data array to validate
            quality_flags: Optional quality flag array
            reference_data: Optional reference data for comparison
            
        Returns:
            dict: Quality validation report
        """
        self.logger.info("Performing data quality validation")
        
        validation_results = {
            'overall_quality': 'unknown',
            'quality_score': 0.0,
            'validation_checks': {},
            'recommendations': [],
            'metadata': {
                'validation_time': datetime.now().isoformat(),
                'data_shape': data.shape,
                'has_quality_flags': quality_flags is not None,
                'has_reference_data': reference_data is not None
            }
        }
        
        # Check 1: Missing data assessment
        missing_check = self._validate_missing_data(data)
        validation_results['validation_checks']['missing_data'] = missing_check
        
        # Check 2: Value range assessment
        range_check = self._validate_value_ranges(data)
        validation_results['validation_checks']['value_ranges'] = range_check
        
        # Check 3: Statistical consistency
        stats_check = self._validate_statistical_consistency(data)
        validation_results['validation_checks']['statistical_consistency'] = stats_check
        
        # Check 4: Spatial patterns
        spatial_check = self._validate_spatial_patterns(data)
        validation_results['validation_checks']['spatial_patterns'] = spatial_check
        
        # Check 5: Quality flags assessment (if available)
        if quality_flags is not None:
            flags_check = self._validate_quality_flags(quality_flags)
            validation_results['validation_checks']['quality_flags'] = flags_check
            
        # Check 6: Reference data comparison (if available)
        if reference_data is not None:
            ref_check = self._validate_against_reference(data, reference_data)
            validation_results['validation_checks']['reference_comparison'] = ref_check
            
        # Calculate overall quality score
        quality_score = self._calculate_overall_quality_score(validation_results['validation_checks'])
        validation_results['quality_score'] = quality_score
        
        # Determine overall quality rating
        if quality_score >= 0.8:
            validation_results['overall_quality'] = 'excellent'
        elif quality_score >= 0.6:
            validation_results['overall_quality'] = 'good'
        elif quality_score >= 0.4:
            validation_results['overall_quality'] = 'fair'
        else:
            validation_results['overall_quality'] = 'poor'
            
        # Generate recommendations
        validation_results['recommendations'] = self._generate_quality_recommendations(
            validation_results['validation_checks']
        )
        
        self.logger.info(f"Quality validation completed. Overall quality: {validation_results['overall_quality']}")
        return validation_results
        
    def process_quality_flags(
        self,
        quality_flags: np.ndarray,
        flag_meanings: Optional[Dict[int, str]] = None
    ) -> Dict[str, Any]:
        """
        Process and interpret quality flags.
        
        Args:
            quality_flags: Quality flag array
            flag_meanings: Optional dictionary mapping flag values to meanings
            
        Returns:
            dict: Processed quality flag information
        """
        if flag_meanings is None:
            flag_meanings = {v: k for k, v in self.QUALITY_FLAGS.items()}
            
        # Calculate flag statistics
        unique_flags, counts = np.unique(quality_flags, return_counts=True)
        total_pixels = quality_flags.size
        
        flag_stats = {}
        for flag, count in zip(unique_flags, counts):
            flag_name = flag_meanings.get(flag, f'UNKNOWN_{flag}')
            flag_stats[flag_name] = {
                'count': int(count),
                'percentage': float(count / total_pixels * 100),
                'flag_value': int(flag)
            }
            
        # Create quality masks
        quality_masks = {}
        for flag_name, flag_value in self.QUALITY_FLAGS.items():
            quality_masks[flag_name.lower() + '_mask'] = quality_flags == flag_value
            
        result = {
            'flag_statistics': flag_stats,
            'quality_masks': quality_masks,
            'total_pixels': total_pixels,
            'unique_flags': unique_flags.tolist(),
            'flag_meanings': flag_meanings
        }
        
        return result
        
    def create_data_mask(
        self,
        data: np.ndarray,
        quality_flags: Optional[np.ndarray] = None,
        mask_criteria: Dict[str, Any] = None
    ) -> np.ndarray:
        """
        Create a comprehensive data mask based on various criteria.
        
        Args:
            data: Input data array
            quality_flags: Optional quality flag array
            mask_criteria: Dictionary specifying masking criteria
            
        Returns:
            np.ndarray: Boolean mask (True for valid data)
        """
        if mask_criteria is None:
            mask_criteria = {
                'mask_missing': True,
                'mask_outliers': True,
                'mask_poor_quality': True,
                'valid_range': None
            }
            
        # Initialize mask (all True = all valid)
        mask = np.ones_like(data, dtype=bool)
        
        # Mask missing/invalid values
        if mask_criteria.get('mask_missing', True):
            mask &= np.isfinite(data)
            
        # Mask based on valid range
        if mask_criteria.get('valid_range') is not None:
            min_val, max_val = mask_criteria['valid_range']
            mask &= (data >= min_val) & (data <= max_val)
            
        # Mask based on quality flags
        if quality_flags is not None and mask_criteria.get('mask_poor_quality', True):
            # Mask pixels with poor quality flags
            poor_quality_flags = [
                self.QUALITY_FLAGS['POOR_QUALITY'],
                self.QUALITY_FLAGS['MISSING'],
                self.QUALITY_FLAGS['SENSOR_ERROR']
            ]
            for flag in poor_quality_flags:
                mask &= quality_flags != flag
                
        # Mask outliers if requested
        if mask_criteria.get('mask_outliers', True):
            outlier_mask = self._detect_outliers(data)
            mask &= ~outlier_mask
            
        return mask
        
    def _handle_missing_values(
        self,
        data: np.ndarray,
        quality_flags: np.ndarray
    ) -> Dict[str, Any]:
        """Handle missing and invalid values in the data."""
        # Identify missing values
        missing_mask = ~np.isfinite(data)
        pixels_modified = 0
        
        if np.any(missing_mask):
            self.logger.info(f"Found {np.sum(missing_mask)} missing values")
            
            if self.fill_method == 'interpolate':
                # Spatial interpolation for missing values
                if len(data.shape) == 3:
                    # Temporal data: interpolate each time step
                    for t in range(data.shape[0]):
                        time_slice = data[t]
                        time_missing = missing_mask[t]
                        if np.any(time_missing):
                            filled_slice = self._spatial_interpolation(time_slice, time_missing)
                            data[t] = filled_slice
                            quality_flags[t][time_missing] = self.QUALITY_FLAGS['INTERPOLATED']
                            pixels_modified += np.sum(time_missing)
                else:
                    # Single time step
                    data = self._spatial_interpolation(data, missing_mask)
                    quality_flags[missing_mask] = self.QUALITY_FLAGS['INTERPOLATED']
                    pixels_modified += np.sum(missing_mask)
                    
            elif self.fill_method == 'mean':
                # Fill with spatial mean
                valid_data = data[~missing_mask]
                if len(valid_data) > 0:
                    fill_value = np.mean(valid_data)
                    data[missing_mask] = fill_value
                    quality_flags[missing_mask] = self.QUALITY_FLAGS['INTERPOLATED']
                    pixels_modified += np.sum(missing_mask)
                    
            elif self.fill_method == 'median':
                # Fill with spatial median
                valid_data = data[~missing_mask]
                if len(valid_data) > 0:
                    fill_value = np.median(valid_data)
                    data[missing_mask] = fill_value
                    quality_flags[missing_mask] = self.QUALITY_FLAGS['INTERPOLATED']
                    pixels_modified += np.sum(missing_mask)
                    
        return {
            'data': data,
            'quality_flags': quality_flags,
            'pixels_modified': pixels_modified,
            'missing_pixels_found': int(np.sum(missing_mask))
        }
        
    def _apply_range_constraints(
        self,
        data: np.ndarray,
        quality_flags: np.ndarray,
        valid_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Apply valid range constraints to the data."""
        min_val, max_val = valid_range
        
        # Find values outside valid range
        out_of_range = (data < min_val) | (data > max_val)
        pixels_modified = 0
        
        if np.any(out_of_range):
            self.logger.info(f"Found {np.sum(out_of_range)} values outside range [{min_val}, {max_val}]")
            
            # Clip values to valid range
            data = np.clip(data, min_val, max_val)
            quality_flags[out_of_range] = self.QUALITY_FLAGS['OUTLIER_CORRECTED']
            pixels_modified = np.sum(out_of_range)
            
        return {
            'data': data,
            'quality_flags': quality_flags,
            'pixels_modified': pixels_modified,
            'out_of_range_pixels': int(np.sum(out_of_range))
        }
        
    def _detect_and_correct_outliers(
        self,
        data: np.ndarray,
        quality_flags: np.ndarray
    ) -> Dict[str, Any]:
        """Detect and correct outliers in the data."""
        outlier_mask = self._detect_outliers(data)
        pixels_modified = 0
        
        if np.any(outlier_mask):
            self.logger.info(f"Found {np.sum(outlier_mask)} outliers")
            
            # Correct outliers using spatial interpolation
            if len(data.shape) == 3:
                for t in range(data.shape[0]):
                    time_outliers = outlier_mask[t]
                    if np.any(time_outliers):
                        corrected_slice = self._spatial_interpolation(data[t], time_outliers)
                        data[t] = corrected_slice
                        quality_flags[t][time_outliers] = self.QUALITY_FLAGS['OUTLIER_CORRECTED']
                        pixels_modified += np.sum(time_outliers)
            else:
                data = self._spatial_interpolation(data, outlier_mask)
                quality_flags[outlier_mask] = self.QUALITY_FLAGS['OUTLIER_CORRECTED']
                pixels_modified = np.sum(outlier_mask)
                
        return {
            'data': data,
            'quality_flags': quality_flags,
            'pixels_modified': pixels_modified,
            'outliers_found': int(np.sum(outlier_mask))
        }
        
    def _detect_outliers(self, data: np.ndarray) -> np.ndarray:
        """Detect outliers using the specified method."""
        if self.outlier_method == 'iqr':
            return self._iqr_outliers(data)
        elif self.outlier_method == 'zscore':
            return self._zscore_outliers(data)
        elif self.outlier_method == 'isolation':
            return self._isolation_outliers(data)
        else:
            raise ValueError(f"Unknown outlier method: {self.outlier_method}")
            
    def _iqr_outliers(self, data: np.ndarray) -> np.ndarray:
        """Detect outliers using Interquartile Range method."""
        valid_data = data[np.isfinite(data)]
        if len(valid_data) == 0:
            return np.zeros_like(data, dtype=bool)
            
        q1, q3 = np.percentile(valid_data, [25, 75])
        iqr = q3 - q1
        lower_bound = q1 - self.outlier_threshold * iqr
        upper_bound = q3 + self.outlier_threshold * iqr
        
        return (data < lower_bound) | (data > upper_bound)
        
    def _zscore_outliers(self, data: np.ndarray) -> np.ndarray:
        """Detect outliers using Z-score method."""
        valid_data = data[np.isfinite(data)]
        if len(valid_data) == 0:
            return np.zeros_like(data, dtype=bool)
            
        mean_val = np.mean(valid_data)
        std_val = np.std(valid_data)
        
        if std_val == 0:
            return np.zeros_like(data, dtype=bool)
            
        z_scores = np.abs((data - mean_val) / std_val)
        return z_scores > self.outlier_threshold
        
    def _isolation_outliers(self, data: np.ndarray) -> np.ndarray:
        """Detect outliers using spatial isolation method."""
        # This is a simplified spatial outlier detection
        # Real implementation would use more sophisticated methods
        
        if len(data.shape) < 2:
            return np.zeros_like(data, dtype=bool)
            
        # Use median filter to identify spatially isolated values
        if len(data.shape) == 3:
            outliers = np.zeros_like(data, dtype=bool)
            for t in range(data.shape[0]):
                median_filtered = ndimage.median_filter(data[t], size=3)
                diff = np.abs(data[t] - median_filtered)
                threshold = self.outlier_threshold * np.std(diff[np.isfinite(diff)])
                outliers[t] = diff > threshold
        else:
            median_filtered = ndimage.median_filter(data, size=3)
            diff = np.abs(data - median_filtered)
            threshold = self.outlier_threshold * np.std(diff[np.isfinite(diff)])
            outliers = diff > threshold
            
        return outliers
        
    def _spatial_interpolation(
        self,
        data: np.ndarray,
        missing_mask: np.ndarray
    ) -> np.ndarray:
        """Perform spatial interpolation to fill missing values."""
        if not np.any(missing_mask):
            return data
            
        # Simple nearest neighbor interpolation
        # In practice, you might use more sophisticated methods
        filled_data = data.copy()
        
        # Use scipy's distance transform for nearest neighbor
        valid_mask = ~missing_mask & np.isfinite(data)
        
        if np.any(valid_mask):
            # Find nearest valid pixels
            distance, indices = ndimage.distance_transform_edt(
                ~valid_mask, return_indices=True
            )
            
            # Fill missing values with nearest valid values
            filled_data[missing_mask] = data[tuple(indices[:, missing_mask])]
            
        return filled_data
        
    def _spatial_consistency_check(
        self,
        data: np.ndarray,
        quality_flags: np.ndarray
    ) -> Dict[str, Any]:
        """Check spatial consistency and flag suspicious patterns."""
        pixels_modified = 0
        
        if len(data.shape) < 2:
            return {
                'data': data,
                'quality_flags': quality_flags,
                'pixels_modified': pixels_modified
            }
            
        # Check for spatially inconsistent values
        if len(data.shape) == 3:
            for t in range(data.shape[0]):
                # Calculate local spatial statistics
                local_mean = ndimage.uniform_filter(data[t], size=3)
                local_std = ndimage.generic_filter(data[t], np.std, size=3)
                
                # Flag pixels that deviate significantly from local neighborhood
                deviation = np.abs(data[t] - local_mean)
                suspicious = deviation > (2 * local_std)
                
                # Update quality flags for suspicious pixels
                quality_flags[t][suspicious] = self.QUALITY_FLAGS['POOR_QUALITY']
                pixels_modified += np.sum(suspicious)
        else:
            local_mean = ndimage.uniform_filter(data, size=3)
            local_std = ndimage.generic_filter(data, np.std, size=3)
            
            deviation = np.abs(data - local_mean)
            suspicious = deviation > (2 * local_std)
            
            quality_flags[suspicious] = self.QUALITY_FLAGS['POOR_QUALITY']
            pixels_modified = np.sum(suspicious)
            
        return {
            'data': data,
            'quality_flags': quality_flags,
            'pixels_modified': pixels_modified
        }
        
    def _temporal_consistency_check(
        self,
        data: np.ndarray,
        quality_flags: np.ndarray
    ) -> Dict[str, Any]:
        """Check temporal consistency for time series data."""
        if len(data.shape) != 3:
            return {
                'data': data,
                'quality_flags': quality_flags,
                'pixels_modified': 0
            }
            
        pixels_modified = 0
        
        # Calculate temporal statistics for each pixel
        temporal_mean = np.mean(data, axis=0)
        temporal_std = np.std(data, axis=0)
        
        # Flag pixels with extreme temporal variations
        for t in range(data.shape[0]):
            deviation = np.abs(data[t] - temporal_mean)
            suspicious = deviation > (3 * temporal_std)
            
            quality_flags[t][suspicious] = self.QUALITY_FLAGS['POOR_QUALITY']
            pixels_modified += np.sum(suspicious)
            
        return {
            'data': data,
            'quality_flags': quality_flags,
            'pixels_modified': pixels_modified
        }
        
    def _calculate_quality_statistics(self, quality_flags: np.ndarray) -> Dict[str, Any]:
        """Calculate comprehensive quality statistics."""
        unique_flags, counts = np.unique(quality_flags, return_counts=True)
        total_pixels = quality_flags.size
        
        stats = {}
        for flag, count in zip(unique_flags, counts):
            flag_name = None
            for name, value in self.QUALITY_FLAGS.items():
                if value == flag:
                    flag_name = name
                    break
            if flag_name is None:
                flag_name = f'UNKNOWN_{flag}'
                
            stats[flag_name] = {
                'count': int(count),
                'percentage': float(count / total_pixels * 100)
            }
            
        return stats
        
    def _validate_missing_data(self, data: np.ndarray) -> Dict[str, Any]:
        """Validate missing data patterns."""
        missing_mask = ~np.isfinite(data)
        missing_count = np.sum(missing_mask)
        total_pixels = data.size
        missing_percentage = missing_count / total_pixels * 100
        
        # Assess missing data severity
        if missing_percentage < 5:
            severity = 'low'
            score = 1.0
        elif missing_percentage < 15:
            severity = 'moderate'
            score = 0.7
        elif missing_percentage < 30:
            severity = 'high'
            score = 0.4
        else:
            severity = 'critical'
            score = 0.1
            
        return {
            'missing_count': int(missing_count),
            'missing_percentage': float(missing_percentage),
            'severity': severity,
            'score': score,
            'passed': missing_percentage < 30
        }
        
    def _validate_value_ranges(self, data: np.ndarray) -> Dict[str, Any]:
        """Validate data value ranges."""
        valid_data = data[np.isfinite(data)]
        
        if len(valid_data) == 0:
            return {
                'score': 0.0,
                'passed': False,
                'message': 'No valid data found'
            }
            
        data_min = np.min(valid_data)
        data_max = np.max(valid_data)
        data_range = data_max - data_min
        
        # Check for reasonable ranges (this is domain-specific)
        # For now, just check that we have some variation
        if data_range == 0:
            score = 0.0
            passed = False
            message = 'No variation in data values'
        elif data_range < 1e-10:
            score = 0.3
            passed = False
            message = 'Very small data range detected'
        else:
            score = 1.0
            passed = True
            message = 'Data range appears reasonable'
            
        return {
            'min_value': float(data_min),
            'max_value': float(data_max),
            'range': float(data_range),
            'score': score,
            'passed': passed,
            'message': message
        }
        
    def _validate_statistical_consistency(self, data: np.ndarray) -> Dict[str, Any]:
        """Validate statistical consistency of the data."""
        valid_data = data[np.isfinite(data)]
        
        if len(valid_data) == 0:
            return {
                'score': 0.0,
                'passed': False,
                'message': 'No valid data for statistical analysis'
            }
            
        # Calculate basic statistics
        mean_val = np.mean(valid_data)
        std_val = np.std(valid_data)
        skewness = stats.skew(valid_data)
        kurtosis = stats.kurtosis(valid_data)
        
        # Assess statistical reasonableness
        score = 1.0
        issues = []
        
        # Check for extreme skewness
        if abs(skewness) > 3:
            score -= 0.2
            issues.append(f'High skewness: {skewness:.2f}')
            
        # Check for extreme kurtosis
        if abs(kurtosis) > 10:
            score -= 0.2
            issues.append(f'High kurtosis: {kurtosis:.2f}')
            
        # Check coefficient of variation
        if std_val > 0:
            cv = std_val / abs(mean_val) if mean_val != 0 else float('inf')
            if cv > 2:
                score -= 0.2
                issues.append(f'High coefficient of variation: {cv:.2f}')
                
        score = max(score, 0.0)
        
        return {
            'mean': float(mean_val),
            'std': float(std_val),
            'skewness': float(skewness),
            'kurtosis': float(kurtosis),
            'coefficient_of_variation': float(cv) if 'cv' in locals() else None,
            'score': score,
            'passed': score >= 0.6,
            'issues': issues
        }
        
    def _validate_spatial_patterns(self, data: np.ndarray) -> Dict[str, Any]:
        """Validate spatial patterns in the data."""
        if len(data.shape) < 2:
            return {
                'score': 0.5,
                'passed': True,
                'message': 'No spatial dimensions to validate'
            }
            
        # Calculate spatial autocorrelation (simplified)
        if len(data.shape) == 3:
            # Use first time step for spatial analysis
            spatial_data = data[0]
        else:
            spatial_data = data
            
        valid_mask = np.isfinite(spatial_data)
        if not np.any(valid_mask):
            return {
                'score': 0.0,
                'passed': False,
                'message': 'No valid spatial data'
            }
            
        # Simple spatial pattern check using local variance
        local_var = ndimage.generic_filter(spatial_data, np.var, size=3)
        mean_local_var = np.mean(local_var[valid_mask])
        
        # Assess spatial coherence
        if mean_local_var == 0:
            score = 0.3
            message = 'No spatial variation detected'
        elif mean_local_var < 1e-10:
            score = 0.5
            message = 'Very low spatial variation'
        else:
            score = 1.0
            message = 'Reasonable spatial patterns detected'
            
        return {
            'mean_local_variance': float(mean_local_var),
            'score': score,
            'passed': score >= 0.5,
            'message': message
        }
        
    def _validate_quality_flags(self, quality_flags: np.ndarray) -> Dict[str, Any]:
        """Validate quality flag distribution."""
        unique_flags, counts = np.unique(quality_flags, return_counts=True)
        total_pixels = quality_flags.size
        
        # Calculate percentage of good quality pixels
        good_pixels = np.sum(quality_flags == self.QUALITY_FLAGS['GOOD'])
        good_percentage = good_pixels / total_pixels * 100
        
        # Assess quality flag distribution
        if good_percentage >= 80:
            score = 1.0
            message = 'Excellent data quality'
        elif good_percentage >= 60:
            score = 0.8
            message = 'Good data quality'
        elif good_percentage >= 40:
            score = 0.6
            message = 'Fair data quality'
        elif good_percentage >= 20:
            score = 0.4
            message = 'Poor data quality'
        else:
            score = 0.2
            message = 'Very poor data quality'
            
        return {
            'good_pixels_percentage': float(good_percentage),
            'flag_distribution': {int(flag): int(count) for flag, count in zip(unique_flags, counts)},
            'score': score,
            'passed': good_percentage >= 50,
            'message': message
        }
        
    def _validate_against_reference(
        self,
        data: np.ndarray,
        reference_data: np.ndarray
    ) -> Dict[str, Any]:
        """Validate data against reference dataset."""
        if data.shape != reference_data.shape:
            return {
                'score': 0.0,
                'passed': False,
                'message': 'Shape mismatch with reference data'
            }
            
        # Find common valid pixels
        valid_mask = np.isfinite(data) & np.isfinite(reference_data)
        
        if not np.any(valid_mask):
            return {
                'score': 0.0,
                'passed': False,
                'message': 'No common valid pixels with reference data'
            }
            
        data_valid = data[valid_mask]
        ref_valid = reference_data[valid_mask]
        
        # Calculate correlation
        correlation = np.corrcoef(data_valid, ref_valid)[0, 1]
        
        # Calculate RMSE
        rmse = np.sqrt(np.mean((data_valid - ref_valid) ** 2))
        
        # Calculate bias
        bias = np.mean(data_valid - ref_valid)
        
        # Assess agreement with reference
        if correlation >= 0.8:
            score = 1.0
        elif correlation >= 0.6:
            score = 0.8
        elif correlation >= 0.4:
            score = 0.6
        elif correlation >= 0.2:
            score = 0.4
        else:
            score = 0.2
            
        return {
            'correlation': float(correlation),
            'rmse': float(rmse),
            'bias': float(bias),
            'common_pixels': int(np.sum(valid_mask)),
            'score': score,
            'passed': correlation >= 0.5,
            'message': f'Correlation with reference: {correlation:.3f}'
        }
        
    def _calculate_overall_quality_score(self, validation_checks: Dict[str, Any]) -> float:
        """Calculate overall quality score from individual checks."""
        scores = []
        weights = {
            'missing_data': 0.25,
            'value_ranges': 0.15,
            'statistical_consistency': 0.20,
            'spatial_patterns': 0.15,
            'quality_flags': 0.15,
            'reference_comparison': 0.10
        }
        
        total_weight = 0
        weighted_score = 0
        
        for check_name, check_result in validation_checks.items():
            if 'score' in check_result:
                weight = weights.get(check_name, 0.1)
                weighted_score += check_result['score'] * weight
                total_weight += weight
                
        if total_weight > 0:
            return weighted_score / total_weight
        else:
            return 0.0
            
    def _generate_quality_recommendations(
        self,
        validation_checks: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []
        
        # Check missing data
        if 'missing_data' in validation_checks:
            missing_check = validation_checks['missing_data']
            if missing_check['missing_percentage'] > 15:
                recommendations.append(
                    f"High percentage of missing data ({missing_check['missing_percentage']:.1f}%). "
                    "Consider gap-filling or using alternative datasets."
                )
                
        # Check quality flags
        if 'quality_flags' in validation_checks:
            flags_check = validation_checks['quality_flags']
            if flags_check['good_pixels_percentage'] < 60:
                recommendations.append(
                    f"Low percentage of good quality pixels ({flags_check['good_pixels_percentage']:.1f}%). "
                    "Consider additional quality filtering or data preprocessing."
                )
                
        # Check reference comparison
        if 'reference_comparison' in validation_checks:
            ref_check = validation_checks['reference_comparison']
            if ref_check['correlation'] < 0.5:
                recommendations.append(
                    f"Low correlation with reference data ({ref_check['correlation']:.3f}). "
                    "Verify data processing steps and consider bias correction."
                )
                
        if not recommendations:
            recommendations.append("Data quality appears acceptable for analysis.")
            
        return recommendations


def create_data_cleaner(
    outlier_method: str = 'iqr',
    outlier_threshold: float = 3.0,
    fill_method: str = 'interpolate'
) -> DataCleaner:
    """
    Convenience function to create a data cleaner.
    
    Args:
        outlier_method: Method for outlier detection
        outlier_threshold: Threshold for outlier detection
        fill_method: Method for filling missing values
        
    Returns:
        DataCleaner: Initialized data cleaner
    """
    return DataCleaner(outlier_method, outlier_threshold, fill_method)