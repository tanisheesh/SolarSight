"""Solar irradiance calculation algorithms from satellite data."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime, timedelta
import warnings

# Suppress numpy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class SolarIrradianceCalculator:
    """Calculates solar irradiance from Land Surface Temperature and atmospheric data."""
    
    def __init__(self):
        """Initialize solar irradiance calculator."""
        self.logger = logging.getLogger(__name__)
        
        # Physical constants
        self.STEFAN_BOLTZMANN = 5.67e-8  # W m^-2 K^-4
        self.SOLAR_CONSTANT = 1361.0     # W m^-2
        
        # Empirical coefficients for LST-to-irradiance conversion
        # These are simplified coefficients - in practice, these would be
        # calibrated against ground measurements or more sophisticated models
        self.LST_COEFFICIENTS = {
            'linear': 0.85,      # Linear coefficient
            'offset': -200.0,    # Offset in Kelvin
            'scale': 4.5         # Scaling factor
        }
        
    def calculate_from_lst(
        self,
        lst_data: np.ndarray,
        atmospheric_data: Optional[np.ndarray] = None,
        method: str = 'empirical',
        temporal_weights: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Calculate solar irradiance from Land Surface Temperature data.
        
        Args:
            lst_data: Land Surface Temperature array in Kelvin (time, lat, lon) or (lat, lon)
            atmospheric_data: Optional atmospheric correction data
            method: Calculation method ('empirical', 'physical', 'hybrid')
            temporal_weights: Optional weights for temporal averaging
            
        Returns:
            dict: Dictionary containing irradiance data and metadata
        """
        self.logger.info(f"Calculating solar irradiance using {method} method")
        
        # Validate input data
        if not isinstance(lst_data, np.ndarray):
            raise ValueError("LST data must be a numpy array")
            
        # Handle masked arrays
        if np.ma.is_masked(lst_data):
            valid_mask = ~lst_data.mask
            lst_values = lst_data.data
        else:
            valid_mask = np.isfinite(lst_data)
            lst_values = lst_data
            
        # Check for reasonable LST values (should be in Kelvin, roughly 200-350K)
        valid_lst_mask = (lst_values >= 200) & (lst_values <= 400) & valid_mask
        
        if not np.any(valid_lst_mask):
            raise ValueError("No valid LST data found (expected values in Kelvin: 200-400K)")
            
        self.logger.info(f"Processing LST data with shape {lst_data.shape}")
        self.logger.info(f"Valid pixels: {np.sum(valid_lst_mask)} / {lst_data.size}")
        
        # Calculate irradiance based on method
        if method == 'empirical':
            irradiance = self._empirical_lst_to_irradiance(lst_values, valid_lst_mask)
        elif method == 'physical':
            irradiance = self._physical_lst_to_irradiance(
                lst_values, valid_lst_mask, atmospheric_data
            )
        elif method == 'hybrid':
            irradiance = self._hybrid_lst_to_irradiance(
                lst_values, valid_lst_mask, atmospheric_data
            )
        else:
            raise ValueError(f"Unknown calculation method: {method}")
            
        # Apply atmospheric corrections if available
        if atmospheric_data is not None:
            irradiance = self._apply_atmospheric_correction(irradiance, atmospheric_data)
            
        # Apply temporal weights if provided
        if temporal_weights is not None and len(lst_data.shape) == 3:
            irradiance = self._apply_temporal_weights(irradiance, temporal_weights)
            
        # Create result dictionary
        result = {
            'irradiance': irradiance,
            'valid_mask': valid_lst_mask,
            'metadata': {
                'method': method,
                'input_shape': lst_data.shape,
                'output_shape': irradiance.shape,
                'valid_pixels': int(np.sum(valid_lst_mask)),
                'total_pixels': int(lst_data.size),
                'units': 'W/m²',
                'calculation_time': datetime.now().isoformat()
            }
        }
        
        # Add statistics
        valid_irradiance = irradiance[valid_lst_mask]
        if len(valid_irradiance) > 0:
            result['statistics'] = {
                'min': float(np.min(valid_irradiance)),
                'max': float(np.max(valid_irradiance)),
                'mean': float(np.mean(valid_irradiance)),
                'std': float(np.std(valid_irradiance)),
                'median': float(np.median(valid_irradiance))
            }
        else:
            result['statistics'] = None
            
        self.logger.info(f"Calculated irradiance with range: "
                        f"{result['statistics']['min']:.1f} - {result['statistics']['max']:.1f} W/m²")
        
        return result
        
    def temporal_aggregation(
        self,
        irradiance_data: np.ndarray,
        time_axis: int = 0,
        method: str = 'mean',
        weights: Optional[np.ndarray] = None,
        percentiles: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """
        Perform temporal aggregation of irradiance data.
        
        Args:
            irradiance_data: Multi-temporal irradiance array
            time_axis: Axis representing time dimension
            method: Aggregation method ('mean', 'median', 'max', 'min', 'percentile')
            weights: Optional weights for weighted aggregation
            percentiles: Percentile values for percentile method
            
        Returns:
            dict: Aggregated irradiance data and metadata
        """
        self.logger.info(f"Performing temporal aggregation using {method} method")
        
        if len(irradiance_data.shape) < 2:
            raise ValueError("Irradiance data must have at least 2 dimensions for temporal aggregation")
            
        # Handle masked arrays
        if np.ma.is_masked(irradiance_data):
            data = irradiance_data
        else:
            # Create masked array for consistent handling
            data = np.ma.array(irradiance_data, mask=~np.isfinite(irradiance_data))
            
        # Perform aggregation
        if method == 'mean':
            if weights is not None:
                # Weighted mean
                weights_expanded = np.expand_dims(weights, axis=tuple(i for i in range(len(data.shape)) if i != time_axis))
                aggregated = np.ma.average(data, axis=time_axis, weights=weights_expanded)
            else:
                aggregated = np.ma.mean(data, axis=time_axis)
                
        elif method == 'median':
            aggregated = np.ma.median(data, axis=time_axis)
            
        elif method == 'max':
            aggregated = np.ma.max(data, axis=time_axis)
            
        elif method == 'min':
            aggregated = np.ma.min(data, axis=time_axis)
            
        elif method == 'percentile':
            if percentiles is None:
                percentiles = [25, 50, 75]  # Default quartiles
            aggregated = {}
            for p in percentiles:
                aggregated[f'p{p}'] = np.ma.percentile(data, p, axis=time_axis)
                
        else:
            raise ValueError(f"Unknown aggregation method: {method}")
            
        # Prepare result
        result = {
            'aggregated_data': aggregated,
            'metadata': {
                'method': method,
                'time_axis': time_axis,
                'input_shape': irradiance_data.shape,
                'weights_used': weights is not None,
                'aggregation_time': datetime.now().isoformat()
            }
        }
        
        if method != 'percentile':
            result['metadata']['output_shape'] = aggregated.shape
            
            # Calculate statistics for single aggregated array
            if np.ma.is_masked(aggregated):
                valid_data = aggregated.compressed()
            else:
                valid_data = aggregated[np.isfinite(aggregated)]
                
            if len(valid_data) > 0:
                result['statistics'] = {
                    'min': float(np.min(valid_data)),
                    'max': float(np.max(valid_data)),
                    'mean': float(np.mean(valid_data)),
                    'std': float(np.std(valid_data)),
                    'median': float(np.median(valid_data))
                }
        else:
            # Handle percentile results
            result['percentiles'] = percentiles
            result['statistics'] = {}
            for p in percentiles:
                p_data = aggregated[f'p{p}']
                if np.ma.is_masked(p_data):
                    valid_data = p_data.compressed()
                else:
                    valid_data = p_data[np.isfinite(p_data)]
                    
                if len(valid_data) > 0:
                    result['statistics'][f'p{p}'] = {
                        'min': float(np.min(valid_data)),
                        'max': float(np.max(valid_data)),
                        'mean': float(np.mean(valid_data))
                    }
                    
        self.logger.info(f"Temporal aggregation completed")
        return result
        
    def seasonal_analysis(
        self,
        irradiance_data: np.ndarray,
        dates: List[datetime],
        hemisphere: str = 'northern'
    ) -> Dict[str, Any]:
        """
        Perform seasonal analysis of irradiance data.
        
        Args:
            irradiance_data: Time series irradiance data (time, lat, lon)
            dates: List of datetime objects corresponding to time dimension
            hemisphere: 'northern' or 'southern' for seasonal definitions
            
        Returns:
            dict: Seasonal irradiance statistics and patterns
        """
        self.logger.info(f"Performing seasonal analysis for {hemisphere} hemisphere")
        
        if len(dates) != irradiance_data.shape[0]:
            raise ValueError("Number of dates must match time dimension of irradiance data")
            
        # Define seasons based on hemisphere
        if hemisphere.lower() == 'northern':
            season_months = {
                'spring': [3, 4, 5],
                'summer': [6, 7, 8],
                'autumn': [9, 10, 11],
                'winter': [12, 1, 2]
            }
        else:  # southern hemisphere
            season_months = {
                'spring': [9, 10, 11],
                'summer': [12, 1, 2],
                'autumn': [3, 4, 5],
                'winter': [6, 7, 8]
            }
            
        # Group data by seasons
        seasonal_data = {}
        seasonal_indices = {}
        
        for season, months in season_months.items():
            indices = [i for i, date in enumerate(dates) if date.month in months]
            if indices:
                seasonal_indices[season] = indices
                seasonal_data[season] = irradiance_data[indices]
                
        # Calculate seasonal statistics
        seasonal_stats = {}
        for season, data in seasonal_data.items():
            # Calculate mean for each season
            seasonal_mean = np.ma.mean(data, axis=0)
            
            # Calculate statistics
            if np.ma.is_masked(seasonal_mean):
                valid_data = seasonal_mean.compressed()
            else:
                valid_data = seasonal_mean[np.isfinite(seasonal_mean)]
                
            if len(valid_data) > 0:
                seasonal_stats[season] = {
                    'mean_irradiance': seasonal_mean,
                    'statistics': {
                        'min': float(np.min(valid_data)),
                        'max': float(np.max(valid_data)),
                        'mean': float(np.mean(valid_data)),
                        'std': float(np.std(valid_data)),
                        'median': float(np.median(valid_data))
                    },
                    'data_points': len(seasonal_indices[season])
                }
                
        # Calculate seasonal variability
        if len(seasonal_stats) >= 2:
            seasonal_means = [stats['statistics']['mean'] for stats in seasonal_stats.values()]
            seasonal_variability = {
                'range': max(seasonal_means) - min(seasonal_means),
                'coefficient_of_variation': np.std(seasonal_means) / np.mean(seasonal_means) * 100
            }
        else:
            seasonal_variability = None
            
        result = {
            'seasonal_data': seasonal_data,
            'seasonal_statistics': seasonal_stats,
            'seasonal_variability': seasonal_variability,
            'metadata': {
                'hemisphere': hemisphere,
                'seasons_analyzed': list(seasonal_stats.keys()),
                'total_time_points': len(dates),
                'date_range': (min(dates).isoformat(), max(dates).isoformat())
            }
        }
        
        self.logger.info(f"Seasonal analysis completed for {len(seasonal_stats)} seasons")
        return result
        
    def _empirical_lst_to_irradiance(
        self,
        lst_data: np.ndarray,
        valid_mask: np.ndarray
    ) -> np.ndarray:
        """Convert LST to irradiance using empirical relationship."""
        # Initialize output array
        irradiance = np.full_like(lst_data, np.nan, dtype=np.float32)
        
        # Apply empirical formula where data is valid
        # This is a simplified relationship: Irradiance ≈ a * (LST - offset)^b
        # In practice, this would be calibrated against ground measurements
        
        valid_lst = lst_data[valid_mask]
        
        # Empirical relationship (simplified)
        # Higher LST generally correlates with higher solar irradiance
        normalized_lst = (valid_lst - self.LST_COEFFICIENTS['offset']) / 100.0
        empirical_irradiance = (
            self.LST_COEFFICIENTS['linear'] * normalized_lst * 
            self.LST_COEFFICIENTS['scale'] * 100.0
        )
        
        # Constrain to reasonable irradiance values (0-1500 W/m²)
        empirical_irradiance = np.clip(empirical_irradiance, 0, 1500)
        
        irradiance[valid_mask] = empirical_irradiance
        
        return irradiance
        
    def _physical_lst_to_irradiance(
        self,
        lst_data: np.ndarray,
        valid_mask: np.ndarray,
        atmospheric_data: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Convert LST to irradiance using physical principles."""
        # Initialize output array
        irradiance = np.full_like(lst_data, np.nan, dtype=np.float32)
        
        valid_lst = lst_data[valid_mask]
        
        # Physical approach using Stefan-Boltzmann law and energy balance
        # This is simplified - full implementation would include:
        # - Solar zenith angle calculations
        # - Atmospheric transmittance
        # - Surface albedo
        # - Cloud effects
        
        # Estimate surface energy balance
        # Incoming solar radiation is related to surface temperature through energy balance
        # LST = f(incoming_solar, outgoing_longwave, sensible_heat, latent_heat)
        
        # Simplified physical relationship
        # Assume surface energy balance: Solar_in = σT⁴ + other_fluxes
        outgoing_longwave = self.STEFAN_BOLTZMANN * (valid_lst ** 4)
        
        # Estimate incoming solar as a fraction of outgoing longwave
        # This is highly simplified - real implementation would be much more complex
        physical_irradiance = outgoing_longwave * 0.3  # Rough approximation
        
        # Apply atmospheric correction if available
        if atmospheric_data is not None:
            atm_correction = atmospheric_data[valid_mask] if atmospheric_data.shape == lst_data.shape else 1.0
            physical_irradiance *= atm_correction
            
        # Constrain to reasonable values
        physical_irradiance = np.clip(physical_irradiance, 0, 1500)
        
        irradiance[valid_mask] = physical_irradiance
        
        return irradiance
        
    def _hybrid_lst_to_irradiance(
        self,
        lst_data: np.ndarray,
        valid_mask: np.ndarray,
        atmospheric_data: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Convert LST to irradiance using hybrid empirical-physical approach."""
        # Combine empirical and physical approaches
        empirical = self._empirical_lst_to_irradiance(lst_data, valid_mask)
        physical = self._physical_lst_to_irradiance(lst_data, valid_mask, atmospheric_data)
        
        # Weight the approaches (could be made configurable)
        empirical_weight = 0.7
        physical_weight = 0.3
        
        hybrid = empirical_weight * empirical + physical_weight * physical
        
        return hybrid
        
    def _apply_atmospheric_correction(
        self,
        irradiance: np.ndarray,
        atmospheric_data: np.ndarray
    ) -> np.ndarray:
        """Apply atmospheric correction to irradiance estimates."""
        if atmospheric_data.shape != irradiance.shape:
            self.logger.warning("Atmospheric data shape mismatch - skipping correction")
            return irradiance
            
        # Simple atmospheric correction
        # In practice, this would use atmospheric transmittance, aerosol optical depth, etc.
        corrected = irradiance * atmospheric_data
        
        return corrected
        
    def _apply_temporal_weights(
        self,
        irradiance: np.ndarray,
        weights: np.ndarray
    ) -> np.ndarray:
        """Apply temporal weights to irradiance data."""
        if len(irradiance.shape) != 3:
            self.logger.warning("Temporal weights require 3D data - skipping")
            return irradiance
            
        if len(weights) != irradiance.shape[0]:
            self.logger.warning("Weight array length mismatch - skipping")
            return irradiance
            
        # Apply weights along time axis
        weights_expanded = weights[:, np.newaxis, np.newaxis]
        weighted = irradiance * weights_expanded
        
        return weighted


def create_solar_calculator() -> SolarIrradianceCalculator:
    """
    Convenience function to create a solar irradiance calculator.
    
    Returns:
        SolarIrradianceCalculator: Initialized calculator
    """
    return SolarIrradianceCalculator()


def calculate_monthly_averages(
    irradiance_data: np.ndarray,
    dates: List[datetime]
) -> Dict[str, Any]:
    """
    Calculate monthly average irradiance from time series data.
    
    Args:
        irradiance_data: Time series irradiance data (time, lat, lon)
        dates: List of datetime objects corresponding to time dimension
        
    Returns:
        dict: Monthly average irradiance data and statistics
    """
    if len(dates) != irradiance_data.shape[0]:
        raise ValueError("Number of dates must match time dimension")
        
    # Group by month
    monthly_data = {}
    monthly_indices = {}
    
    for i, date in enumerate(dates):
        month_key = f"{date.year}-{date.month:02d}"
        if month_key not in monthly_indices:
            monthly_indices[month_key] = []
        monthly_indices[month_key].append(i)
        
    # Calculate monthly averages
    monthly_averages = {}
    for month, indices in monthly_indices.items():
        month_data = irradiance_data[indices]
        monthly_avg = np.ma.mean(month_data, axis=0)
        monthly_averages[month] = monthly_avg
        
    return {
        'monthly_averages': monthly_averages,
        'months': sorted(monthly_averages.keys()),
        'metadata': {
            'total_months': len(monthly_averages),
            'date_range': (min(dates).isoformat(), max(dates).isoformat())
        }
    }


def calculate_seasonal_averages(
    irradiance_data: np.ndarray,
    dates: List[datetime],
    hemisphere: str = 'northern'
) -> Dict[str, Any]:
    """
    Calculate seasonal average irradiance from time series data.
    
    Args:
        irradiance_data: Time series irradiance data (time, lat, lon)
        dates: List of datetime objects corresponding to time dimension
        hemisphere: 'northern' or 'southern' for seasonal definitions
        
    Returns:
        dict: Seasonal average irradiance data and statistics
    """
    calculator = SolarIrradianceCalculator()
    return calculator.seasonal_analysis(irradiance_data, dates, hemisphere)