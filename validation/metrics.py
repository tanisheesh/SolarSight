"""
Statistical validation metrics for solar energy mapping validation.

This module provides functions for calculating correlation, RMSE, bias,
and other statistical metrics with confidence intervals and significance testing.
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Tuple, Optional, Union
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationMetrics:
    """Container for validation metric results."""
    correlation: float
    correlation_pvalue: float
    correlation_ci: Tuple[float, float]
    rmse: float
    rmse_ci: Tuple[float, float]
    mae: float
    mae_ci: Tuple[float, float]
    bias: float
    bias_ci: Tuple[float, float]
    normalized_rmse: float
    normalized_bias: float
    r_squared: float
    slope: float
    intercept: float
    n_samples: int
    valid_data_fraction: float


class StatisticalValidator:
    """Handles calculation of statistical validation metrics."""
    
    def __init__(self, confidence_level: float = 0.95):
        """
        Initialize validator with confidence level for intervals.
        
        Args:
            confidence_level: Confidence level for confidence intervals (default: 0.95)
        """
        self.confidence_level = confidence_level
        self.alpha = 1.0 - confidence_level
        
    def calculate_validation_metrics(self,
                                   computed: np.ndarray,
                                   reference: np.ndarray,
                                   bootstrap_samples: int = 1000) -> ValidationMetrics:
        """
        Calculate comprehensive validation metrics between computed and reference data.
        
        Args:
            computed: Computed solar irradiance values
            reference: Reference solar irradiance values
            bootstrap_samples: Number of bootstrap samples for confidence intervals
            
        Returns:
            ValidationMetrics object with all calculated metrics
        """
        logger.info("Calculating validation metrics")
        
        # Flatten arrays and remove invalid data
        computed_flat = computed.flatten()
        reference_flat = reference.flatten()
        
        # Create mask for valid data (both datasets have valid values)
        valid_mask = (~np.isnan(computed_flat)) & (~np.isnan(reference_flat))
        valid_mask = valid_mask & np.isfinite(computed_flat) & np.isfinite(reference_flat)
        
        if np.sum(valid_mask) == 0:
            raise ValueError("No valid data points found for validation")
        
        computed_valid = computed_flat[valid_mask]
        reference_valid = reference_flat[valid_mask]
        
        n_samples = len(computed_valid)
        valid_data_fraction = n_samples / len(computed_flat)
        
        logger.info(f"Validation using {n_samples} valid data points "
                   f"({valid_data_fraction:.2%} of total)")
        
        # Calculate basic metrics
        correlation, correlation_pvalue = self._calculate_correlation(computed_valid, reference_valid)
        rmse = self._calculate_rmse(computed_valid, reference_valid)
        mae = self._calculate_mae(computed_valid, reference_valid)
        bias = self._calculate_bias(computed_valid, reference_valid)
        
        # Calculate normalized metrics
        reference_mean = np.mean(reference_valid)
        normalized_rmse = rmse / reference_mean if reference_mean != 0 else np.inf
        normalized_bias = bias / reference_mean if reference_mean != 0 else np.inf
        
        # Calculate R-squared and linear regression metrics
        r_squared, slope, intercept = self._calculate_regression_metrics(computed_valid, reference_valid)
        
        # Calculate confidence intervals using bootstrap
        correlation_ci = self._bootstrap_correlation_ci(computed_valid, reference_valid, bootstrap_samples)
        rmse_ci = self._bootstrap_rmse_ci(computed_valid, reference_valid, bootstrap_samples)
        mae_ci = self._bootstrap_mae_ci(computed_valid, reference_valid, bootstrap_samples)
        bias_ci = self._bootstrap_bias_ci(computed_valid, reference_valid, bootstrap_samples)
        
        return ValidationMetrics(
            correlation=correlation,
            correlation_pvalue=correlation_pvalue,
            correlation_ci=correlation_ci,
            rmse=rmse,
            rmse_ci=rmse_ci,
            mae=mae,
            mae_ci=mae_ci,
            bias=bias,
            bias_ci=bias_ci,
            normalized_rmse=normalized_rmse,
            normalized_bias=normalized_bias,
            r_squared=r_squared,
            slope=slope,
            intercept=intercept,
            n_samples=n_samples,
            valid_data_fraction=valid_data_fraction
        )
    
    def _calculate_correlation(self, computed: np.ndarray, reference: np.ndarray) -> Tuple[float, float]:
        """Calculate Pearson correlation coefficient and p-value."""
        correlation, pvalue = stats.pearsonr(computed, reference)
        return correlation, pvalue
    
    def _calculate_rmse(self, computed: np.ndarray, reference: np.ndarray) -> float:
        """Calculate Root Mean Square Error."""
        return np.sqrt(np.mean((computed - reference) ** 2))
    
    def _calculate_mae(self, computed: np.ndarray, reference: np.ndarray) -> float:
        """Calculate Mean Absolute Error."""
        return np.mean(np.abs(computed - reference))
    
    def _calculate_bias(self, computed: np.ndarray, reference: np.ndarray) -> float:
        """Calculate Mean Bias Error."""
        return np.mean(computed - reference)
    
    def _calculate_regression_metrics(self, computed: np.ndarray, reference: np.ndarray) -> Tuple[float, float, float]:
        """Calculate R-squared, slope, and intercept from linear regression."""
        slope, intercept, r_value, p_value, std_err = stats.linregress(reference, computed)
        r_squared = r_value ** 2
        return r_squared, slope, intercept
    
    def _bootstrap_correlation_ci(self, computed: np.ndarray, reference: np.ndarray, n_samples: int) -> Tuple[float, float]:
        """Calculate confidence interval for correlation using bootstrap."""
        correlations = []
        n_data = len(computed)
        
        for _ in range(n_samples):
            # Bootstrap sample
            indices = np.random.choice(n_data, size=n_data, replace=True)
            boot_computed = computed[indices]
            boot_reference = reference[indices]
            
            # Calculate correlation for bootstrap sample
            corr, _ = stats.pearsonr(boot_computed, boot_reference)
            if not np.isnan(corr):
                correlations.append(corr)
        
        if len(correlations) == 0:
            return (np.nan, np.nan)
        
        # Calculate confidence interval
        lower_percentile = (self.alpha / 2) * 100
        upper_percentile = (1 - self.alpha / 2) * 100
        
        ci_lower = np.percentile(correlations, lower_percentile)
        ci_upper = np.percentile(correlations, upper_percentile)
        
        return (ci_lower, ci_upper)
    
    def _bootstrap_rmse_ci(self, computed: np.ndarray, reference: np.ndarray, n_samples: int) -> Tuple[float, float]:
        """Calculate confidence interval for RMSE using bootstrap."""
        rmse_values = []
        n_data = len(computed)
        
        for _ in range(n_samples):
            # Bootstrap sample
            indices = np.random.choice(n_data, size=n_data, replace=True)
            boot_computed = computed[indices]
            boot_reference = reference[indices]
            
            # Calculate RMSE for bootstrap sample
            rmse = self._calculate_rmse(boot_computed, boot_reference)
            rmse_values.append(rmse)
        
        # Calculate confidence interval
        lower_percentile = (self.alpha / 2) * 100
        upper_percentile = (1 - self.alpha / 2) * 100
        
        ci_lower = np.percentile(rmse_values, lower_percentile)
        ci_upper = np.percentile(rmse_values, upper_percentile)
        
        return (ci_lower, ci_upper)
    
    def _bootstrap_mae_ci(self, computed: np.ndarray, reference: np.ndarray, n_samples: int) -> Tuple[float, float]:
        """Calculate confidence interval for MAE using bootstrap."""
        mae_values = []
        n_data = len(computed)
        
        for _ in range(n_samples):
            # Bootstrap sample
            indices = np.random.choice(n_data, size=n_data, replace=True)
            boot_computed = computed[indices]
            boot_reference = reference[indices]
            
            # Calculate MAE for bootstrap sample
            mae = self._calculate_mae(boot_computed, boot_reference)
            mae_values.append(mae)
        
        # Calculate confidence interval
        lower_percentile = (self.alpha / 2) * 100
        upper_percentile = (1 - self.alpha / 2) * 100
        
        ci_lower = np.percentile(mae_values, lower_percentile)
        ci_upper = np.percentile(mae_values, upper_percentile)
        
        return (ci_lower, ci_upper)
    
    def _bootstrap_bias_ci(self, computed: np.ndarray, reference: np.ndarray, n_samples: int) -> Tuple[float, float]:
        """Calculate confidence interval for bias using bootstrap."""
        bias_values = []
        n_data = len(computed)
        
        for _ in range(n_samples):
            # Bootstrap sample
            indices = np.random.choice(n_data, size=n_data, replace=True)
            boot_computed = computed[indices]
            boot_reference = reference[indices]
            
            # Calculate bias for bootstrap sample
            bias = self._calculate_bias(boot_computed, boot_reference)
            bias_values.append(bias)
        
        # Calculate confidence interval
        lower_percentile = (self.alpha / 2) * 100
        upper_percentile = (1 - self.alpha / 2) * 100
        
        ci_lower = np.percentile(bias_values, lower_percentile)
        ci_upper = np.percentile(bias_values, upper_percentile)
        
        return (ci_lower, ci_upper)
    
    def perform_significance_tests(self,
                                 computed: np.ndarray,
                                 reference: np.ndarray) -> Dict[str, Dict]:
        """
        Perform statistical significance tests.
        
        Args:
            computed: Computed solar irradiance values
            reference: Reference solar irradiance values
            
        Returns:
            Dictionary with significance test results
        """
        logger.info("Performing significance tests")
        
        # Flatten and clean data
        computed_flat = computed.flatten()
        reference_flat = reference.flatten()
        
        valid_mask = (~np.isnan(computed_flat)) & (~np.isnan(reference_flat))
        valid_mask = valid_mask & np.isfinite(computed_flat) & np.isfinite(reference_flat)
        
        computed_valid = computed_flat[valid_mask]
        reference_valid = reference_flat[valid_mask]
        
        results = {}
        
        # Test for normality (Shapiro-Wilk test)
        if len(computed_valid) <= 5000:  # Shapiro-Wilk has sample size limitations
            computed_normality = stats.shapiro(computed_valid)
            reference_normality = stats.shapiro(reference_valid)
            
            results['normality_tests'] = {
                'computed': {
                    'statistic': computed_normality.statistic,
                    'pvalue': computed_normality.pvalue,
                    'is_normal': computed_normality.pvalue > 0.05
                },
                'reference': {
                    'statistic': reference_normality.statistic,
                    'pvalue': reference_normality.pvalue,
                    'is_normal': reference_normality.pvalue > 0.05
                }
            }
        else:
            # Use Kolmogorov-Smirnov test for larger samples
            computed_ks = stats.kstest(computed_valid, 'norm', 
                                     args=(np.mean(computed_valid), np.std(computed_valid)))
            reference_ks = stats.kstest(reference_valid, 'norm',
                                      args=(np.mean(reference_valid), np.std(reference_valid)))
            
            results['normality_tests'] = {
                'computed': {
                    'statistic': computed_ks.statistic,
                    'pvalue': computed_ks.pvalue,
                    'is_normal': computed_ks.pvalue > 0.05,
                    'test': 'Kolmogorov-Smirnov'
                },
                'reference': {
                    'statistic': reference_ks.statistic,
                    'pvalue': reference_ks.pvalue,
                    'is_normal': reference_ks.pvalue > 0.05,
                    'test': 'Kolmogorov-Smirnov'
                }
            }
        
        # Test for equal variances (Levene's test)
        levene_test = stats.levene(computed_valid, reference_valid)
        results['equal_variance_test'] = {
            'statistic': levene_test.statistic,
            'pvalue': levene_test.pvalue,
            'equal_variances': levene_test.pvalue > 0.05
        }
        
        # Test for difference in means
        # Choose appropriate test based on normality and equal variance assumptions
        both_normal = (results['normality_tests']['computed']['is_normal'] and 
                      results['normality_tests']['reference']['is_normal'])
        equal_var = results['equal_variance_test']['equal_variances']
        
        if both_normal:
            if equal_var:
                # Independent t-test with equal variances
                ttest = stats.ttest_ind(computed_valid, reference_valid, equal_var=True)
                test_name = 'Independent t-test (equal variances)'
            else:
                # Welch's t-test (unequal variances)
                ttest = stats.ttest_ind(computed_valid, reference_valid, equal_var=False)
                test_name = "Welch's t-test (unequal variances)"
            
            results['mean_difference_test'] = {
                'test': test_name,
                'statistic': ttest.statistic,
                'pvalue': ttest.pvalue,
                'significant_difference': ttest.pvalue < 0.05
            }
        else:
            # Non-parametric Mann-Whitney U test
            mannwhitney = stats.mannwhitneyu(computed_valid, reference_valid, alternative='two-sided')
            results['mean_difference_test'] = {
                'test': 'Mann-Whitney U test',
                'statistic': mannwhitney.statistic,
                'pvalue': mannwhitney.pvalue,
                'significant_difference': mannwhitney.pvalue < 0.05
            }
        
        # Test for correlation significance (already included in correlation calculation)
        correlation, correlation_pvalue = stats.pearsonr(computed_valid, reference_valid)
        results['correlation_significance'] = {
            'correlation': correlation,
            'pvalue': correlation_pvalue,
            'significant_correlation': correlation_pvalue < 0.05
        }
        
        return results
    
    def calculate_spatial_metrics(self,
                                computed: np.ndarray,
                                reference: np.ndarray,
                                coordinates: Dict) -> Dict:
        """
        Calculate spatial validation metrics.
        
        Args:
            computed: 2D array of computed values
            reference: 2D array of reference values
            coordinates: Dictionary with longitude and latitude arrays
            
        Returns:
            Dictionary with spatial validation metrics
        """
        logger.info("Calculating spatial validation metrics")
        
        if len(computed.shape) != 2 or len(reference.shape) != 2:
            raise ValueError("Spatial metrics require 2D arrays")
        
        # Calculate metrics for each spatial location
        diff = computed - reference
        abs_diff = np.abs(diff)
        squared_diff = diff ** 2
        
        # Spatial statistics
        spatial_metrics = {
            'mean_difference_map': diff,
            'abs_difference_map': abs_diff,
            'squared_difference_map': squared_diff,
            'spatial_correlation': np.corrcoef(computed.flatten(), reference.flatten())[0, 1],
            'spatial_statistics': {
                'max_positive_bias': np.nanmax(diff),
                'max_negative_bias': np.nanmin(diff),
                'max_absolute_error': np.nanmax(abs_diff),
                'spatial_rmse': np.sqrt(np.nanmean(squared_diff)),
                'spatial_mae': np.nanmean(abs_diff),
                'spatial_bias': np.nanmean(diff)
            }
        }
        
        # Calculate spatial autocorrelation of errors if coordinates are available
        if coordinates is not None:
            try:
                spatial_autocorr = self._calculate_spatial_autocorrelation(diff, coordinates)
                spatial_metrics['error_spatial_autocorrelation'] = spatial_autocorr
            except Exception as e:
                logger.warning(f"Could not calculate spatial autocorrelation: {e}")
                spatial_metrics['error_spatial_autocorrelation'] = None
        
        return spatial_metrics
    
    def _calculate_spatial_autocorrelation(self, 
                                         error_map: np.ndarray,
                                         coordinates: Dict) -> Dict:
        """Calculate Moran's I spatial autocorrelation of errors."""
        try:
            from scipy.spatial.distance import pdist, squareform
            
            # Get valid data points
            valid_mask = ~np.isnan(error_map)
            if np.sum(valid_mask) < 10:  # Need minimum points for meaningful autocorrelation
                return {'morans_i': np.nan, 'pvalue': np.nan, 'note': 'Insufficient valid data'}
            
            # Extract coordinates and errors for valid points
            lons = coordinates['longitude'][valid_mask]
            lats = coordinates['latitude'][valid_mask]
            errors = error_map[valid_mask]
            
            # Create coordinate pairs
            coords = np.column_stack((lons.flatten(), lats.flatten()))
            
            # Calculate distance matrix
            distances = squareform(pdist(coords))
            
            # Create spatial weights (inverse distance, with cutoff)
            max_distance = np.percentile(distances[distances > 0], 75)  # Use 75th percentile as cutoff
            weights = np.where(distances <= max_distance, 1.0 / (distances + 1e-10), 0)
            np.fill_diagonal(weights, 0)  # No self-weights
            
            # Normalize weights
            row_sums = np.sum(weights, axis=1)
            weights = weights / (row_sums[:, np.newaxis] + 1e-10)
            
            # Calculate Moran's I
            n = len(errors)
            mean_error = np.mean(errors)
            
            numerator = 0
            denominator = 0
            
            for i in range(n):
                for j in range(n):
                    numerator += weights[i, j] * (errors[i] - mean_error) * (errors[j] - mean_error)
                denominator += (errors[i] - mean_error) ** 2
            
            if denominator == 0:
                return {'morans_i': np.nan, 'pvalue': np.nan, 'note': 'Zero variance in errors'}
            
            morans_i = numerator / denominator
            
            # Calculate expected value and variance (simplified)
            expected_i = -1.0 / (n - 1)
            
            return {
                'morans_i': morans_i,
                'expected_i': expected_i,
                'note': 'Simplified calculation without full significance testing'
            }
            
        except ImportError:
            logger.warning("Spatial autocorrelation requires scipy")
            return {'morans_i': np.nan, 'note': 'scipy not available'}
        except Exception as e:
            logger.warning(f"Error calculating spatial autocorrelation: {e}")
            return {'morans_i': np.nan, 'note': f'Calculation error: {str(e)}'}