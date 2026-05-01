"""Weighted scoring algorithm for solar installation suitability assessment."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime
import warnings

# Suppress numpy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class SuitabilityScorer:
    """Calculates suitability scores using weighted combination of solar metrics."""
    
    def __init__(self, default_weights: Optional[Dict[str, float]] = None):
        """
        Initialize suitability scorer.
        
        Args:
            default_weights: Default weights for scoring metrics
        """
        self.logger = logging.getLogger(__name__)
        
        # Default weights for different metrics
        self.default_weights = default_weights or {
            'solar_irradiance': 0.6,    # Primary factor - solar energy potential
            'cloud_frequency': 0.4      # Secondary factor - cloud obstruction
        }
        
        # Validate default weights
        self._validate_weights(self.default_weights)
        
        # Normalization parameters for different metrics
        self.normalization_params = {
            'solar_irradiance': {
                'min_value': 0.0,      # W/m²
                'max_value': 1500.0,   # W/m²
                'method': 'minmax'
            },
            'cloud_frequency': {
                'min_value': 0.0,      # Fraction (0-1)
                'max_value': 1.0,      # Fraction (0-1)
                'method': 'minmax',
                'invert': True         # Lower cloud frequency = higher suitability
            }
        }
        
    def calculate_suitability_scores(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray,
        weights: Optional[Dict[str, float]] = None,
        additional_metrics: Optional[Dict[str, np.ndarray]] = None,
        normalization_method: str = 'minmax'
    ) -> Dict[str, Any]:
        """
        Calculate suitability scores using weighted combination of metrics.
        
        Args:
            solar_irradiance: Solar irradiance array (W/m²)
            cloud_frequency: Cloud cover frequency array (0-1)
            weights: Custom weights for metrics (if None, uses default)
            additional_metrics: Optional additional metrics to include
            normalization_method: Method for normalizing metrics ('minmax', 'zscore', 'robust')
            
        Returns:
            dict: Dictionary containing suitability scores and metadata
        """
        self.logger.info("Calculating suitability scores using weighted combination")
        
        # Use provided weights or defaults
        scoring_weights = weights or self.default_weights.copy()
        
        # Validate inputs
        self._validate_input_arrays(solar_irradiance, cloud_frequency)
        
        # Handle additional metrics
        if additional_metrics:
            for metric_name, metric_data in additional_metrics.items():
                if metric_name not in scoring_weights:
                    self.logger.warning(f"No weight specified for metric '{metric_name}', skipping")
                    continue
                self._validate_additional_metric(metric_data, solar_irradiance.shape)
                
        # Validate and normalize weights
        all_weights = self._prepare_weights(scoring_weights, additional_metrics)
        
        # Normalize input metrics
        normalized_metrics = self._normalize_metrics(
            solar_irradiance, cloud_frequency, additional_metrics, normalization_method
        )
        
        # Calculate weighted scores
        suitability_scores = self._calculate_weighted_scores(normalized_metrics, all_weights)
        
        # Validate score range
        suitability_scores = self._validate_score_range(suitability_scores)
        
        # Calculate score statistics
        score_stats = self._calculate_score_statistics(suitability_scores)
        
        # Create result dictionary
        result = {
            'suitability_scores': suitability_scores,
            'normalized_metrics': normalized_metrics,
            'weights_used': all_weights,
            'score_statistics': score_stats,
            'metadata': {
                'normalization_method': normalization_method,
                'input_shape': solar_irradiance.shape,
                'output_shape': suitability_scores.shape,
                'metrics_included': list(all_weights.keys()),
                'calculation_time': datetime.now().isoformat()
            }
        }
        
        self.logger.info(f"Suitability scores calculated with range: "
                        f"{score_stats['min']:.3f} - {score_stats['max']:.3f}")
        
        return result
        
    def batch_scoring(
        self,
        metric_datasets: List[Dict[str, np.ndarray]],
        weight_configurations: List[Dict[str, float]],
        normalization_method: str = 'minmax'
    ) -> Dict[str, Any]:
        """
        Perform batch scoring with multiple weight configurations.
        
        Args:
            metric_datasets: List of metric dictionaries
            weight_configurations: List of weight configurations to test
            normalization_method: Normalization method to use
            
        Returns:
            dict: Batch scoring results with comparison statistics
        """
        self.logger.info(f"Performing batch scoring with {len(weight_configurations)} configurations")
        
        batch_results = {}
        comparison_stats = {}
        
        for i, weights in enumerate(weight_configurations):
            config_name = f"config_{i+1}"
            
            # Calculate scores for each dataset with current weights
            config_results = []
            
            for j, metrics in enumerate(metric_datasets):
                dataset_name = f"dataset_{j+1}"
                
                # Extract required metrics
                solar_irradiance = metrics.get('solar_irradiance')
                cloud_frequency = metrics.get('cloud_frequency')
                additional_metrics = {k: v for k, v in metrics.items() 
                                    if k not in ['solar_irradiance', 'cloud_frequency']}
                
                if solar_irradiance is None or cloud_frequency is None:
                    self.logger.warning(f"Missing required metrics in {dataset_name}")
                    continue
                    
                # Calculate scores
                result = self.calculate_suitability_scores(
                    solar_irradiance, cloud_frequency, weights,
                    additional_metrics if additional_metrics else None,
                    normalization_method
                )
                
                config_results.append({
                    'dataset_name': dataset_name,
                    'scores': result['suitability_scores'],
                    'statistics': result['score_statistics']
                })
                
            batch_results[config_name] = {
                'weights': weights,
                'results': config_results
            }
            
        # Calculate comparison statistics
        if len(batch_results) > 1:
            comparison_stats = self._calculate_batch_comparison_stats(batch_results)
            
        return {
            'batch_results': batch_results,
            'comparison_statistics': comparison_stats,
            'metadata': {
                'num_configurations': len(weight_configurations),
                'num_datasets': len(metric_datasets),
                'normalization_method': normalization_method
            }
        }
        
    def sensitivity_analysis(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray,
        base_weights: Optional[Dict[str, float]] = None,
        weight_variations: float = 0.2,
        num_samples: int = 10
    ) -> Dict[str, Any]:
        """
        Perform sensitivity analysis by varying weights.
        
        Args:
            solar_irradiance: Solar irradiance array
            cloud_frequency: Cloud frequency array
            base_weights: Base weights for sensitivity analysis
            weight_variations: Maximum variation in weights (±)
            num_samples: Number of weight samples to test
            
        Returns:
            dict: Sensitivity analysis results
        """
        self.logger.info(f"Performing sensitivity analysis with {num_samples} samples")
        
        base_weights = base_weights or self.default_weights.copy()
        
        # Generate weight variations
        weight_samples = self._generate_weight_variations(
            base_weights, weight_variations, num_samples
        )
        
        # Calculate scores for each weight sample
        sensitivity_results = []
        
        for i, weights in enumerate(weight_samples):
            result = self.calculate_suitability_scores(
                solar_irradiance, cloud_frequency, weights
            )
            
            sensitivity_results.append({
                'sample_id': i,
                'weights': weights,
                'scores': result['suitability_scores'],
                'statistics': result['score_statistics']
            })
            
        # Calculate sensitivity metrics
        sensitivity_metrics = self._calculate_sensitivity_metrics(sensitivity_results)
        
        return {
            'sensitivity_results': sensitivity_results,
            'sensitivity_metrics': sensitivity_metrics,
            'base_weights': base_weights,
            'weight_variation': weight_variations,
            'num_samples': num_samples
        }
        
    def _validate_weights(self, weights: Dict[str, float]) -> None:
        """Validate weight dictionary."""
        if not isinstance(weights, dict):
            raise ValueError("Weights must be a dictionary")
            
        if not weights:
            raise ValueError("Weights dictionary cannot be empty")
            
        # Check for negative weights
        for metric, weight in weights.items():
            if not isinstance(weight, (int, float)):
                raise ValueError(f"Weight for '{metric}' must be numeric")
            if weight < 0:
                raise ValueError(f"Weight for '{metric}' cannot be negative")
                
        # Check if weights sum to 1.0 (with tolerance)
        weight_sum = sum(weights.values())
        if abs(weight_sum - 1.0) > 1e-6:
            self.logger.warning(f"Weights sum to {weight_sum:.6f}, not 1.0. "
                              f"Weights will be normalized.")
            
    def _validate_input_arrays(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray
    ) -> None:
        """Validate input arrays."""
        if not isinstance(solar_irradiance, np.ndarray):
            raise ValueError("Solar irradiance must be a numpy array")
            
        if not isinstance(cloud_frequency, np.ndarray):
            raise ValueError("Cloud frequency must be a numpy array")
            
        if solar_irradiance.shape != cloud_frequency.shape:
            raise ValueError("Solar irradiance and cloud frequency arrays must have same shape")
            
        # Check for reasonable value ranges
        if np.any(solar_irradiance < 0) or np.any(solar_irradiance > 2000):
            self.logger.warning("Solar irradiance values outside expected range (0-2000 W/m²)")
            
        if np.any(cloud_frequency < 0) or np.any(cloud_frequency > 1):
            self.logger.warning("Cloud frequency values outside expected range (0-1)")
            
    def _validate_additional_metric(
        self,
        metric_data: np.ndarray,
        expected_shape: Tuple[int, ...]
    ) -> None:
        """Validate additional metric data."""
        if not isinstance(metric_data, np.ndarray):
            raise ValueError("Additional metric data must be a numpy array")
            
        if metric_data.shape != expected_shape:
            raise ValueError(f"Additional metric shape {metric_data.shape} "
                           f"doesn't match expected shape {expected_shape}")
            
    def _prepare_weights(
        self,
        weights: Dict[str, float],
        additional_metrics: Optional[Dict[str, np.ndarray]] = None
    ) -> Dict[str, float]:
        """Prepare and normalize weights."""
        all_weights = weights.copy()
        
        # Add weights for additional metrics if not present
        if additional_metrics:
            for metric_name in additional_metrics.keys():
                if metric_name not in all_weights:
                    self.logger.warning(f"No weight specified for '{metric_name}', using 0.0")
                    all_weights[metric_name] = 0.0
                    
        # Normalize weights to sum to 1.0
        weight_sum = sum(all_weights.values())
        if weight_sum > 0:
            all_weights = {k: v / weight_sum for k, v in all_weights.items()}
        else:
            raise ValueError("All weights are zero")
            
        return all_weights
        
    def _normalize_metrics(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray,
        additional_metrics: Optional[Dict[str, np.ndarray]] = None,
        method: str = 'minmax'
    ) -> Dict[str, np.ndarray]:
        """Normalize all metrics to [0, 1] range."""
        normalized = {}
        
        # Normalize solar irradiance
        normalized['solar_irradiance'] = self._normalize_single_metric(
            solar_irradiance, 'solar_irradiance', method
        )
        
        # Normalize cloud frequency (invert since lower is better)
        normalized['cloud_frequency'] = self._normalize_single_metric(
            cloud_frequency, 'cloud_frequency', method
        )
        
        # Normalize additional metrics
        if additional_metrics:
            for metric_name, metric_data in additional_metrics.items():
                normalized[metric_name] = self._normalize_single_metric(
                    metric_data, metric_name, method
                )
                
        return normalized
        
    def _normalize_single_metric(
        self,
        data: np.ndarray,
        metric_name: str,
        method: str
    ) -> np.ndarray:
        """Normalize a single metric array."""
        # Handle masked arrays
        if np.ma.is_masked(data):
            valid_mask = ~data.mask
            values = data.data
        else:
            valid_mask = np.isfinite(data)
            values = data
            
        normalized = np.full_like(values, np.nan, dtype=np.float32)
        
        if not np.any(valid_mask):
            self.logger.warning(f"No valid data for metric '{metric_name}'")
            return normalized
            
        valid_values = values[valid_mask]
        
        if method == 'minmax':
            # Get normalization parameters
            if metric_name in self.normalization_params:
                params = self.normalization_params[metric_name]
                min_val = params.get('min_value', np.min(valid_values))
                max_val = params.get('max_value', np.max(valid_values))
                invert = params.get('invert', False)
            else:
                min_val = np.min(valid_values)
                max_val = np.max(valid_values)
                invert = False
                
            # Avoid division by zero
            if max_val == min_val:
                normalized_values = np.ones_like(valid_values) * 0.5
            else:
                normalized_values = (valid_values - min_val) / (max_val - min_val)
                
            # Invert if specified (for metrics where lower is better)
            if invert:
                normalized_values = 1.0 - normalized_values
                
        elif method == 'zscore':
            # Z-score normalization followed by sigmoid
            mean_val = np.mean(valid_values)
            std_val = np.std(valid_values)
            
            if std_val == 0:
                normalized_values = np.ones_like(valid_values) * 0.5
            else:
                z_scores = (valid_values - mean_val) / std_val
                # Apply sigmoid to map to [0, 1]
                normalized_values = 1.0 / (1.0 + np.exp(-z_scores))
                
        elif method == 'robust':
            # Robust normalization using percentiles
            p25 = np.percentile(valid_values, 25)
            p75 = np.percentile(valid_values, 75)
            
            if p75 == p25:
                normalized_values = np.ones_like(valid_values) * 0.5
            else:
                normalized_values = np.clip((valid_values - p25) / (p75 - p25), 0, 1)
                
        else:
            raise ValueError(f"Unknown normalization method: {method}")
            
        # Ensure values are in [0, 1] range
        normalized_values = np.clip(normalized_values, 0.0, 1.0)
        normalized[valid_mask] = normalized_values
        
        return normalized
        
    def _calculate_weighted_scores(
        self,
        normalized_metrics: Dict[str, np.ndarray],
        weights: Dict[str, float]
    ) -> np.ndarray:
        """Calculate weighted suitability scores."""
        # Initialize scores array
        first_metric = next(iter(normalized_metrics.values()))
        scores = np.full_like(first_metric, np.nan, dtype=np.float32)
        
        # Create combined valid mask - all metrics must be valid
        combined_valid_mask = np.ones(first_metric.shape, dtype=bool)
        for metric_data in normalized_metrics.values():
            combined_valid_mask &= np.isfinite(metric_data)
        
        # Calculate weighted sum only for pixels where all metrics are valid
        if np.any(combined_valid_mask):
            scores[combined_valid_mask] = 0.0  # Initialize valid pixels to 0
            
            for metric_name, metric_data in normalized_metrics.items():
                if metric_name in weights:
                    weight = weights[metric_name]
                    scores[combined_valid_mask] += weight * metric_data[combined_valid_mask]
                
        return scores
        
    def _validate_score_range(self, scores: np.ndarray) -> np.ndarray:
        """Validate and constrain scores to [0, 1] range."""
        # Only clip finite values to valid range, preserve NaN values
        finite_mask = np.isfinite(scores)
        scores[finite_mask] = np.clip(scores[finite_mask], 0.0, 1.0)
        
        return scores
        
    def _calculate_score_statistics(self, scores: np.ndarray) -> Dict[str, float]:
        """Calculate comprehensive statistics for suitability scores."""
        valid_scores = scores[np.isfinite(scores)]
        
        if len(valid_scores) == 0:
            return {
                'min': 0.0,
                'max': 0.0,
                'mean': 0.0,
                'std': 0.0,
                'median': 0.0,
                'valid_pixels': 0,
                'total_pixels': scores.size
            }
            
        stats = {
            'min': float(np.min(valid_scores)),
            'max': float(np.max(valid_scores)),
            'mean': float(np.mean(valid_scores)),
            'std': float(np.std(valid_scores)),
            'median': float(np.median(valid_scores)),
            'valid_pixels': len(valid_scores),
            'total_pixels': scores.size,
            'percentiles': {
                'p25': float(np.percentile(valid_scores, 25)),
                'p75': float(np.percentile(valid_scores, 75)),
                'p90': float(np.percentile(valid_scores, 90)),
                'p95': float(np.percentile(valid_scores, 95))
            }
        }
        
        return stats
        
    def _generate_weight_variations(
        self,
        base_weights: Dict[str, float],
        variation: float,
        num_samples: int
    ) -> List[Dict[str, float]]:
        """Generate weight variations for sensitivity analysis."""
        np.random.seed(42)  # For reproducible results
        
        weight_samples = []
        metric_names = list(base_weights.keys())
        
        for _ in range(num_samples):
            # Generate random variations
            variations = np.random.uniform(-variation, variation, len(metric_names))
            
            # Apply variations to base weights
            new_weights = {}
            for i, metric in enumerate(metric_names):
                new_weight = base_weights[metric] + variations[i]
                new_weights[metric] = max(0.0, new_weight)  # Ensure non-negative
                
            # Normalize to sum to 1.0
            weight_sum = sum(new_weights.values())
            if weight_sum > 0:
                new_weights = {k: v / weight_sum for k, v in new_weights.items()}
                weight_samples.append(new_weights)
                
        return weight_samples
        
    def _calculate_sensitivity_metrics(
        self,
        sensitivity_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate sensitivity analysis metrics."""
        if len(sensitivity_results) < 2:
            return {}
            
        # Extract score statistics from all samples
        all_means = [result['statistics']['mean'] for result in sensitivity_results]
        all_stds = [result['statistics']['std'] for result in sensitivity_results]
        
        # Calculate sensitivity metrics
        sensitivity_metrics = {
            'score_mean_variability': {
                'min': float(np.min(all_means)),
                'max': float(np.max(all_means)),
                'range': float(np.max(all_means) - np.min(all_means)),
                'std': float(np.std(all_means)),
                'coefficient_of_variation': float(np.std(all_means) / np.mean(all_means) * 100)
            },
            'score_std_variability': {
                'min': float(np.min(all_stds)),
                'max': float(np.max(all_stds)),
                'range': float(np.max(all_stds) - np.min(all_stds)),
                'mean': float(np.mean(all_stds))
            }
        }
        
        return sensitivity_metrics
        
    def _calculate_batch_comparison_stats(
        self,
        batch_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate comparison statistics for batch scoring."""
        comparison_stats = {}
        
        # Extract mean scores from all configurations
        config_means = {}
        for config_name, config_data in batch_results.items():
            means = []
            for result in config_data['results']:
                means.append(result['statistics']['mean'])
            if means:
                config_means[config_name] = np.mean(means)
                
        if len(config_means) > 1:
            mean_values = list(config_means.values())
            comparison_stats = {
                'configuration_comparison': {
                    'min_mean_score': float(np.min(mean_values)),
                    'max_mean_score': float(np.max(mean_values)),
                    'score_range': float(np.max(mean_values) - np.min(mean_values)),
                    'best_configuration': max(config_means, key=config_means.get),
                    'worst_configuration': min(config_means, key=config_means.get)
                }
            }
            
        return comparison_stats


def create_suitability_scorer(
    default_weights: Optional[Dict[str, float]] = None
) -> SuitabilityScorer:
    """
    Convenience function to create a suitability scorer.
    
    Args:
        default_weights: Default weights for scoring metrics
        
    Returns:
        SuitabilityScorer: Initialized suitability scorer
    """
    return SuitabilityScorer(default_weights=default_weights)


def calculate_simple_suitability(
    solar_irradiance: np.ndarray,
    cloud_frequency: np.ndarray,
    irradiance_weight: float = 0.6,
    cloud_weight: float = 0.4
) -> Dict[str, Any]:
    """
    Simple convenience function for basic suitability calculation.
    
    Args:
        solar_irradiance: Solar irradiance array (W/m²)
        cloud_frequency: Cloud frequency array (0-1)
        irradiance_weight: Weight for solar irradiance
        cloud_weight: Weight for cloud frequency
        
    Returns:
        dict: Suitability calculation results
    """
    weights = {
        'solar_irradiance': irradiance_weight,
        'cloud_frequency': cloud_weight
    }
    
    scorer = SuitabilityScorer()
    return scorer.calculate_suitability_scores(
        solar_irradiance, cloud_frequency, weights
    )