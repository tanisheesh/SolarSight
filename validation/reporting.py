"""
Validation reporting functions for comprehensive validation analysis.

This module provides functionality to generate validation reports,
flag discrepancies, and create visualizations for validation results.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
import seaborn as sns
from typing import Dict, List, Optional, Tuple, Union
import logging
from pathlib import Path
from datetime import datetime
import json

from .metrics import ValidationMetrics, StatisticalValidator

logger = logging.getLogger(__name__)


class ValidationReporter:
    """Handles generation of comprehensive validation reports."""
    
    def __init__(self, output_dir: Union[str, Path] = "validation_outputs"):
        """
        Initialize validation reporter.
        
        Args:
            output_dir: Directory for saving validation outputs
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up plotting style
        plt.style.use('default')
        sns.set_palette("husl")
        
    def generate_comprehensive_report(self,
                                    computed_data: Dict,
                                    reference_data: Dict,
                                    validation_metrics: ValidationMetrics,
                                    significance_tests: Dict,
                                    spatial_metrics: Optional[Dict] = None,
                                    report_title: str = "Solar Irradiance Validation Report") -> Dict:
        """
        Generate a comprehensive validation report with all analyses.
        
        Args:
            computed_data: Dictionary with computed solar data
            reference_data: Dictionary with reference data
            validation_metrics: ValidationMetrics object
            significance_tests: Results from significance testing
            spatial_metrics: Optional spatial validation metrics
            report_title: Title for the validation report
            
        Returns:
            Dictionary with report metadata and file paths
        """
        logger.info("Generating comprehensive validation report")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_dir = self.output_dir / f"validation_report_{timestamp}"
        report_dir.mkdir(exist_ok=True)
        
        report_files = {}
        
        # Generate text report
        text_report_path = report_dir / "validation_summary.txt"
        self._generate_text_report(
            validation_metrics, significance_tests, spatial_metrics,
            text_report_path, report_title
        )
        report_files['text_report'] = text_report_path
        
        # Generate JSON report for programmatic access
        json_report_path = report_dir / "validation_metrics.json"
        self._generate_json_report(
            validation_metrics, significance_tests, spatial_metrics,
            json_report_path
        )
        report_files['json_report'] = json_report_path
        
        # Generate visualizations
        viz_dir = report_dir / "visualizations"
        viz_dir.mkdir(exist_ok=True)
        
        # Scatter plot
        scatter_path = viz_dir / "scatter_plot.png"
        self._create_scatter_plot(computed_data, reference_data, validation_metrics, scatter_path)
        report_files['scatter_plot'] = scatter_path
        
        # Residual plots
        residual_path = viz_dir / "residual_analysis.png"
        self._create_residual_plots(computed_data, reference_data, residual_path)
        report_files['residual_plots'] = residual_path
        
        # Distribution comparison
        distribution_path = viz_dir / "distribution_comparison.png"
        self._create_distribution_plots(computed_data, reference_data, distribution_path)
        report_files['distribution_plots'] = distribution_path
        
        # Spatial validation plots if available
        if spatial_metrics is not None:
            spatial_path = viz_dir / "spatial_validation.png"
            self._create_spatial_plots(spatial_metrics, computed_data, spatial_path)
            report_files['spatial_plots'] = spatial_path
        
        # Metrics summary plot
        metrics_path = viz_dir / "metrics_summary.png"
        self._create_metrics_summary_plot(validation_metrics, metrics_path)
        report_files['metrics_summary'] = metrics_path
        
        # Generate discrepancy analysis
        discrepancy_path = report_dir / "discrepancy_analysis.csv"
        self._generate_discrepancy_analysis(computed_data, reference_data, discrepancy_path)
        report_files['discrepancy_analysis'] = discrepancy_path
        
        # Create HTML report combining all elements
        html_report_path = report_dir / "validation_report.html"
        self._generate_html_report(
            report_files, validation_metrics, significance_tests,
            html_report_path, report_title
        )
        report_files['html_report'] = html_report_path
        
        logger.info(f"Validation report generated in: {report_dir}")
        
        return {
            'report_directory': report_dir,
            'files': report_files,
            'timestamp': timestamp,
            'summary': self._create_report_summary(validation_metrics, significance_tests)
        }
    
    def _generate_text_report(self,
                            validation_metrics: ValidationMetrics,
                            significance_tests: Dict,
                            spatial_metrics: Optional[Dict],
                            output_path: Path,
                            title: str):
        """Generate human-readable text report."""
        
        with open(output_path, 'w') as f:
            f.write(f"{title}\n")
            f.write("=" * len(title) + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Data summary
            f.write("DATA SUMMARY\n")
            f.write("-" * 12 + "\n")
            f.write(f"Number of validation points: {validation_metrics.n_samples:,}\n")
            f.write(f"Valid data fraction: {validation_metrics.valid_data_fraction:.2%}\n\n")
            
            # Correlation analysis
            f.write("CORRELATION ANALYSIS\n")
            f.write("-" * 19 + "\n")
            f.write(f"Pearson correlation: {validation_metrics.correlation:.4f}\n")
            f.write(f"Correlation p-value: {validation_metrics.correlation_pvalue:.2e}\n")
            f.write(f"Correlation 95% CI: [{validation_metrics.correlation_ci[0]:.4f}, {validation_metrics.correlation_ci[1]:.4f}]\n")
            f.write(f"R-squared: {validation_metrics.r_squared:.4f}\n")
            f.write(f"Linear regression: y = {validation_metrics.slope:.4f}x + {validation_metrics.intercept:.4f}\n\n")
            
            # Error metrics
            f.write("ERROR METRICS\n")
            f.write("-" * 13 + "\n")
            f.write(f"RMSE: {validation_metrics.rmse:.4f}\n")
            f.write(f"RMSE 95% CI: [{validation_metrics.rmse_ci[0]:.4f}, {validation_metrics.rmse_ci[1]:.4f}]\n")
            f.write(f"Normalized RMSE: {validation_metrics.normalized_rmse:.4f}\n")
            f.write(f"MAE: {validation_metrics.mae:.4f}\n")
            f.write(f"MAE 95% CI: [{validation_metrics.mae_ci[0]:.4f}, {validation_metrics.mae_ci[1]:.4f}]\n")
            f.write(f"Bias (Mean Error): {validation_metrics.bias:.4f}\n")
            f.write(f"Bias 95% CI: [{validation_metrics.bias_ci[0]:.4f}, {validation_metrics.bias_ci[1]:.4f}]\n")
            f.write(f"Normalized Bias: {validation_metrics.normalized_bias:.4f}\n\n")
            
            # Significance tests
            f.write("SIGNIFICANCE TESTS\n")
            f.write("-" * 17 + "\n")
            
            if 'normality_tests' in significance_tests:
                f.write("Normality Tests:\n")
                comp_normal = significance_tests['normality_tests']['computed']
                ref_normal = significance_tests['normality_tests']['reference']
                f.write(f"  Computed data normal: {comp_normal['is_normal']} (p={comp_normal['pvalue']:.4f})\n")
                f.write(f"  Reference data normal: {ref_normal['is_normal']} (p={ref_normal['pvalue']:.4f})\n")
            
            if 'equal_variance_test' in significance_tests:
                eq_var = significance_tests['equal_variance_test']
                f.write(f"Equal variances: {eq_var['equal_variances']} (p={eq_var['pvalue']:.4f})\n")
            
            if 'mean_difference_test' in significance_tests:
                mean_test = significance_tests['mean_difference_test']
                f.write(f"Mean difference test ({mean_test['test']}):\n")
                f.write(f"  Significant difference: {mean_test['significant_difference']} (p={mean_test['pvalue']:.4f})\n")
            
            if 'correlation_significance' in significance_tests:
                corr_sig = significance_tests['correlation_significance']
                f.write(f"Correlation significance: {corr_sig['significant_correlation']} (p={corr_sig['pvalue']:.4f})\n")
            
            f.write("\n")
            
            # Spatial metrics if available
            if spatial_metrics is not None:
                f.write("SPATIAL VALIDATION\n")
                f.write("-" * 17 + "\n")
                spatial_stats = spatial_metrics['spatial_statistics']
                f.write(f"Spatial correlation: {spatial_metrics['spatial_correlation']:.4f}\n")
                f.write(f"Spatial RMSE: {spatial_stats['spatial_rmse']:.4f}\n")
                f.write(f"Spatial MAE: {spatial_stats['spatial_mae']:.4f}\n")
                f.write(f"Spatial bias: {spatial_stats['spatial_bias']:.4f}\n")
                f.write(f"Max positive bias: {spatial_stats['max_positive_bias']:.4f}\n")
                f.write(f"Max negative bias: {spatial_stats['max_negative_bias']:.4f}\n")
                f.write(f"Max absolute error: {spatial_stats['max_absolute_error']:.4f}\n")
                
                if 'error_spatial_autocorrelation' in spatial_metrics:
                    autocorr = spatial_metrics['error_spatial_autocorrelation']
                    if autocorr is not None and 'morans_i' in autocorr:
                        f.write(f"Error spatial autocorrelation (Moran's I): {autocorr['morans_i']:.4f}\n")
                
                f.write("\n")
            
            # Interpretation
            f.write("INTERPRETATION\n")
            f.write("-" * 14 + "\n")
            f.write(self._generate_interpretation(validation_metrics, significance_tests))
    
    def _generate_json_report(self,
                            validation_metrics: ValidationMetrics,
                            significance_tests: Dict,
                            spatial_metrics: Optional[Dict],
                            output_path: Path):
        """Generate machine-readable JSON report."""
        
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'validation_metrics': {
                'correlation': validation_metrics.correlation,
                'correlation_pvalue': validation_metrics.correlation_pvalue,
                'correlation_ci': validation_metrics.correlation_ci,
                'rmse': validation_metrics.rmse,
                'rmse_ci': validation_metrics.rmse_ci,
                'mae': validation_metrics.mae,
                'mae_ci': validation_metrics.mae_ci,
                'bias': validation_metrics.bias,
                'bias_ci': validation_metrics.bias_ci,
                'normalized_rmse': validation_metrics.normalized_rmse,
                'normalized_bias': validation_metrics.normalized_bias,
                'r_squared': validation_metrics.r_squared,
                'slope': validation_metrics.slope,
                'intercept': validation_metrics.intercept,
                'n_samples': validation_metrics.n_samples,
                'valid_data_fraction': validation_metrics.valid_data_fraction
            },
            'significance_tests': significance_tests,
            'spatial_metrics': spatial_metrics
        }
        
        with open(output_path, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
    
    def _create_scatter_plot(self,
                           computed_data: Dict,
                           reference_data: Dict,
                           validation_metrics: ValidationMetrics,
                           output_path: Path):
        """Create scatter plot of computed vs reference values."""
        
        # Extract data
        computed = computed_data['data'].flatten()
        reference = reference_data['data'].flatten()
        
        # Remove invalid data
        valid_mask = (~np.isnan(computed)) & (~np.isnan(reference))
        computed_valid = computed[valid_mask]
        reference_valid = reference[valid_mask]
        
        # Create figure
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Create scatter plot with density coloring
        if len(computed_valid) > 1000:
            # Use hexbin for large datasets
            hb = ax.hexbin(reference_valid, computed_valid, gridsize=50, cmap='Blues', alpha=0.7)
            plt.colorbar(hb, ax=ax, label='Point Density')
        else:
            # Regular scatter plot for smaller datasets
            ax.scatter(reference_valid, computed_valid, alpha=0.6, s=20)
        
        # Add 1:1 line
        min_val = min(np.min(reference_valid), np.min(computed_valid))
        max_val = max(np.max(reference_valid), np.max(computed_valid))
        ax.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='1:1 Line')
        
        # Add regression line
        slope = validation_metrics.slope
        intercept = validation_metrics.intercept
        x_reg = np.array([min_val, max_val])
        y_reg = slope * x_reg + intercept
        ax.plot(x_reg, y_reg, 'g-', linewidth=2, 
               label=f'Regression: y = {slope:.3f}x + {intercept:.3f}')
        
        # Formatting
        ax.set_xlabel('Reference Solar Irradiance (W/m²)', fontsize=12)
        ax.set_ylabel('Computed Solar Irradiance (W/m²)', fontsize=12)
        ax.set_title('Computed vs Reference Solar Irradiance', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Add statistics text box
        stats_text = (f'r = {validation_metrics.correlation:.3f}\n'
                     f'R² = {validation_metrics.r_squared:.3f}\n'
                     f'RMSE = {validation_metrics.rmse:.2f}\n'
                     f'Bias = {validation_metrics.bias:.2f}\n'
                     f'n = {validation_metrics.n_samples:,}')
        
        ax.text(0.05, 0.95, stats_text, transform=ax.transAxes, fontsize=10,
               verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def _create_residual_plots(self,
                             computed_data: Dict,
                             reference_data: Dict,
                             output_path: Path):
        """Create residual analysis plots."""
        
        # Extract data
        computed = computed_data['data'].flatten()
        reference = reference_data['data'].flatten()
        
        # Remove invalid data
        valid_mask = (~np.isnan(computed)) & (~np.isnan(reference))
        computed_valid = computed[valid_mask]
        reference_valid = reference[valid_mask]
        
        residuals = computed_valid - reference_valid
        
        # Create subplots
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
        
        # Residuals vs Reference
        ax1.scatter(reference_valid, residuals, alpha=0.6, s=20)
        ax1.axhline(y=0, color='r', linestyle='--', linewidth=2)
        ax1.set_xlabel('Reference Values (W/m²)')
        ax1.set_ylabel('Residuals (W/m²)')
        ax1.set_title('Residuals vs Reference Values')
        ax1.grid(True, alpha=0.3)
        
        # Residuals vs Computed
        ax2.scatter(computed_valid, residuals, alpha=0.6, s=20)
        ax2.axhline(y=0, color='r', linestyle='--', linewidth=2)
        ax2.set_xlabel('Computed Values (W/m²)')
        ax2.set_ylabel('Residuals (W/m²)')
        ax2.set_title('Residuals vs Computed Values')
        ax2.grid(True, alpha=0.3)
        
        # Histogram of residuals
        ax3.hist(residuals, bins=50, alpha=0.7, density=True, edgecolor='black')
        ax3.axvline(x=0, color='r', linestyle='--', linewidth=2)
        ax3.axvline(x=np.mean(residuals), color='g', linestyle='-', linewidth=2, 
                   label=f'Mean = {np.mean(residuals):.2f}')
        ax3.set_xlabel('Residuals (W/m²)')
        ax3.set_ylabel('Density')
        ax3.set_title('Distribution of Residuals')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # Q-Q plot for normality check
        from scipy import stats
        stats.probplot(residuals, dist="norm", plot=ax4)
        ax4.set_title('Q-Q Plot (Normality Check)')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def _create_distribution_plots(self,
                                 computed_data: Dict,
                                 reference_data: Dict,
                                 output_path: Path):
        """Create distribution comparison plots."""
        
        # Extract data
        computed = computed_data['data'].flatten()
        reference = reference_data['data'].flatten()
        
        # Remove invalid data
        valid_mask = (~np.isnan(computed)) & (~np.isnan(reference))
        computed_valid = computed[valid_mask]
        reference_valid = reference[valid_mask]
        
        # Create subplots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Histogram comparison
        bins = np.linspace(min(np.min(computed_valid), np.min(reference_valid)),
                          max(np.max(computed_valid), np.max(reference_valid)), 50)
        
        ax1.hist(reference_valid, bins=bins, alpha=0.7, label='Reference', density=True)
        ax1.hist(computed_valid, bins=bins, alpha=0.7, label='Computed', density=True)
        ax1.set_xlabel('Solar Irradiance (W/m²)')
        ax1.set_ylabel('Density')
        ax1.set_title('Distribution Comparison')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Box plot comparison
        data_for_box = [reference_valid, computed_valid]
        labels = ['Reference', 'Computed']
        
        bp = ax2.boxplot(data_for_box, labels=labels, patch_artist=True)
        bp['boxes'][0].set_facecolor('lightblue')
        bp['boxes'][1].set_facecolor('lightcoral')
        
        ax2.set_ylabel('Solar Irradiance (W/m²)')
        ax2.set_title('Box Plot Comparison')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def _create_spatial_plots(self,
                            spatial_metrics: Dict,
                            computed_data: Dict,
                            output_path: Path):
        """Create spatial validation plots."""
        
        if 'mean_difference_map' not in spatial_metrics:
            logger.warning("No spatial difference maps available")
            return
        
        # Get spatial data
        diff_map = spatial_metrics['mean_difference_map']
        abs_diff_map = spatial_metrics['abs_difference_map']
        
        # Create subplots
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
        
        # Mean difference map
        im1 = ax1.imshow(diff_map, cmap='RdBu_r', aspect='auto')
        ax1.set_title('Mean Difference (Computed - Reference)')
        plt.colorbar(im1, ax=ax1, label='Difference (W/m²)')
        
        # Absolute difference map
        im2 = ax2.imshow(abs_diff_map, cmap='Reds', aspect='auto')
        ax2.set_title('Absolute Difference')
        plt.colorbar(im2, ax=ax2, label='Absolute Difference (W/m²)')
        
        # Histogram of spatial differences
        ax3.hist(diff_map.flatten(), bins=50, alpha=0.7, edgecolor='black')
        ax3.axvline(x=0, color='r', linestyle='--', linewidth=2)
        ax3.set_xlabel('Difference (W/m²)')
        ax3.set_ylabel('Frequency')
        ax3.set_title('Distribution of Spatial Differences')
        ax3.grid(True, alpha=0.3)
        
        # Spatial statistics summary
        spatial_stats = spatial_metrics['spatial_statistics']
        stats_text = (f"Spatial RMSE: {spatial_stats['spatial_rmse']:.2f}\n"
                     f"Spatial MAE: {spatial_stats['spatial_mae']:.2f}\n"
                     f"Spatial Bias: {spatial_stats['spatial_bias']:.2f}\n"
                     f"Max Pos. Bias: {spatial_stats['max_positive_bias']:.2f}\n"
                     f"Max Neg. Bias: {spatial_stats['max_negative_bias']:.2f}")
        
        ax4.text(0.1, 0.9, stats_text, transform=ax4.transAxes, fontsize=12,
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightgray'))
        ax4.set_title('Spatial Statistics Summary')
        ax4.axis('off')
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def _create_metrics_summary_plot(self,
                                   validation_metrics: ValidationMetrics,
                                   output_path: Path):
        """Create summary plot of validation metrics."""
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
        
        # Correlation with confidence interval
        corr = validation_metrics.correlation
        corr_ci = validation_metrics.correlation_ci
        ax1.bar(['Correlation'], [corr], yerr=[[corr - corr_ci[0]], [corr_ci[1] - corr]], 
               capsize=10, color='skyblue', edgecolor='black')
        ax1.set_ylabel('Correlation Coefficient')
        ax1.set_title('Correlation with 95% CI')
        ax1.set_ylim(0, 1)
        ax1.grid(True, alpha=0.3)
        
        # Error metrics with confidence intervals
        metrics = ['RMSE', 'MAE', 'Bias']
        values = [validation_metrics.rmse, validation_metrics.mae, abs(validation_metrics.bias)]
        errors_lower = [validation_metrics.rmse - validation_metrics.rmse_ci[0],
                       validation_metrics.mae - validation_metrics.mae_ci[0],
                       abs(validation_metrics.bias) - abs(validation_metrics.bias_ci[0])]
        errors_upper = [validation_metrics.rmse_ci[1] - validation_metrics.rmse,
                       validation_metrics.mae_ci[1] - validation_metrics.mae,
                       abs(validation_metrics.bias_ci[1]) - abs(validation_metrics.bias)]
        
        ax2.bar(metrics, values, yerr=[errors_lower, errors_upper], 
               capsize=5, color=['coral', 'lightgreen', 'gold'], edgecolor='black')
        ax2.set_ylabel('Error (W/m²)')
        ax2.set_title('Error Metrics with 95% CI')
        ax2.grid(True, alpha=0.3)
        
        # Normalized metrics
        norm_metrics = ['Normalized RMSE', 'Normalized Bias']
        norm_values = [validation_metrics.normalized_rmse, abs(validation_metrics.normalized_bias)]
        ax3.bar(norm_metrics, norm_values, color=['orange', 'purple'], edgecolor='black')
        ax3.set_ylabel('Normalized Error')
        ax3.set_title('Normalized Error Metrics')
        ax3.grid(True, alpha=0.3)
        
        # Summary statistics
        summary_text = (f"Sample Size: {validation_metrics.n_samples:,}\n"
                       f"Valid Data: {validation_metrics.valid_data_fraction:.1%}\n"
                       f"R²: {validation_metrics.r_squared:.3f}\n"
                       f"Slope: {validation_metrics.slope:.3f}\n"
                       f"Intercept: {validation_metrics.intercept:.2f}")
        
        ax4.text(0.1, 0.9, summary_text, transform=ax4.transAxes, fontsize=14,
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue'))
        ax4.set_title('Summary Statistics')
        ax4.axis('off')
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def _generate_discrepancy_analysis(self,
                                     computed_data: Dict,
                                     reference_data: Dict,
                                     output_path: Path,
                                     threshold_percentile: float = 95):
        """Generate detailed discrepancy analysis."""
        
        # Extract data
        computed = computed_data['data'].flatten()
        reference = reference_data['data'].flatten()
        
        # Remove invalid data
        valid_mask = (~np.isnan(computed)) & (~np.isnan(reference))
        computed_valid = computed[valid_mask]
        reference_valid = reference[valid_mask]
        
        # Calculate differences
        differences = computed_valid - reference_valid
        abs_differences = np.abs(differences)
        relative_differences = differences / (reference_valid + 1e-10)  # Avoid division by zero
        
        # Identify large discrepancies
        threshold = np.percentile(abs_differences, threshold_percentile)
        large_discrepancy_mask = abs_differences > threshold
        
        # Create DataFrame for analysis
        discrepancy_df = pd.DataFrame({
            'computed': computed_valid,
            'reference': reference_valid,
            'difference': differences,
            'abs_difference': abs_differences,
            'relative_difference': relative_differences,
            'large_discrepancy': large_discrepancy_mask
        })
        
        # Add percentile ranks
        discrepancy_df['abs_diff_percentile'] = pd.Series(abs_differences).rank(pct=True) * 100
        
        # Sort by absolute difference (largest first)
        discrepancy_df = discrepancy_df.sort_values('abs_difference', ascending=False)
        
        # Save to CSV
        discrepancy_df.to_csv(output_path, index=False)
        
        logger.info(f"Discrepancy analysis saved to {output_path}")
        logger.info(f"Found {np.sum(large_discrepancy_mask)} large discrepancies "
                   f"(>{threshold_percentile}th percentile: {threshold:.2f})")
    
    def _generate_html_report(self,
                            report_files: Dict,
                            validation_metrics: ValidationMetrics,
                            significance_tests: Dict,
                            output_path: Path,
                            title: str):
        """Generate HTML report combining all elements."""
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                h1 {{ color: #2c3e50; }}
                h2 {{ color: #34495e; }}
                .metric {{ background-color: #f8f9fa; padding: 10px; margin: 10px 0; border-left: 4px solid #007bff; }}
                .image {{ text-align: center; margin: 20px 0; }}
                .summary {{ background-color: #e9ecef; padding: 15px; border-radius: 5px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <h1>{title}</h1>
            <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            
            <div class="summary">
                <h2>Executive Summary</h2>
                <p><strong>Correlation:</strong> {validation_metrics.correlation:.4f} (95% CI: {validation_metrics.correlation_ci[0]:.4f} - {validation_metrics.correlation_ci[1]:.4f})</p>
                <p><strong>RMSE:</strong> {validation_metrics.rmse:.2f} W/m² (95% CI: {validation_metrics.rmse_ci[0]:.2f} - {validation_metrics.rmse_ci[1]:.2f})</p>
                <p><strong>Bias:</strong> {validation_metrics.bias:.2f} W/m² (95% CI: {validation_metrics.bias_ci[0]:.2f} - {validation_metrics.bias_ci[1]:.2f})</p>
                <p><strong>Sample Size:</strong> {validation_metrics.n_samples:,} points ({validation_metrics.valid_data_fraction:.1%} valid data)</p>
            </div>
            
            <h2>Validation Plots</h2>
        """
        
        # Add images
        for plot_name, plot_path in report_files.items():
            if plot_name.endswith('_plot') or plot_name.endswith('_plots') or plot_name.endswith('_summary'):
                relative_path = plot_path.relative_to(output_path.parent)
                html_content += f"""
                <div class="image">
                    <h3>{plot_name.replace('_', ' ').title()}</h3>
                    <img src="{relative_path}" alt="{plot_name}" style="max-width: 100%; height: auto;">
                </div>
                """
        
        # Add detailed metrics table
        html_content += """
            <h2>Detailed Metrics</h2>
            <table>
                <tr><th>Metric</th><th>Value</th><th>95% Confidence Interval</th></tr>
        """
        
        metrics_table = [
            ('Correlation', f'{validation_metrics.correlation:.4f}', f'[{validation_metrics.correlation_ci[0]:.4f}, {validation_metrics.correlation_ci[1]:.4f}]'),
            ('R-squared', f'{validation_metrics.r_squared:.4f}', 'N/A'),
            ('RMSE (W/m²)', f'{validation_metrics.rmse:.2f}', f'[{validation_metrics.rmse_ci[0]:.2f}, {validation_metrics.rmse_ci[1]:.2f}]'),
            ('MAE (W/m²)', f'{validation_metrics.mae:.2f}', f'[{validation_metrics.mae_ci[0]:.2f}, {validation_metrics.mae_ci[1]:.2f}]'),
            ('Bias (W/m²)', f'{validation_metrics.bias:.2f}', f'[{validation_metrics.bias_ci[0]:.2f}, {validation_metrics.bias_ci[1]:.2f}]'),
            ('Normalized RMSE', f'{validation_metrics.normalized_rmse:.4f}', 'N/A'),
            ('Normalized Bias', f'{validation_metrics.normalized_bias:.4f}', 'N/A'),
        ]
        
        for metric, value, ci in metrics_table:
            html_content += f'<tr><td>{metric}</td><td>{value}</td><td>{ci}</td></tr>'
        
        html_content += """
            </table>
            
            <h2>Files Generated</h2>
            <ul>
        """
        
        for file_name, file_path in report_files.items():
            if file_name != 'html_report':
                relative_path = file_path.relative_to(output_path.parent)
                html_content += f'<li><a href="{relative_path}">{file_name.replace("_", " ").title()}</a></li>'
        
        html_content += """
            </ul>
        </body>
        </html>
        """
        
        with open(output_path, 'w') as f:
            f.write(html_content)
    
    def _generate_interpretation(self,
                               validation_metrics: ValidationMetrics,
                               significance_tests: Dict) -> str:
        """Generate interpretation of validation results."""
        
        interpretation = []
        
        # Correlation interpretation
        corr = validation_metrics.correlation
        if corr > 0.9:
            interpretation.append("Excellent correlation between computed and reference data.")
        elif corr > 0.7:
            interpretation.append("Good correlation between computed and reference data.")
        elif corr > 0.5:
            interpretation.append("Moderate correlation between computed and reference data.")
        else:
            interpretation.append("Poor correlation between computed and reference data.")
        
        # RMSE interpretation
        normalized_rmse = validation_metrics.normalized_rmse
        if normalized_rmse < 0.1:
            interpretation.append("Very low RMSE indicates excellent accuracy.")
        elif normalized_rmse < 0.2:
            interpretation.append("Low RMSE indicates good accuracy.")
        elif normalized_rmse < 0.3:
            interpretation.append("Moderate RMSE indicates acceptable accuracy.")
        else:
            interpretation.append("High RMSE indicates poor accuracy.")
        
        # Bias interpretation
        normalized_bias = abs(validation_metrics.normalized_bias)
        if normalized_bias < 0.05:
            interpretation.append("Very low bias indicates minimal systematic error.")
        elif normalized_bias < 0.1:
            interpretation.append("Low bias indicates minimal systematic error.")
        elif normalized_bias < 0.2:
            interpretation.append("Moderate bias indicates some systematic error.")
        else:
            interpretation.append("High bias indicates significant systematic error.")
        
        # Sample size adequacy
        n_samples = validation_metrics.n_samples
        if n_samples > 1000:
            interpretation.append("Large sample size provides robust validation.")
        elif n_samples > 100:
            interpretation.append("Adequate sample size for validation.")
        else:
            interpretation.append("Small sample size limits validation robustness.")
        
        return "\n".join(interpretation)
    
    def _create_report_summary(self,
                             validation_metrics: ValidationMetrics,
                             significance_tests: Dict) -> Dict:
        """Create summary dictionary for programmatic access."""
        
        return {
            'overall_quality': self._assess_overall_quality(validation_metrics),
            'key_findings': self._extract_key_findings(validation_metrics, significance_tests),
            'recommendations': self._generate_recommendations(validation_metrics, significance_tests)
        }
    
    def _assess_overall_quality(self, validation_metrics: ValidationMetrics) -> str:
        """Assess overall validation quality."""
        
        corr = validation_metrics.correlation
        norm_rmse = validation_metrics.normalized_rmse
        norm_bias = abs(validation_metrics.normalized_bias)
        
        # Simple scoring system
        score = 0
        if corr > 0.8: score += 3
        elif corr > 0.6: score += 2
        elif corr > 0.4: score += 1
        
        if norm_rmse < 0.15: score += 3
        elif norm_rmse < 0.25: score += 2
        elif norm_rmse < 0.35: score += 1
        
        if norm_bias < 0.1: score += 3
        elif norm_bias < 0.2: score += 2
        elif norm_bias < 0.3: score += 1
        
        if score >= 8:
            return "Excellent"
        elif score >= 6:
            return "Good"
        elif score >= 4:
            return "Acceptable"
        else:
            return "Poor"
    
    def _extract_key_findings(self,
                            validation_metrics: ValidationMetrics,
                            significance_tests: Dict) -> List[str]:
        """Extract key findings from validation."""
        
        findings = []
        
        # Correlation finding
        corr = validation_metrics.correlation
        findings.append(f"Correlation coefficient of {corr:.3f} indicates "
                       f"{'strong' if corr > 0.7 else 'moderate' if corr > 0.5 else 'weak'} linear relationship")
        
        # Bias finding
        bias = validation_metrics.bias
        if abs(bias) < 10:
            findings.append(f"Low systematic bias ({bias:.2f} W/m²)")
        else:
            findings.append(f"Significant systematic bias ({bias:.2f} W/m²)")
        
        # RMSE finding
        rmse = validation_metrics.rmse
        findings.append(f"RMSE of {rmse:.2f} W/m² represents "
                       f"{validation_metrics.normalized_rmse:.1%} of reference mean")
        
        return findings
    
    def _generate_recommendations(self,
                                validation_metrics: ValidationMetrics,
                                significance_tests: Dict) -> List[str]:
        """Generate recommendations based on validation results."""
        
        recommendations = []
        
        # Correlation-based recommendations
        if validation_metrics.correlation < 0.7:
            recommendations.append("Consider improving the solar irradiance calculation algorithm")
        
        # Bias-based recommendations
        if abs(validation_metrics.normalized_bias) > 0.15:
            recommendations.append("Investigate and correct systematic bias in the model")
        
        # RMSE-based recommendations
        if validation_metrics.normalized_rmse > 0.25:
            recommendations.append("Improve model accuracy to reduce random errors")
        
        # Sample size recommendations
        if validation_metrics.n_samples < 100:
            recommendations.append("Increase validation sample size for more robust assessment")
        
        # Data quality recommendations
        if validation_metrics.valid_data_fraction < 0.8:
            recommendations.append("Improve data quality and reduce missing values")
        
        return recommendations