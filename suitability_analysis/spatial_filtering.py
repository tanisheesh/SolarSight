"""Spatial filtering and constraints for suitability analysis."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime
from scipy import ndimage
from scipy.ndimage import gaussian_filter, median_filter, uniform_filter
import warnings

# Suppress numpy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class SpatialFilter:
    """Applies spatial filtering and constraints to suitability data."""
    
    def __init__(
        self,
        min_data_threshold: float = 0.5,
        noise_reduction_method: str = 'gaussian',
        smoothing_sigma: float = 1.0
    ):
        """
        Initialize spatial filter.
        
        Args:
            min_data_threshold: Minimum fraction of valid data required
            noise_reduction_method: Method for noise reduction ('gaussian', 'median', 'uniform')
            smoothing_sigma: Standard deviation for Gaussian smoothing
        """
        self.logger = logging.getLogger(__name__)
        
        self.min_data_threshold = min_data_threshold
        self.noise_reduction_method = noise_reduction_method
        self.smoothing_sigma = smoothing_sigma
        
        # Validate parameters
        if not 0.0 <= min_data_threshold <= 1.0:
            raise ValueError("min_data_threshold must be between 0 and 1")
            
        if smoothing_sigma <= 0:
            raise ValueError("smoothing_sigma must be positive")
            
        # Available filtering methods
        self.available_methods = ['gaussian', 'median', 'uniform', 'bilateral']
        
        if noise_reduction_method not in self.available_methods:
            raise ValueError(f"noise_reduction_method must be one of {self.available_methods}")
            
    def apply_data_sufficiency_filter(
        self,
        suitability_scores: np.ndarray,
        data_coverage_mask: Optional[np.ndarray] = None,
        window_size: int = 5
    ) -> Dict[str, Any]:
        """
        Filter areas with insufficient data coverage.
        
        Args:
            suitability_scores: Array of suitability scores
            data_coverage_mask: Boolean mask indicating data availability
            window_size: Size of local analysis window
            
        Returns:
            dict: Filtered suitability data and metadata
        """
        self.logger.info(f"Applying data sufficiency filter with threshold {self.min_data_threshold}")
        
        # Create data coverage mask if not provided
        if data_coverage_mask is None:
            data_coverage_mask = np.isfinite(suitability_scores)
            
        # Validate inputs
        if data_coverage_mask.shape != suitability_scores.shape:
            raise ValueError("Data coverage mask must have same shape as suitability scores")
            
        # Calculate local data coverage using sliding window
        local_coverage = self._calculate_local_coverage(
            data_coverage_mask, window_size
        )
        
        # Create sufficiency mask
        sufficiency_mask = local_coverage >= self.min_data_threshold
        
        # Apply filter to suitability scores
        filtered_scores = suitability_scores.copy()
        filtered_scores[~sufficiency_mask] = np.nan
        
        # Calculate filtering statistics
        filter_stats = self._calculate_filter_statistics(
            suitability_scores, filtered_scores, sufficiency_mask
        )
        
        result = {
            'filtered_scores': filtered_scores,
            'sufficiency_mask': sufficiency_mask,
            'local_coverage': local_coverage,
            'filter_statistics': filter_stats,
            'metadata': {
                'min_data_threshold': self.min_data_threshold,
                'window_size': window_size,
                'input_shape': suitability_scores.shape,
                'filtering_time': datetime.now().isoformat()
            }
        }
        
        self.logger.info(f"Data sufficiency filtering completed. "
                        f"Retained {filter_stats['retained_pixels']} / "
                        f"{filter_stats['total_pixels']} pixels "
                        f"({filter_stats['retention_rate']:.1f}%)")
        
        return result
        
    def apply_noise_reduction(
        self,
        suitability_scores: np.ndarray,
        method: Optional[str] = None,
        **filter_params
    ) -> Dict[str, Any]:
        """
        Apply noise reduction to suitability scores.
        
        Args:
            suitability_scores: Array of suitability scores
            method: Filtering method (if None, uses instance default)
            **filter_params: Additional parameters for filtering methods
            
        Returns:
            dict: Noise-reduced suitability data and metadata
        """
        method = method or self.noise_reduction_method
        
        self.logger.info(f"Applying {method} noise reduction")
        
        # Validate input
        if not isinstance(suitability_scores, np.ndarray):
            raise ValueError("Suitability scores must be a numpy array")
            
        # Handle masked arrays and NaN values
        valid_mask = np.isfinite(suitability_scores)
        
        if not np.any(valid_mask):
            self.logger.warning("No valid data for noise reduction")
            return {
                'filtered_scores': suitability_scores.copy(),
                'valid_mask': valid_mask,
                'metadata': {'method': method, 'no_valid_data': True}
            }
            
        # Apply noise reduction based on method
        if method == 'gaussian':
            filtered_scores = self._apply_gaussian_filter(
                suitability_scores, valid_mask, **filter_params
            )
        elif method == 'median':
            filtered_scores = self._apply_median_filter(
                suitability_scores, valid_mask, **filter_params
            )
        elif method == 'uniform':
            filtered_scores = self._apply_uniform_filter(
                suitability_scores, valid_mask, **filter_params
            )
        elif method == 'bilateral':
            filtered_scores = self._apply_bilateral_filter(
                suitability_scores, valid_mask, **filter_params
            )
        else:
            raise ValueError(f"Unknown filtering method: {method}")
            
        # Calculate noise reduction statistics
        noise_stats = self._calculate_noise_reduction_stats(
            suitability_scores, filtered_scores, valid_mask
        )
        
        result = {
            'filtered_scores': filtered_scores,
            'valid_mask': valid_mask,
            'noise_reduction_statistics': noise_stats,
            'metadata': {
                'method': method,
                'filter_parameters': filter_params,
                'input_shape': suitability_scores.shape,
                'filtering_time': datetime.now().isoformat()
            }
        }
        
        self.logger.info(f"Noise reduction completed. "
                        f"RMSE change: {noise_stats['rmse_change']:.6f}")
        
        return result
        
    def apply_spatial_constraints(
        self,
        suitability_scores: np.ndarray,
        constraint_masks: Dict[str, np.ndarray],
        constraint_weights: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Apply spatial constraints (e.g., slope, land use, protected areas).
        
        Args:
            suitability_scores: Array of suitability scores
            constraint_masks: Dictionary of constraint masks (True = suitable)
            constraint_weights: Optional weights for different constraints
            
        Returns:
            dict: Constrained suitability data and metadata
        """
        self.logger.info(f"Applying {len(constraint_masks)} spatial constraints")
        
        # Validate inputs
        for constraint_name, mask in constraint_masks.items():
            if mask.shape != suitability_scores.shape:
                raise ValueError(f"Constraint mask '{constraint_name}' has wrong shape")
            if not isinstance(mask, np.ndarray) or mask.dtype != bool:
                raise ValueError(f"Constraint mask '{constraint_name}' must be boolean array")
                
        # Set default weights if not provided
        if constraint_weights is None:
            constraint_weights = {name: 1.0 for name in constraint_masks.keys()}
            
        # Validate constraint weights
        for constraint_name in constraint_masks.keys():
            if constraint_name not in constraint_weights:
                constraint_weights[constraint_name] = 1.0
                
        # Apply constraints
        constrained_scores = suitability_scores.copy()
        combined_constraint_mask = np.ones_like(suitability_scores, dtype=bool)
        
        constraint_impacts = {}
        
        for constraint_name, mask in constraint_masks.items():
            weight = constraint_weights[constraint_name]
            
            # Calculate impact of this constraint
            pixels_affected = np.sum(~mask & np.isfinite(suitability_scores))
            total_valid_pixels = np.sum(np.isfinite(suitability_scores))
            
            constraint_impacts[constraint_name] = {
                'pixels_affected': int(pixels_affected),
                'percentage_affected': float(pixels_affected / max(total_valid_pixels, 1) * 100),
                'weight': float(weight)
            }
            
            # Apply constraint with weight
            if weight > 0:
                # Reduce suitability in constrained areas
                constraint_factor = np.ones_like(suitability_scores)
                constraint_factor[~mask] = 1.0 - weight
                constrained_scores *= constraint_factor
                
                # Update combined mask
                if weight >= 1.0:
                    # Hard constraint - completely exclude areas
                    combined_constraint_mask &= mask
                    
        # Set completely constrained areas to NaN
        constrained_scores[~combined_constraint_mask] = np.nan
        
        # Calculate constraint statistics
        constraint_stats = self._calculate_constraint_statistics(
            suitability_scores, constrained_scores, combined_constraint_mask
        )
        
        result = {
            'constrained_scores': constrained_scores,
            'combined_constraint_mask': combined_constraint_mask,
            'constraint_impacts': constraint_impacts,
            'constraint_statistics': constraint_stats,
            'metadata': {
                'constraints_applied': list(constraint_masks.keys()),
                'constraint_weights': constraint_weights,
                'input_shape': suitability_scores.shape,
                'constraint_time': datetime.now().isoformat()
            }
        }
        
        self.logger.info(f"Spatial constraints applied. "
                        f"Retained {constraint_stats['retained_pixels']} / "
                        f"{constraint_stats['total_valid_pixels']} valid pixels")
        
        return result
        
    def apply_morphological_operations(
        self,
        suitability_scores: np.ndarray,
        operations: List[Dict[str, Any]],
        threshold: float = 0.5
    ) -> Dict[str, Any]:
        """
        Apply morphological operations to clean up suitability maps.
        
        Args:
            suitability_scores: Array of suitability scores
            operations: List of morphological operations to apply
            threshold: Threshold for binarization before morphological operations
            
        Returns:
            dict: Processed suitability data and metadata
        """
        self.logger.info(f"Applying {len(operations)} morphological operations")
        
        # Binarize scores for morphological operations
        binary_map = suitability_scores > threshold
        valid_mask = np.isfinite(suitability_scores)
        binary_map = binary_map & valid_mask
        
        processed_map = binary_map.copy()
        operation_results = []
        
        for i, operation in enumerate(operations):
            op_type = operation.get('type', 'opening')
            structure_size = operation.get('size', 3)
            iterations = operation.get('iterations', 1)
            
            # Create structuring element
            structure = ndimage.generate_binary_structure(2, 1)
            if structure_size > 3:
                structure = ndimage.iterate_structure(structure, structure_size // 2)
                
            # Apply morphological operation
            if op_type == 'opening':
                processed_map = ndimage.binary_opening(
                    processed_map, structure=structure, iterations=iterations
                )
            elif op_type == 'closing':
                processed_map = ndimage.binary_closing(
                    processed_map, structure=structure, iterations=iterations
                )
            elif op_type == 'erosion':
                processed_map = ndimage.binary_erosion(
                    processed_map, structure=structure, iterations=iterations
                )
            elif op_type == 'dilation':
                processed_map = ndimage.binary_dilation(
                    processed_map, structure=structure, iterations=iterations
                )
            else:
                self.logger.warning(f"Unknown morphological operation: {op_type}")
                continue
                
            # Record operation result
            pixels_changed = np.sum(processed_map != binary_map)
            operation_results.append({
                'operation': op_type,
                'size': structure_size,
                'iterations': iterations,
                'pixels_changed': int(pixels_changed)
            })
            
        # Convert back to suitability scores
        processed_scores = suitability_scores.copy()
        processed_scores[~processed_map & valid_mask] = 0.0
        
        result = {
            'processed_scores': processed_scores,
            'processed_binary_map': processed_map,
            'operation_results': operation_results,
            'metadata': {
                'threshold': threshold,
                'operations_applied': len(operations),
                'input_shape': suitability_scores.shape
            }
        }
        
        return result
        
    def _calculate_local_coverage(
        self,
        data_mask: np.ndarray,
        window_size: int
    ) -> np.ndarray:
        """Calculate local data coverage using sliding window."""
        # Create kernel for local analysis
        kernel = np.ones((window_size, window_size))
        kernel_size = window_size * window_size
        
        # Calculate local data count
        local_data_count = ndimage.convolve(
            data_mask.astype(float), kernel, mode='constant', cval=0.0
        )
        
        # Calculate coverage fraction
        local_coverage = local_data_count / kernel_size
        
        return local_coverage
        
    def _apply_gaussian_filter(
        self,
        scores: np.ndarray,
        valid_mask: np.ndarray,
        sigma: Optional[float] = None,
        **kwargs
    ) -> np.ndarray:
        """Apply Gaussian smoothing filter."""
        sigma = sigma or self.smoothing_sigma
        
        # Handle NaN values by setting them to 0 and tracking valid pixels
        filtered_scores = scores.copy()
        filtered_scores[~valid_mask] = 0.0
        
        # Apply Gaussian filter
        smoothed = gaussian_filter(filtered_scores, sigma=sigma, **kwargs)
        
        # Apply Gaussian filter to mask to normalize
        mask_smoothed = gaussian_filter(valid_mask.astype(float), sigma=sigma, **kwargs)
        
        # Normalize by local valid pixel density
        with np.errstate(divide='ignore', invalid='ignore'):
            normalized = smoothed / mask_smoothed
            normalized[mask_smoothed < 0.1] = np.nan  # Avoid division by very small numbers
            
        # Restore original NaN locations
        normalized[~valid_mask] = np.nan
        
        return normalized
        
    def _apply_median_filter(
        self,
        scores: np.ndarray,
        valid_mask: np.ndarray,
        size: int = 3,
        **kwargs
    ) -> np.ndarray:
        """Apply median filter."""
        # Median filter handles NaN values poorly, so we need special handling
        filtered_scores = scores.copy()
        
        # Apply median filter only to valid regions
        for i in range(scores.shape[0]):
            for j in range(scores.shape[1]):
                if valid_mask[i, j]:
                    # Extract local window
                    half_size = size // 2
                    i_start = max(0, i - half_size)
                    i_end = min(scores.shape[0], i + half_size + 1)
                    j_start = max(0, j - half_size)
                    j_end = min(scores.shape[1], j + half_size + 1)
                    
                    window = scores[i_start:i_end, j_start:j_end]
                    window_mask = valid_mask[i_start:i_end, j_start:j_end]
                    
                    valid_values = window[window_mask]
                    if len(valid_values) > 0:
                        filtered_scores[i, j] = np.median(valid_values)
                        
        return filtered_scores
        
    def _apply_uniform_filter(
        self,
        scores: np.ndarray,
        valid_mask: np.ndarray,
        size: int = 3,
        **kwargs
    ) -> np.ndarray:
        """Apply uniform (box) filter."""
        # Similar to Gaussian but with uniform kernel
        filtered_scores = scores.copy()
        filtered_scores[~valid_mask] = 0.0
        
        # Apply uniform filter
        smoothed = uniform_filter(filtered_scores, size=size, **kwargs)
        
        # Apply uniform filter to mask for normalization
        mask_smoothed = uniform_filter(valid_mask.astype(float), size=size, **kwargs)
        
        # Normalize
        with np.errstate(divide='ignore', invalid='ignore'):
            normalized = smoothed / mask_smoothed
            normalized[mask_smoothed < 0.1] = np.nan
            
        normalized[~valid_mask] = np.nan
        
        return normalized
        
    def _apply_bilateral_filter(
        self,
        scores: np.ndarray,
        valid_mask: np.ndarray,
        sigma_spatial: float = 1.0,
        sigma_intensity: float = 0.1,
        **kwargs
    ) -> np.ndarray:
        """Apply bilateral filter (edge-preserving smoothing)."""
        # Simplified bilateral filter implementation
        # In practice, you might want to use a more sophisticated implementation
        
        filtered_scores = scores.copy()
        rows, cols = scores.shape
        
        # Define spatial kernel
        kernel_size = int(3 * sigma_spatial)
        if kernel_size % 2 == 0:
            kernel_size += 1
            
        half_kernel = kernel_size // 2
        
        for i in range(half_kernel, rows - half_kernel):
            for j in range(half_kernel, cols - half_kernel):
                if not valid_mask[i, j]:
                    continue
                    
                center_value = scores[i, j]
                weighted_sum = 0.0
                weight_sum = 0.0
                
                # Process neighborhood
                for di in range(-half_kernel, half_kernel + 1):
                    for dj in range(-half_kernel, half_kernel + 1):
                        ni, nj = i + di, j + dj
                        
                        if not valid_mask[ni, nj]:
                            continue
                            
                        neighbor_value = scores[ni, nj]
                        
                        # Spatial weight
                        spatial_dist = np.sqrt(di*di + dj*dj)
                        spatial_weight = np.exp(-(spatial_dist**2) / (2 * sigma_spatial**2))
                        
                        # Intensity weight
                        intensity_dist = abs(neighbor_value - center_value)
                        intensity_weight = np.exp(-(intensity_dist**2) / (2 * sigma_intensity**2))
                        
                        # Combined weight
                        weight = spatial_weight * intensity_weight
                        
                        weighted_sum += weight * neighbor_value
                        weight_sum += weight
                        
                if weight_sum > 0:
                    filtered_scores[i, j] = weighted_sum / weight_sum
                    
        return filtered_scores
        
    def _calculate_filter_statistics(
        self,
        original_scores: np.ndarray,
        filtered_scores: np.ndarray,
        retention_mask: np.ndarray
    ) -> Dict[str, Any]:
        """Calculate statistics for data sufficiency filtering."""
        total_pixels = original_scores.size
        original_valid = np.sum(np.isfinite(original_scores))
        retained_pixels = np.sum(retention_mask & np.isfinite(original_scores))
        
        stats = {
            'total_pixels': int(total_pixels),
            'original_valid_pixels': int(original_valid),
            'retained_pixels': int(retained_pixels),
            'filtered_pixels': int(original_valid - retained_pixels),
            'retention_rate': float(retained_pixels / max(original_valid, 1) * 100)
        }
        
        return stats
        
    def _calculate_noise_reduction_stats(
        self,
        original_scores: np.ndarray,
        filtered_scores: np.ndarray,
        valid_mask: np.ndarray
    ) -> Dict[str, Any]:
        """Calculate noise reduction statistics."""
        valid_original = original_scores[valid_mask]
        valid_filtered = filtered_scores[valid_mask]
        
        if len(valid_original) == 0:
            return {'no_valid_data': True}
            
        # Calculate differences
        differences = valid_filtered - valid_original
        
        stats = {
            'mean_change': float(np.mean(differences)),
            'std_change': float(np.std(differences)),
            'max_change': float(np.max(np.abs(differences))),
            'rmse_change': float(np.sqrt(np.mean(differences**2))),
            'correlation': float(np.corrcoef(valid_original, valid_filtered)[0, 1])
        }
        
        return stats
        
    def _calculate_constraint_statistics(
        self,
        original_scores: np.ndarray,
        constrained_scores: np.ndarray,
        constraint_mask: np.ndarray
    ) -> Dict[str, Any]:
        """Calculate constraint application statistics."""
        total_valid_pixels = np.sum(np.isfinite(original_scores))
        retained_pixels = np.sum(constraint_mask & np.isfinite(original_scores))
        
        # Calculate score changes
        valid_both = np.isfinite(original_scores) & np.isfinite(constrained_scores)
        if np.any(valid_both):
            score_changes = constrained_scores[valid_both] - original_scores[valid_both]
            mean_score_change = float(np.mean(score_changes))
            max_score_reduction = float(np.max(-score_changes))
        else:
            mean_score_change = 0.0
            max_score_reduction = 0.0
            
        stats = {
            'total_valid_pixels': int(total_valid_pixels),
            'retained_pixels': int(retained_pixels),
            'constrained_pixels': int(total_valid_pixels - retained_pixels),
            'retention_rate': float(retained_pixels / max(total_valid_pixels, 1) * 100),
            'mean_score_change': mean_score_change,
            'max_score_reduction': max_score_reduction
        }
        
        return stats


def create_spatial_filter(
    min_data_threshold: float = 0.5,
    noise_reduction_method: str = 'gaussian',
    smoothing_sigma: float = 1.0
) -> SpatialFilter:
    """
    Convenience function to create a spatial filter.
    
    Args:
        min_data_threshold: Minimum fraction of valid data required
        noise_reduction_method: Method for noise reduction
        smoothing_sigma: Standard deviation for Gaussian smoothing
        
    Returns:
        SpatialFilter: Initialized spatial filter
    """
    return SpatialFilter(
        min_data_threshold=min_data_threshold,
        noise_reduction_method=noise_reduction_method,
        smoothing_sigma=smoothing_sigma
    )


def apply_simple_spatial_filter(
    suitability_scores: np.ndarray,
    min_data_coverage: float = 0.5,
    apply_smoothing: bool = True,
    smoothing_sigma: float = 1.0
) -> Dict[str, Any]:
    """
    Simple convenience function for basic spatial filtering.
    
    Args:
        suitability_scores: Array of suitability scores
        min_data_coverage: Minimum data coverage threshold
        apply_smoothing: Whether to apply Gaussian smoothing
        smoothing_sigma: Standard deviation for smoothing
        
    Returns:
        dict: Filtered suitability data
    """
    spatial_filter = SpatialFilter(
        min_data_threshold=min_data_coverage,
        noise_reduction_method='gaussian',
        smoothing_sigma=smoothing_sigma
    )
    
    # Apply data sufficiency filter
    result = spatial_filter.apply_data_sufficiency_filter(suitability_scores)
    filtered_scores = result['filtered_scores']
    
    # Apply smoothing if requested
    if apply_smoothing:
        smoothing_result = spatial_filter.apply_noise_reduction(filtered_scores)
        filtered_scores = smoothing_result['filtered_scores']
        result['smoothing_statistics'] = smoothing_result['noise_reduction_statistics']
        
    result['final_filtered_scores'] = filtered_scores
    
    return result