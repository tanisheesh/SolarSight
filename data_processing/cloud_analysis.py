"""Cloud cover frequency calculation from Sentinel-2 data."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime, timedelta
import warnings

# Suppress numpy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class CloudCoverAnalyzer:
    """Analyzes cloud cover frequency from Sentinel-2 satellite data."""
    
    def __init__(self, cloud_threshold: float = 0.4):
        """
        Initialize cloud cover analyzer.
        
        Args:
            cloud_threshold: Cloud probability threshold (0-1) for binary classification
        """
        self.cloud_threshold = cloud_threshold
        self.logger = logging.getLogger(__name__)
        
        # Cloud detection parameters
        self.CLOUD_PARAMS = {
            'probability_threshold': cloud_threshold,
            'min_cloud_size': 4,  # Minimum connected pixels for cloud detection
            'shadow_threshold': 0.3,  # Threshold for cloud shadow detection
            'cirrus_threshold': 0.2   # Threshold for cirrus cloud detection
        }
        
    def calculate_cloud_frequency(
        self,
        cloud_probability_data: np.ndarray,
        dates: Optional[List[datetime]] = None,
        method: str = 'probability',
        temporal_aggregation: str = 'mean'
    ) -> Dict[str, Any]:
        """
        Calculate cloud cover frequency from cloud probability data.
        
        Args:
            cloud_probability_data: Cloud probability array (time, lat, lon) or (lat, lon)
                                  Values should be in range [0, 1]
            dates: Optional list of datetime objects for temporal analysis
            method: Cloud detection method ('probability', 'binary', 'adaptive')
            temporal_aggregation: How to aggregate over time ('mean', 'median', 'max')
            
        Returns:
            dict: Dictionary containing cloud frequency data and metadata
        """
        self.logger.info(f"Calculating cloud frequency using {method} method")
        
        # Validate input data
        if not isinstance(cloud_probability_data, np.ndarray):
            raise ValueError("Cloud probability data must be a numpy array")
            
        # Handle different input shapes
        if len(cloud_probability_data.shape) == 2:
            # Single time step
            cloud_data = cloud_probability_data[np.newaxis, :, :]
            single_timestep = True
        elif len(cloud_probability_data.shape) == 3:
            # Multiple time steps
            cloud_data = cloud_probability_data
            single_timestep = False
        else:
            raise ValueError("Cloud data must be 2D (lat, lon) or 3D (time, lat, lon)")
            
        # Validate data range
        if np.any((cloud_data < 0) | (cloud_data > 1)):
            self.logger.warning("Cloud probability values outside [0,1] range detected")
            cloud_data = np.clip(cloud_data, 0, 1)
            
        # Handle masked arrays
        if np.ma.is_masked(cloud_data):
            valid_mask = ~cloud_data.mask
            cloud_values = cloud_data.data
        else:
            valid_mask = np.isfinite(cloud_data)
            cloud_values = cloud_data
            
        self.logger.info(f"Processing cloud data with shape {cloud_data.shape}")
        self.logger.info(f"Valid pixels: {np.sum(valid_mask)} / {cloud_data.size}")
        
        # Calculate cloud frequency based on method
        if method == 'probability':
            cloud_frequency = self._probability_based_frequency(
                cloud_values, valid_mask, temporal_aggregation
            )
        elif method == 'binary':
            cloud_frequency = self._binary_based_frequency(
                cloud_values, valid_mask, temporal_aggregation
            )
        elif method == 'adaptive':
            cloud_frequency = self._adaptive_frequency(
                cloud_values, valid_mask, temporal_aggregation
            )
        else:
            raise ValueError(f"Unknown cloud frequency method: {method}")
            
        # Calculate additional cloud statistics
        cloud_stats = self._calculate_cloud_statistics(cloud_values, valid_mask)
        
        # Prepare result dictionary
        result = {
            'cloud_frequency': cloud_frequency,
            'valid_mask': valid_mask,
            'cloud_statistics': cloud_stats,
            'metadata': {
                'method': method,
                'temporal_aggregation': temporal_aggregation,
                'cloud_threshold': self.cloud_threshold,
                'input_shape': cloud_probability_data.shape,
                'output_shape': cloud_frequency.shape,
                'single_timestep': single_timestep,
                'valid_pixels': int(np.sum(valid_mask)),
                'total_pixels': int(cloud_data.size),
                'calculation_time': datetime.now().isoformat()
            }
        }
        
        # Add temporal information if dates provided
        if dates is not None:
            if len(dates) != cloud_data.shape[0]:
                self.logger.warning("Date list length doesn't match time dimension")
            else:
                result['temporal_info'] = {
                    'dates': [d.isoformat() for d in dates],
                    'date_range': (min(dates).isoformat(), max(dates).isoformat()),
                    'time_span_days': (max(dates) - min(dates)).days
                }
                
        # Add frequency statistics
        if np.ma.is_masked(cloud_frequency):
            valid_freq = cloud_frequency.compressed()
        else:
            valid_freq = cloud_frequency[np.isfinite(cloud_frequency)]
            
        if len(valid_freq) > 0:
            result['frequency_statistics'] = {
                'min': float(np.min(valid_freq)),
                'max': float(np.max(valid_freq)),
                'mean': float(np.mean(valid_freq)),
                'std': float(np.std(valid_freq)),
                'median': float(np.median(valid_freq)),
                'percentiles': {
                    'p25': float(np.percentile(valid_freq, 25)),
                    'p75': float(np.percentile(valid_freq, 75)),
                    'p90': float(np.percentile(valid_freq, 90))
                }
            }
        else:
            result['frequency_statistics'] = None
            
        self.logger.info(f"Calculated cloud frequency with mean: "
                        f"{result['frequency_statistics']['mean']:.3f}")
        
        return result
        
    def temporal_cloud_patterns(
        self,
        cloud_probability_data: np.ndarray,
        dates: List[datetime],
        analysis_type: str = 'monthly'
    ) -> Dict[str, Any]:
        """
        Analyze temporal patterns in cloud cover.
        
        Args:
            cloud_probability_data: Cloud probability array (time, lat, lon)
            dates: List of datetime objects corresponding to time dimension
            analysis_type: Type of temporal analysis ('monthly', 'seasonal', 'daily')
            
        Returns:
            dict: Temporal cloud pattern analysis results
        """
        self.logger.info(f"Analyzing {analysis_type} cloud patterns")
        
        if len(dates) != cloud_probability_data.shape[0]:
            raise ValueError("Number of dates must match time dimension")
            
        if analysis_type == 'monthly':
            return self._monthly_cloud_patterns(cloud_probability_data, dates)
        elif analysis_type == 'seasonal':
            return self._seasonal_cloud_patterns(cloud_probability_data, dates)
        elif analysis_type == 'daily':
            return self._daily_cloud_patterns(cloud_probability_data, dates)
        else:
            raise ValueError(f"Unknown analysis type: {analysis_type}")
            
    def cloud_persistence_analysis(
        self,
        cloud_probability_data: np.ndarray,
        dates: List[datetime],
        persistence_threshold: int = 3
    ) -> Dict[str, Any]:
        """
        Analyze cloud persistence (consecutive cloudy days).
        
        Args:
            cloud_probability_data: Cloud probability array (time, lat, lon)
            dates: List of datetime objects
            persistence_threshold: Minimum consecutive days to consider persistent
            
        Returns:
            dict: Cloud persistence analysis results
        """
        self.logger.info(f"Analyzing cloud persistence (threshold: {persistence_threshold} days)")
        
        if len(dates) != cloud_probability_data.shape[0]:
            raise ValueError("Number of dates must match time dimension")
            
        # Convert probabilities to binary cloud mask
        cloud_binary = cloud_probability_data > self.cloud_threshold
        
        # Calculate persistence for each pixel
        persistence_map = np.zeros(cloud_binary.shape[1:], dtype=np.int32)
        max_persistence_map = np.zeros(cloud_binary.shape[1:], dtype=np.int32)
        
        for i in range(cloud_binary.shape[1]):
            for j in range(cloud_binary.shape[2]):
                pixel_series = cloud_binary[:, i, j]
                
                # Find consecutive cloudy periods
                consecutive_counts = []
                current_count = 0
                
                for is_cloudy in pixel_series:
                    if is_cloudy:
                        current_count += 1
                    else:
                        if current_count > 0:
                            consecutive_counts.append(current_count)
                        current_count = 0
                        
                # Don't forget the last sequence
                if current_count > 0:
                    consecutive_counts.append(current_count)
                    
                # Calculate persistence metrics
                if consecutive_counts:
                    max_persistence_map[i, j] = max(consecutive_counts)
                    avg_persistence = np.mean([c for c in consecutive_counts if c >= persistence_threshold])
                    persistence_map[i, j] = avg_persistence if not np.isnan(avg_persistence) else 0
                    
        # Calculate summary statistics
        persistent_pixels = persistence_map >= persistence_threshold
        persistence_stats = {
            'persistent_pixel_fraction': float(np.sum(persistent_pixels) / persistent_pixels.size),
            'mean_persistence': float(np.mean(persistence_map[persistent_pixels])) if np.any(persistent_pixels) else 0,
            'max_persistence': int(np.max(max_persistence_map)),
            'persistence_threshold': persistence_threshold
        }
        
        result = {
            'persistence_map': persistence_map,
            'max_persistence_map': max_persistence_map,
            'persistent_pixels': persistent_pixels,
            'persistence_statistics': persistence_stats,
            'metadata': {
                'analysis_type': 'cloud_persistence',
                'threshold_days': persistence_threshold,
                'time_span': len(dates),
                'date_range': (min(dates).isoformat(), max(dates).isoformat())
            }
        }
        
        self.logger.info(f"Cloud persistence analysis completed. "
                        f"Persistent pixels: {persistence_stats['persistent_pixel_fraction']:.1%}")
        
        return result
        
    def clear_sky_frequency(
        self,
        cloud_probability_data: np.ndarray,
        clear_threshold: float = 0.1
    ) -> Dict[str, Any]:
        """
        Calculate clear sky frequency (complement of cloud frequency).
        
        Args:
            cloud_probability_data: Cloud probability array
            clear_threshold: Maximum cloud probability for clear sky classification
            
        Returns:
            dict: Clear sky frequency data and statistics
        """
        self.logger.info(f"Calculating clear sky frequency (threshold: {clear_threshold})")
        
        # Calculate cloud frequency first
        cloud_result = self.calculate_cloud_frequency(
            cloud_probability_data, method='probability'
        )
        
        # Calculate clear sky frequency as complement
        cloud_freq = cloud_result['cloud_frequency']
        clear_freq = 1.0 - cloud_freq
        
        # Also calculate strict clear sky frequency using threshold
        if len(cloud_probability_data.shape) == 3:
            # Multi-temporal data
            clear_binary = cloud_probability_data < clear_threshold
            strict_clear_freq = np.mean(clear_binary, axis=0)
        else:
            # Single timestep
            strict_clear_freq = (cloud_probability_data < clear_threshold).astype(float)
            
        result = {
            'clear_sky_frequency': clear_freq,
            'strict_clear_frequency': strict_clear_freq,
            'clear_threshold': clear_threshold,
            'metadata': {
                'calculation_method': 'complement_of_cloud_frequency',
                'clear_threshold': clear_threshold,
                'input_shape': cloud_probability_data.shape
            }
        }
        
        # Add statistics
        if np.ma.is_masked(clear_freq):
            valid_clear = clear_freq.compressed()
        else:
            valid_clear = clear_freq[np.isfinite(clear_freq)]
            
        if len(valid_clear) > 0:
            result['clear_sky_statistics'] = {
                'min': float(np.min(valid_clear)),
                'max': float(np.max(valid_clear)),
                'mean': float(np.mean(valid_clear)),
                'std': float(np.std(valid_clear)),
                'median': float(np.median(valid_clear))
            }
            
        self.logger.info(f"Clear sky frequency calculated with mean: "
                        f"{result['clear_sky_statistics']['mean']:.3f}")
        
        return result
        
    def _probability_based_frequency(
        self,
        cloud_data: np.ndarray,
        valid_mask: np.ndarray,
        aggregation: str
    ) -> np.ndarray:
        """Calculate cloud frequency using probability values directly."""
        if len(cloud_data.shape) == 3:
            # Multi-temporal: aggregate over time
            if aggregation == 'mean':
                frequency = np.ma.mean(np.ma.array(cloud_data, mask=~valid_mask), axis=0)
            elif aggregation == 'median':
                frequency = np.ma.median(np.ma.array(cloud_data, mask=~valid_mask), axis=0)
            elif aggregation == 'max':
                frequency = np.ma.max(np.ma.array(cloud_data, mask=~valid_mask), axis=0)
            else:
                raise ValueError(f"Unknown aggregation method: {aggregation}")
        else:
            # Single timestep: return as-is
            frequency = np.ma.array(cloud_data[0], mask=~valid_mask[0])
            
        return frequency
        
    def _binary_based_frequency(
        self,
        cloud_data: np.ndarray,
        valid_mask: np.ndarray,
        aggregation: str
    ) -> np.ndarray:
        """Calculate cloud frequency using binary cloud classification."""
        # Convert probabilities to binary
        cloud_binary = cloud_data > self.cloud_threshold
        
        if len(cloud_data.shape) == 3:
            # Multi-temporal: calculate frequency as fraction of cloudy timesteps
            valid_timesteps = np.sum(valid_mask, axis=0)
            cloudy_timesteps = np.sum(cloud_binary & valid_mask, axis=0)
            
            # Avoid division by zero
            frequency = np.divide(
                cloudy_timesteps.astype(float),
                valid_timesteps.astype(float),
                out=np.zeros_like(cloudy_timesteps, dtype=float),
                where=valid_timesteps > 0
            )
        else:
            # Single timestep: return binary classification as frequency
            frequency = cloud_binary[0].astype(float)
            frequency[~valid_mask[0]] = np.nan
            
        return frequency
        
    def _adaptive_frequency(
        self,
        cloud_data: np.ndarray,
        valid_mask: np.ndarray,
        aggregation: str
    ) -> np.ndarray:
        """Calculate cloud frequency using adaptive thresholding."""
        # Calculate local adaptive thresholds based on spatial statistics
        if len(cloud_data.shape) == 3:
            # Use temporal mean as baseline for adaptive threshold
            temporal_mean = np.ma.mean(np.ma.array(cloud_data, mask=~valid_mask), axis=0)
            
            # Adaptive threshold: higher in generally cloudy areas, lower in clear areas
            adaptive_threshold = np.clip(
                self.cloud_threshold + 0.2 * (temporal_mean - 0.5),
                0.1, 0.8
            )
            
            # Apply adaptive threshold
            cloud_binary = cloud_data > adaptive_threshold[np.newaxis, :, :]
            
            # Calculate frequency
            valid_timesteps = np.sum(valid_mask, axis=0)
            cloudy_timesteps = np.sum(cloud_binary & valid_mask, axis=0)
            
            frequency = np.divide(
                cloudy_timesteps.astype(float),
                valid_timesteps.astype(float),
                out=np.zeros_like(cloudy_timesteps, dtype=float),
                where=valid_timesteps > 0
            )
        else:
            # Single timestep: use global threshold
            frequency = (cloud_data[0] > self.cloud_threshold).astype(float)
            frequency[~valid_mask[0]] = np.nan
            
        return frequency
        
    def _calculate_cloud_statistics(
        self,
        cloud_data: np.ndarray,
        valid_mask: np.ndarray
    ) -> Dict[str, Any]:
        """Calculate comprehensive cloud statistics."""
        valid_cloud_data = cloud_data[valid_mask]
        
        if len(valid_cloud_data) == 0:
            return {'no_valid_data': True}
            
        stats = {
            'probability_statistics': {
                'min': float(np.min(valid_cloud_data)),
                'max': float(np.max(valid_cloud_data)),
                'mean': float(np.mean(valid_cloud_data)),
                'std': float(np.std(valid_cloud_data)),
                'median': float(np.median(valid_cloud_data))
            },
            'cloud_coverage': {
                'clear_pixels': float(np.sum(valid_cloud_data < 0.1) / len(valid_cloud_data)),
                'partly_cloudy_pixels': float(np.sum((valid_cloud_data >= 0.1) & (valid_cloud_data < 0.6)) / len(valid_cloud_data)),
                'cloudy_pixels': float(np.sum(valid_cloud_data >= 0.6) / len(valid_cloud_data))
            }
        }
        
        return stats
        
    def _monthly_cloud_patterns(
        self,
        cloud_data: np.ndarray,
        dates: List[datetime]
    ) -> Dict[str, Any]:
        """Analyze monthly cloud patterns."""
        monthly_data = {}
        monthly_stats = {}
        
        # Group data by month
        for i, date in enumerate(dates):
            month_key = f"{date.year}-{date.month:02d}"
            if month_key not in monthly_data:
                monthly_data[month_key] = []
            monthly_data[month_key].append(i)
            
        # Calculate monthly statistics
        for month, indices in monthly_data.items():
            month_cloud_data = cloud_data[indices]
            monthly_mean = np.ma.mean(month_cloud_data, axis=0)
            
            # Calculate statistics for valid pixels
            valid_pixels = monthly_mean[np.isfinite(monthly_mean)]
            if len(valid_pixels) > 0:
                monthly_stats[month] = {
                    'mean_cloud_probability': monthly_mean,
                    'statistics': {
                        'min': float(np.min(valid_pixels)),
                        'max': float(np.max(valid_pixels)),
                        'mean': float(np.mean(valid_pixels)),
                        'std': float(np.std(valid_pixels))
                    },
                    'observations': len(indices)
                }
                
        return {
            'monthly_patterns': monthly_stats,
            'months': sorted(monthly_stats.keys()),
            'analysis_type': 'monthly'
        }
        
    def _seasonal_cloud_patterns(
        self,
        cloud_data: np.ndarray,
        dates: List[datetime],
        hemisphere: str = 'northern'
    ) -> Dict[str, Any]:
        """Analyze seasonal cloud patterns."""
        # Define seasons based on hemisphere
        if hemisphere.lower() == 'northern':
            season_months = {
                'spring': [3, 4, 5],
                'summer': [6, 7, 8],
                'autumn': [9, 10, 11],
                'winter': [12, 1, 2]
            }
        else:
            season_months = {
                'spring': [9, 10, 11],
                'summer': [12, 1, 2],
                'autumn': [3, 4, 5],
                'winter': [6, 7, 8]
            }
            
        seasonal_data = {}
        seasonal_stats = {}
        
        # Group data by seasons
        for season, months in season_months.items():
            indices = [i for i, date in enumerate(dates) if date.month in months]
            if indices:
                seasonal_data[season] = indices
                season_cloud_data = cloud_data[indices]
                seasonal_mean = np.ma.mean(season_cloud_data, axis=0)
                
                valid_pixels = seasonal_mean[np.isfinite(seasonal_mean)]
                if len(valid_pixels) > 0:
                    seasonal_stats[season] = {
                        'mean_cloud_probability': seasonal_mean,
                        'statistics': {
                            'min': float(np.min(valid_pixels)),
                            'max': float(np.max(valid_pixels)),
                            'mean': float(np.mean(valid_pixels)),
                            'std': float(np.std(valid_pixels))
                        },
                        'observations': len(indices)
                    }
                    
        return {
            'seasonal_patterns': seasonal_stats,
            'seasons': list(seasonal_stats.keys()),
            'hemisphere': hemisphere,
            'analysis_type': 'seasonal'
        }
        
    def _daily_cloud_patterns(
        self,
        cloud_data: np.ndarray,
        dates: List[datetime]
    ) -> Dict[str, Any]:
        """Analyze daily cloud patterns (day of week, day of year)."""
        # Group by day of week
        dow_data = {i: [] for i in range(7)}  # 0=Monday, 6=Sunday
        
        for i, date in enumerate(dates):
            dow = date.weekday()
            dow_data[dow].append(i)
            
        # Calculate day-of-week statistics
        dow_stats = {}
        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for dow, indices in dow_data.items():
            if indices:
                dow_cloud_data = cloud_data[indices]
                dow_mean = np.ma.mean(dow_cloud_data, axis=0)
                
                valid_pixels = dow_mean[np.isfinite(dow_mean)]
                if len(valid_pixels) > 0:
                    dow_stats[day_names[dow]] = {
                        'mean_cloud_probability': float(np.mean(valid_pixels)),
                        'std_cloud_probability': float(np.std(valid_pixels)),
                        'observations': len(indices)
                    }
                    
        return {
            'day_of_week_patterns': dow_stats,
            'analysis_type': 'daily'
        }


def create_cloud_analyzer(cloud_threshold: float = 0.4) -> CloudCoverAnalyzer:
    """
    Convenience function to create a cloud cover analyzer.
    
    Args:
        cloud_threshold: Cloud probability threshold for binary classification
        
    Returns:
        CloudCoverAnalyzer: Initialized cloud analyzer
    """
    return CloudCoverAnalyzer(cloud_threshold=cloud_threshold)


def calculate_cloud_free_days(
    cloud_probability_data: np.ndarray,
    dates: List[datetime],
    clear_threshold: float = 0.1
) -> Dict[str, Any]:
    """
    Calculate the number of cloud-free days for each pixel.
    
    Args:
        cloud_probability_data: Cloud probability array (time, lat, lon)
        dates: List of datetime objects
        clear_threshold: Maximum cloud probability for clear classification
        
    Returns:
        dict: Cloud-free days analysis
    """
    if len(dates) != cloud_probability_data.shape[0]:
        raise ValueError("Number of dates must match time dimension")
        
    # Binary clear sky classification
    clear_days = cloud_probability_data < clear_threshold
    
    # Count clear days for each pixel
    cloud_free_count = np.sum(clear_days, axis=0)
    total_days = len(dates)
    cloud_free_fraction = cloud_free_count / total_days
    
    return {
        'cloud_free_days': cloud_free_count,
        'cloud_free_fraction': cloud_free_fraction,
        'total_days': total_days,
        'clear_threshold': clear_threshold,
        'statistics': {
            'min_clear_days': int(np.min(cloud_free_count)),
            'max_clear_days': int(np.max(cloud_free_count)),
            'mean_clear_days': float(np.mean(cloud_free_count)),
            'median_clear_days': float(np.median(cloud_free_count))
        }
    }