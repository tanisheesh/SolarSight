"""
Comprehensive output generation for the Solar Energy Mapping System.

This module generates all required maps, reports, and final suitability maps
highlighting the best zones for solar energy development.
"""

import os
import json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import ListedColormap, BoundaryNorm
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class ComprehensiveOutputGenerator:
    """
    Generates comprehensive outputs including all required maps and reports.
    
    Creates final suitability maps highlighting best zones and generates
    complete analysis reports with statistics and recommendations.
    """
    
    def __init__(self, output_manager, config: Dict[str, Any]):
        """
        Initialize comprehensive output generator.
        
        Args:
            output_manager: OutputManager instance for file organization
            config: System configuration dictionary
        """
        self.output_manager = output_manager
        self.config = config
        self.output_settings = config.get('output_settings', {})
        
        # Set up visualization parameters
        self.dpi = self.output_settings.get('map_resolution', 300)
        self.color_scheme = self.output_settings.get('color_scheme', 'viridis')
        self.figure_size = (12, 10)
        
        logger.info("Comprehensive output generator initialized")
    
    def generate_all_outputs(self, pipeline_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate all comprehensive outputs from pipeline results.
        
        Args:
            pipeline_results: Complete pipeline execution results
            
        Returns:
            Dictionary containing paths to all generated outputs
        """
        logger.info("Starting comprehensive output generation")
        
        outputs = {}
        
        try:
            # Extract data from pipeline results
            processing_data = pipeline_results.get("data_processing", {})
            analysis_data = pipeline_results.get("suitability_analysis", {})
            validation_data = pipeline_results.get("validation", {})
            
            # Generate individual maps
            logger.info("Generating individual analysis maps")
            individual_maps = self._generate_individual_maps(processing_data, analysis_data)
            outputs.update(individual_maps)
            
            # Generate final suitability map highlighting best zones
            logger.info("Generating final suitability map with best zones")
            final_map = self._generate_final_suitability_map(analysis_data)
            outputs.update(final_map)
            
            # Generate comprehensive analysis report
            logger.info("Generating comprehensive analysis report")
            analysis_report = self._generate_analysis_report(
                processing_data, analysis_data, validation_data
            )
            outputs.update(analysis_report)
            
            # Generate summary statistics report
            logger.info("Generating summary statistics report")
            stats_report = self._generate_statistics_report(analysis_data)
            outputs.update(stats_report)
            
            # Generate validation comparison if available
            if validation_data.get("reference_data_available", False):
                logger.info("Generating validation comparison report")
                validation_report = self._generate_validation_report(validation_data)
                outputs.update(validation_report)
            
            logger.info("Comprehensive output generation completed successfully")
            return outputs
            
        except Exception as e:
            logger.error(f"Failed to generate comprehensive outputs: {e}")
            raise
    
    def _generate_individual_maps(self, processing_data: Dict[str, Any], 
                                 analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate individual analysis maps."""
        maps = {}
        
        # Solar irradiance map
        if "solar_irradiance" in processing_data:
            irradiance_path = self._create_solar_irradiance_map(
                processing_data["solar_irradiance"],
                processing_data.get("spatial_grid", {})
            )
            maps["solar_irradiance_map"] = str(irradiance_path)
        
        # Cloud cover frequency map
        if "cloud_frequency" in processing_data:
            cloud_path = self._create_cloud_cover_map(
                processing_data["cloud_frequency"],
                processing_data.get("spatial_grid", {})
            )
            maps["cloud_cover_map"] = str(cloud_path)
        
        # Basic suitability map
        if "suitability_scores" in analysis_data:
            suitability_path = self._create_suitability_map(
                analysis_data["suitability_scores"],
                analysis_data.get("classifications", {}),
                processing_data.get("spatial_grid", {})
            )
            maps["suitability_map"] = str(suitability_path)
        
        return maps
    
    def _generate_final_suitability_map(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate final suitability map highlighting best zones."""
        if "suitability_scores" not in analysis_data:
            logger.warning("No suitability scores available for final map")
            return {}
        
        scores = analysis_data["suitability_scores"]
        classifications = analysis_data.get("classifications", {})
        
        # Create figure
        fig, ax = plt.subplots(figsize=self.figure_size)
        
        # Define colors for suitability levels
        colors = ['#d73027', '#fee08b', '#66bd63', '#1a9850']  # Red, Yellow, Light Green, Dark Green
        labels = ['Unsuitable', 'Low', 'Medium', 'High']
        
        # Create classification map
        if isinstance(classifications, dict) and 'data' in classifications:
            class_data = classifications['data']
        else:
            # Create classifications from scores if not available
            class_data = np.zeros_like(scores)
            class_data[scores <= 0.3] = 0  # Unsuitable
            class_data[(scores > 0.3) & (scores <= 0.5)] = 1  # Low
            class_data[(scores > 0.5) & (scores <= 0.7)] = 2  # Medium
            class_data[scores > 0.7] = 3  # High
        
        # Create custom colormap
        cmap = ListedColormap(colors)
        norm = BoundaryNorm([0, 1, 2, 3, 4], cmap.N)
        
        # Plot classification map
        im = ax.imshow(class_data, cmap=cmap, norm=norm, aspect='auto')
        
        # Highlight best zones (high suitability areas)
        high_suitability_mask = class_data == 3
        if np.any(high_suitability_mask):
            # Find contours of high suitability areas
            from scipy import ndimage
            labeled_array, num_features = ndimage.label(high_suitability_mask)
            
            # Add borders around high suitability zones
            for i in range(1, num_features + 1):
                zone_mask = labeled_array == i
                zone_coords = np.where(zone_mask)
                
                if len(zone_coords[0]) > 10:  # Only highlight significant zones
                    # Create a border around the zone
                    y_min, y_max = zone_coords[0].min(), zone_coords[0].max()
                    x_min, x_max = zone_coords[1].min(), zone_coords[1].max()
                    
                    # Add rectangle border
                    rect = patches.Rectangle(
                        (x_min-0.5, y_min-0.5), 
                        x_max-x_min+1, y_max-y_min+1,
                        linewidth=3, edgecolor='white', facecolor='none',
                        linestyle='--', alpha=0.8
                    )
                    ax.add_patch(rect)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax, ticks=[0.5, 1.5, 2.5, 3.5])
        cbar.ax.set_yticklabels(labels)
        cbar.set_label('Solar Installation Suitability', fontsize=12)
        
        # Set title and labels
        ax.set_title('Final Solar Energy Suitability Map\nOptimal Installation Zones Highlighted', 
                    fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Longitude Index', fontsize=12)
        ax.set_ylabel('Latitude Index', fontsize=12)
        
        # Add legend for highlighted zones
        legend_elements = [
            patches.Patch(facecolor='none', edgecolor='white', 
                         linestyle='--', linewidth=3, 
                         label='Optimal Installation Zones')
        ]
        ax.legend(handles=legend_elements, loc='upper right', 
                 bbox_to_anchor=(0.98, 0.98))
        
        # Add analysis summary text
        if "area_statistics" in analysis_data:
            stats = analysis_data["area_statistics"]
            high_area = stats.get("high_suitability_area_km2", 0)
            total_area = stats.get("total_area_km2", 1)
            high_percentage = (high_area / total_area) * 100 if total_area > 0 else 0
            
            summary_text = f"High Suitability Areas:\n{high_area:.1f} km² ({high_percentage:.1f}%)"
            ax.text(0.02, 0.98, summary_text, transform=ax.transAxes, 
                   fontsize=10, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.tight_layout()
        
        # Save final map
        final_map_path = self.output_manager.get_file_path('final_suitability_map', 'png')
        plt.savefig(final_map_path, dpi=self.dpi, bbox_inches='tight')
        
        # Also save as high-resolution version
        high_res_path = self.output_manager.get_file_path(
            'final_suitability_map', 'png', subdirectory='high_resolution'
        )
        plt.savefig(high_res_path, dpi=600, bbox_inches='tight')
        
        plt.close()
        
        logger.info(f"Final suitability map saved to: {final_map_path}")
        
        return {
            "final_suitability_map": str(final_map_path),
            "final_suitability_map_high_res": str(high_res_path)
        }
    
    def _create_solar_irradiance_map(self, irradiance_data: np.ndarray, 
                                   spatial_grid: Dict[str, Any]) -> Path:
        """Create solar irradiance map."""
        fig, ax = plt.subplots(figsize=self.figure_size)
        
        # Plot irradiance data
        im = ax.imshow(irradiance_data, cmap='plasma', aspect='auto')
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Solar Irradiance (W/m²)', fontsize=12)
        
        # Set title and labels
        ax.set_title('Solar Irradiance Distribution', fontsize=16, fontweight='bold')
        ax.set_xlabel('Longitude Index', fontsize=12)
        ax.set_ylabel('Latitude Index', fontsize=12)
        
        # Add statistics
        mean_irradiance = np.nanmean(irradiance_data)
        max_irradiance = np.nanmax(irradiance_data)
        stats_text = f"Mean: {mean_irradiance:.1f} W/m²\nMax: {max_irradiance:.1f} W/m²"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, 
               fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.tight_layout()
        
        # Save map
        map_path = self.output_manager.get_file_path('solar_irradiance_map', 'png')
        plt.savefig(map_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        return map_path
    
    def _create_cloud_cover_map(self, cloud_data: np.ndarray, 
                              spatial_grid: Dict[str, Any]) -> Path:
        """Create cloud cover frequency map."""
        fig, ax = plt.subplots(figsize=self.figure_size)
        
        # Plot cloud frequency data
        im = ax.imshow(cloud_data, cmap='Blues_r', aspect='auto', vmin=0, vmax=1)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Cloud Cover Frequency', fontsize=12)
        
        # Set title and labels
        ax.set_title('Cloud Cover Frequency Distribution', fontsize=16, fontweight='bold')
        ax.set_xlabel('Longitude Index', fontsize=12)
        ax.set_ylabel('Latitude Index', fontsize=12)
        
        # Add statistics
        mean_cloud = np.nanmean(cloud_data)
        min_cloud = np.nanmin(cloud_data)
        stats_text = f"Mean: {mean_cloud:.2f}\nMin: {min_cloud:.2f}"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, 
               fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.tight_layout()
        
        # Save map
        map_path = self.output_manager.get_file_path('cloud_cover_map', 'png')
        plt.savefig(map_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        return map_path
    
    def _create_suitability_map(self, scores: np.ndarray, classifications: Dict[str, Any],
                              spatial_grid: Dict[str, Any]) -> Path:
        """Create basic suitability map."""
        fig, ax = plt.subplots(figsize=self.figure_size)
        
        # Plot suitability scores
        im = ax.imshow(scores, cmap='RdYlGn', aspect='auto', vmin=0, vmax=1)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Suitability Score', fontsize=12)
        
        # Set title and labels
        ax.set_title('Solar Installation Suitability Scores', fontsize=16, fontweight='bold')
        ax.set_xlabel('Longitude Index', fontsize=12)
        ax.set_ylabel('Latitude Index', fontsize=12)
        
        # Add statistics
        mean_score = np.nanmean(scores)
        max_score = np.nanmax(scores)
        stats_text = f"Mean: {mean_score:.2f}\nMax: {max_score:.2f}"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, 
               fontsize=10, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.tight_layout()
        
        # Save map
        map_path = self.output_manager.get_file_path('suitability_map', 'png')
        plt.savefig(map_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        return map_path
    
    def _generate_analysis_report(self, processing_data: Dict[str, Any],
                                analysis_data: Dict[str, Any],
                                validation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive analysis report."""
        report_content = self._create_analysis_report_content(
            processing_data, analysis_data, validation_data
        )
        
        # Save as HTML report
        html_path = self.output_manager.get_file_path('analysis_report', 'html', 
                                                     subdirectory='reports')
        with open(html_path, 'w') as f:
            f.write(report_content)
        
        # Also save as text report
        text_content = self._create_text_report(processing_data, analysis_data, validation_data)
        text_path = self.output_manager.get_file_path('analysis_report', 'txt',
                                                     subdirectory='reports')
        with open(text_path, 'w') as f:
            f.write(text_content)
        
        return {
            "analysis_report_html": str(html_path),
            "analysis_report_text": str(text_path)
        }
    
    def _create_analysis_report_content(self, processing_data: Dict[str, Any],
                                      analysis_data: Dict[str, Any],
                                      validation_data: Dict[str, Any]) -> str:
        """Create HTML analysis report content."""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Solar Energy Potential Analysis Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; }}
        h2 {{ color: #34495e; border-bottom: 1px solid #bdc3c7; }}
        .summary {{ background-color: #ecf0f1; padding: 15px; border-radius: 5px; }}
        .metric {{ margin: 10px 0; }}
        .highlight {{ background-color: #f39c12; color: white; padding: 5px; border-radius: 3px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #3498db; color: white; }}
    </style>
</head>
<body>
    <h1>Solar Energy Potential Analysis Report</h1>
    
    <div class="summary">
        <h2>Executive Summary</h2>
        <p>This report presents the results of a comprehensive solar energy potential analysis 
        for the study area using satellite-derived data and geospatial analysis techniques.</p>
        
        <div class="metric">
            <strong>Study Area:</strong> {self.output_manager.study_area_name}
        </div>
        <div class="metric">
            <strong>Analysis Date:</strong> {self.output_manager.timestamp}
        </div>
        <div class="metric">
            <strong>Temporal Range:</strong> {self.config.get('temporal_range', 'Not specified')}
        </div>
    </div>
    
    <h2>Data Processing Results</h2>
    {self._format_processing_results(processing_data)}
    
    <h2>Suitability Analysis Results</h2>
    {self._format_analysis_results(analysis_data)}
    
    <h2>Validation Results</h2>
    {self._format_validation_results(validation_data)}
    
    <h2>Recommendations</h2>
    {self._generate_recommendations(analysis_data)}
    
    <h2>Technical Details</h2>
    {self._format_technical_details()}
    
</body>
</html>
        """
        return html_content
    
    def _format_processing_results(self, processing_data: Dict[str, Any]) -> str:
        """Format processing results for HTML report."""
        if not processing_data:
            return "<p>No processing data available.</p>"
        
        irradiance = processing_data.get("solar_irradiance")
        cloud_freq = processing_data.get("cloud_frequency")
        
        content = "<table>"
        content += "<tr><th>Metric</th><th>Value</th><th>Unit</th></tr>"
        
        if irradiance is not None:
            content += f"<tr><td>Mean Solar Irradiance</td><td>{np.nanmean(irradiance):.1f}</td><td>W/m²</td></tr>"
            content += f"<tr><td>Max Solar Irradiance</td><td>{np.nanmax(irradiance):.1f}</td><td>W/m²</td></tr>"
            content += f"<tr><td>Min Solar Irradiance</td><td>{np.nanmin(irradiance):.1f}</td><td>W/m²</td></tr>"
        
        if cloud_freq is not None:
            content += f"<tr><td>Mean Cloud Frequency</td><td>{np.nanmean(cloud_freq):.2f}</td><td>fraction</td></tr>"
            content += f"<tr><td>Min Cloud Frequency</td><td>{np.nanmin(cloud_freq):.2f}</td><td>fraction</td></tr>"
        
        content += "</table>"
        return content
    
    def _format_analysis_results(self, analysis_data: Dict[str, Any]) -> str:
        """Format analysis results for HTML report."""
        if not analysis_data:
            return "<p>No analysis data available.</p>"
        
        stats = analysis_data.get("area_statistics", {})
        scores = analysis_data.get("suitability_scores")
        
        content = "<table>"
        content += "<tr><th>Suitability Category</th><th>Area (km²)</th><th>Percentage</th></tr>"
        
        for category in ["high", "medium", "low"]:
            area_key = f"{category}_suitability_area_km2"
            area = stats.get(area_key, 0)
            total_area = stats.get("total_area_km2", 1)
            percentage = (area / total_area) * 100 if total_area > 0 else 0
            
            content += f"<tr><td>{category.title()} Suitability</td><td>{area:.1f}</td><td>{percentage:.1f}%</td></tr>"
        
        content += "</table>"
        
        if scores is not None:
            content += f"<p><strong>Overall Statistics:</strong></p>"
            content += f"<ul>"
            content += f"<li>Mean Suitability Score: {np.nanmean(scores):.2f}</li>"
            content += f"<li>Maximum Suitability Score: {np.nanmax(scores):.2f}</li>"
            content += f"<li>Standard Deviation: {np.nanstd(scores):.2f}</li>"
            content += f"</ul>"
        
        return content
    
    def _format_validation_results(self, validation_data: Dict[str, Any]) -> str:
        """Format validation results for HTML report."""
        if not validation_data.get("reference_data_available", False):
            return "<p>No reference data available for validation.</p>"
        
        metrics = validation_data.get("validation_metrics", {})
        
        content = "<table>"
        content += "<tr><th>Validation Metric</th><th>Value</th><th>Interpretation</th></tr>"
        
        if "correlation" in metrics:
            corr = metrics["correlation"]
            interp = "Excellent" if corr > 0.8 else "Good" if corr > 0.6 else "Fair" if corr > 0.4 else "Poor"
            content += f"<tr><td>Correlation Coefficient</td><td>{corr:.3f}</td><td>{interp}</td></tr>"
        
        if "rmse" in metrics:
            rmse = metrics["rmse"]
            content += f"<tr><td>Root Mean Square Error</td><td>{rmse:.2f}</td><td>W/m²</td></tr>"
        
        if "bias" in metrics:
            bias = metrics["bias"]
            content += f"<tr><td>Mean Bias Error</td><td>{bias:.2f}</td><td>W/m²</td></tr>"
        
        content += "</table>"
        return content
    
    def _generate_recommendations(self, analysis_data: Dict[str, Any]) -> str:
        """Generate recommendations based on analysis results."""
        stats = analysis_data.get("area_statistics", {})
        high_area = stats.get("high_suitability_area_km2", 0)
        total_area = stats.get("total_area_km2", 1)
        high_percentage = (high_area / total_area) * 100 if total_area > 0 else 0
        
        recommendations = "<ul>"
        
        if high_percentage > 20:
            recommendations += "<li><span class='highlight'>Excellent potential</span>: Over 20% of the study area shows high suitability for solar installations.</li>"
        elif high_percentage > 10:
            recommendations += "<li><span class='highlight'>Good potential</span>: Significant areas (>10%) are highly suitable for solar development.</li>"
        else:
            recommendations += "<li>Limited high-suitability areas identified. Consider focusing on medium-suitability zones or exploring alternative renewable energy options.</li>"
        
        recommendations += "<li>Prioritize development in areas marked as 'High Suitability' in the final suitability map.</li>"
        recommendations += "<li>Consider seasonal variations in solar irradiance and cloud cover when planning installations.</li>"
        recommendations += "<li>Conduct detailed site surveys for the most promising locations identified in this analysis.</li>"
        recommendations += "<li>Integrate with local grid infrastructure planning and land use regulations.</li>"
        
        recommendations += "</ul>"
        return recommendations
    
    def _format_technical_details(self) -> str:
        """Format technical details for the report."""
        content = f"""
        <h3>Data Sources</h3>
        <ul>
            <li><strong>MODIS:</strong> MOD11A1 and MYD11A1 Land Surface Temperature datasets</li>
            <li><strong>Sentinel-2:</strong> Level-2A Surface Reflectance with s2cloudless cloud masking</li>
            <li><strong>Temporal Range:</strong> {self.config.get('temporal_range', 'Not specified')}</li>
        </ul>
        
        <h3>Processing Parameters</h3>
        <ul>
            <li><strong>Spatial Resolution:</strong> {self.config.get('processing_parameters', {}).get('spatial_resolution', 'Not specified')} meters</li>
            <li><strong>Cloud Threshold:</strong> {self.config.get('processing_parameters', {}).get('cloud_threshold', 'Not specified')}</li>
            <li><strong>Temporal Aggregation:</strong> {self.config.get('processing_parameters', {}).get('temporal_aggregation', 'Not specified')}</li>
        </ul>
        
        <h3>Scoring Weights</h3>
        <ul>
            <li><strong>Solar Irradiance:</strong> {self.config.get('scoring_weights', {}).get('solar_irradiance', 'Not specified')}</li>
            <li><strong>Cloud Frequency:</strong> {self.config.get('scoring_weights', {}).get('cloud_frequency', 'Not specified')}</li>
        </ul>
        """
        return content
    
    def _create_text_report(self, processing_data: Dict[str, Any],
                          analysis_data: Dict[str, Any],
                          validation_data: Dict[str, Any]) -> str:
        """Create text version of the analysis report."""
        content = f"""
SOLAR ENERGY POTENTIAL ANALYSIS REPORT
=====================================

Study Area: {self.output_manager.study_area_name}
Analysis Date: {self.output_manager.timestamp}
Temporal Range: {self.config.get('temporal_range', 'Not specified')}

EXECUTIVE SUMMARY
-----------------
This report presents the results of a comprehensive solar energy potential analysis
for the study area using satellite-derived data and geospatial analysis techniques.

DATA PROCESSING RESULTS
-----------------------
"""
        
        if processing_data:
            irradiance = processing_data.get("solar_irradiance")
            cloud_freq = processing_data.get("cloud_frequency")
            
            if irradiance is not None:
                content += f"Solar Irradiance Statistics:\n"
                content += f"  Mean: {np.nanmean(irradiance):.1f} W/m²\n"
                content += f"  Maximum: {np.nanmax(irradiance):.1f} W/m²\n"
                content += f"  Minimum: {np.nanmin(irradiance):.1f} W/m²\n\n"
            
            if cloud_freq is not None:
                content += f"Cloud Cover Statistics:\n"
                content += f"  Mean Frequency: {np.nanmean(cloud_freq):.2f}\n"
                content += f"  Minimum Frequency: {np.nanmin(cloud_freq):.2f}\n\n"
        
        content += "SUITABILITY ANALYSIS RESULTS\n"
        content += "----------------------------\n"
        
        if analysis_data:
            stats = analysis_data.get("area_statistics", {})
            for category in ["high", "medium", "low"]:
                area_key = f"{category}_suitability_area_km2"
                area = stats.get(area_key, 0)
                total_area = stats.get("total_area_km2", 1)
                percentage = (area / total_area) * 100 if total_area > 0 else 0
                content += f"{category.title()} Suitability: {area:.1f} km² ({percentage:.1f}%)\n"
        
        return content
    
    def _generate_statistics_report(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate detailed statistics report."""
        stats_data = {
            "analysis_timestamp": self.output_manager.timestamp,
            "study_area": self.output_manager.study_area_name,
            "area_statistics": analysis_data.get("area_statistics", {}),
            "scoring_weights": analysis_data.get("weights_used", {}),
            "configuration": self.config
        }
        
        # Save as JSON
        json_path = self.output_manager.get_file_path('statistics_report', 'json')
        with open(json_path, 'w') as f:
            json.dump(stats_data, f, indent=2, default=str)
        
        return {"statistics_report": str(json_path)}
    
    def _generate_validation_report(self, validation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate validation comparison report."""
        if not validation_data.get("reference_data_available", False):
            return {}
        
        # Create validation plots if metrics are available
        metrics = validation_data.get("validation_metrics", {})
        
        # Generate scatter plot
        fig, ax = plt.subplots(figsize=(8, 6))
        
        # This would need actual data points for a real scatter plot
        # For now, create a placeholder
        ax.text(0.5, 0.5, 'Validation scatter plot would be generated here\nwith actual computed vs reference data', 
               ha='center', va='center', transform=ax.transAxes)
        
        ax.set_title('Validation: Computed vs Reference Solar Irradiance')
        ax.set_xlabel('Reference Solar Irradiance (W/m²)')
        ax.set_ylabel('Computed Solar Irradiance (W/m²)')
        
        # Add metrics text
        if metrics:
            metrics_text = f"Correlation: {metrics.get('correlation', 'N/A'):.3f}\n"
            metrics_text += f"RMSE: {metrics.get('rmse', 'N/A'):.2f} W/m²\n"
            metrics_text += f"Bias: {metrics.get('bias', 'N/A'):.2f} W/m²"
            
            ax.text(0.05, 0.95, metrics_text, transform=ax.transAxes, 
                   verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.tight_layout()
        
        # Save validation plot
        validation_plot_path = self.output_manager.get_file_path(
            'validation_plot', 'png', subdirectory='validation'
        )
        plt.savefig(validation_plot_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        return {"validation_plot": str(validation_plot_path)}