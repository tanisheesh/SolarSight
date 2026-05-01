"""
Output directory management and file organization for the Solar Energy Mapping System.

This module provides structured output directory creation, file naming conventions,
and metadata management for reproducible research outputs.
"""

import os
import json
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import logging

logger = logging.getLogger(__name__)


class OutputManager:
    """
    Manages structured output directory creation and file organization.
    
    Provides consistent directory structure, file naming conventions,
    and metadata preservation for all pipeline outputs.
    """
    
    def __init__(self, base_output_dir: str = "outputs", 
                 study_area_name: Optional[str] = None,
                 timestamp: Optional[str] = None):
        """
        Initialize output manager.
        
        Args:
            base_output_dir: Base directory for all outputs
            study_area_name: Name of the study area for organization
            timestamp: Timestamp for this analysis run (auto-generated if None)
        """
        self.base_output_dir = Path(base_output_dir)
        self.study_area_name = study_area_name or "default_study_area"
        self.timestamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create run-specific directory
        self.run_dir = self.base_output_dir / f"{self.study_area_name}_{self.timestamp}"
        
        # Define standard directory structure
        self.directories = {
            'base': self.run_dir,
            'data': self.run_dir / 'data',
            'maps': self.run_dir / 'maps',
            'reports': self.run_dir / 'reports',
            'validation': self.run_dir / 'validation',
            'metadata': self.run_dir / 'metadata',
            'logs': self.run_dir / 'logs'
        }
        
        # File naming conventions
        self.file_patterns = {
            'solar_irradiance_map': 'solar_irradiance_{study_area}_{timestamp}.{ext}',
            'cloud_cover_map': 'cloud_cover_{study_area}_{timestamp}.{ext}',
            'suitability_map': 'suitability_{study_area}_{timestamp}.{ext}',
            'final_suitability_map': 'final_suitability_{study_area}_{timestamp}.{ext}',
            'validation_report': 'validation_report_{study_area}_{timestamp}.{ext}',
            'validation_plot': 'validation_plot_{study_area}_{timestamp}.{ext}',
            'pipeline_summary': 'pipeline_summary_{study_area}_{timestamp}.{ext}',
            'configuration': 'configuration_{study_area}_{timestamp}.{ext}',
            'metadata': 'metadata_{study_area}_{timestamp}.{ext}',
            'data_export': 'data_{study_area}_{timestamp}.{ext}',
            'analysis_report': 'analysis_report_{study_area}_{timestamp}.{ext}',
            'statistics_report': 'statistics_report_{study_area}_{timestamp}.{ext}'
        }
        
        logger.info(f"Output manager initialized for run: {self.run_dir}")
    
    def create_directory_structure(self) -> Dict[str, Path]:
        """
        Create the complete directory structure for outputs.
        
        Returns:
            Dictionary mapping directory names to their paths
        """
        created_dirs = {}
        
        for dir_name, dir_path in self.directories.items():
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                created_dirs[dir_name] = dir_path
                logger.debug(f"Created directory: {dir_path}")
            except Exception as e:
                logger.error(f"Failed to create directory {dir_path}: {e}")
                raise
        
        # Create subdirectories for specific output types
        subdirs = {
            'maps/high_resolution': self.directories['maps'] / 'high_resolution',
            'maps/thumbnails': self.directories['maps'] / 'thumbnails',
            'data/raw': self.directories['data'] / 'raw',
            'data/processed': self.directories['data'] / 'processed',
            'reports/figures': self.directories['reports'] / 'figures',
            'validation/comparison_plots': self.directories['validation'] / 'comparison_plots'
        }
        
        for subdir_name, subdir_path in subdirs.items():
            try:
                subdir_path.mkdir(parents=True, exist_ok=True)
                created_dirs[subdir_name] = subdir_path
                logger.debug(f"Created subdirectory: {subdir_path}")
            except Exception as e:
                logger.error(f"Failed to create subdirectory {subdir_path}: {e}")
                raise
        
        logger.info(f"Created {len(created_dirs)} directories and subdirectories")
        return created_dirs
    
    def get_file_path(self, file_type: str, extension: str = 'png', 
                      custom_name: Optional[str] = None,
                      subdirectory: Optional[str] = None) -> Path:
        """
        Generate standardized file path for a given file type.
        
        Args:
            file_type: Type of file (must match file_patterns keys)
            extension: File extension without dot
            custom_name: Custom filename (overrides pattern)
            subdirectory: Subdirectory within the appropriate base directory
            
        Returns:
            Complete file path following naming conventions
        """
        if custom_name:
            filename = f"{custom_name}.{extension}"
        else:
            if file_type not in self.file_patterns:
                raise ValueError(f"Unknown file type: {file_type}")
            
            pattern = self.file_patterns[file_type]
            filename = pattern.format(
                study_area=self.study_area_name,
                timestamp=self.timestamp,
                ext=extension
            )
        
        # Determine base directory based on file type
        if file_type.endswith('_map'):
            base_dir = self.directories['maps']
        elif file_type.endswith('_report'):
            base_dir = self.directories['reports']
        elif file_type in ['validation_report']:
            base_dir = self.directories['validation']
        elif file_type in ['configuration', 'metadata', 'pipeline_summary']:
            base_dir = self.directories['metadata']
        elif file_type.startswith('data_'):
            base_dir = self.directories['data']
        else:
            base_dir = self.directories['base']
        
        # Add subdirectory if specified
        if subdirectory:
            base_dir = base_dir / subdirectory
            base_dir.mkdir(parents=True, exist_ok=True)
        
        return base_dir / filename
    
    def save_metadata(self, metadata: Dict[str, Any], 
                      filename: Optional[str] = None) -> Path:
        """
        Save metadata information to a JSON file.
        
        Args:
            metadata: Dictionary containing metadata information
            filename: Custom filename (optional)
            
        Returns:
            Path to saved metadata file
        """
        if filename:
            filepath = self.directories['metadata'] / f"{filename}.json"
        else:
            filepath = self.get_file_path('metadata', 'json')
        
        # Add standard metadata fields
        enhanced_metadata = {
            'creation_timestamp': datetime.now().isoformat(),
            'study_area_name': self.study_area_name,
            'run_timestamp': self.timestamp,
            'output_directory': str(self.run_dir),
            **metadata
        }
        
        try:
            with open(filepath, 'w') as f:
                json.dump(enhanced_metadata, f, indent=2, default=str)
            
            logger.info(f"Metadata saved to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")
            raise
    
    def save_configuration(self, config: Dict[str, Any]) -> Path:
        """
        Save pipeline configuration for reproducibility.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Path to saved configuration file
        """
        filepath = self.get_file_path('configuration', 'yaml')
        
        try:
            with open(filepath, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, indent=2)
            
            logger.info(f"Configuration saved to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            raise
    
    def create_file_manifest(self) -> Path:
        """
        Create a manifest file listing all generated outputs.
        
        Returns:
            Path to the manifest file
        """
        manifest = {
            'run_info': {
                'study_area': self.study_area_name,
                'timestamp': self.timestamp,
                'output_directory': str(self.run_dir)
            },
            'directory_structure': {
                name: str(path) for name, path in self.directories.items()
            },
            'generated_files': {}
        }
        
        # Scan directories for generated files
        for dir_name, dir_path in self.directories.items():
            if dir_path.exists():
                files = []
                for file_path in dir_path.rglob('*'):
                    if file_path.is_file():
                        files.append({
                            'name': file_path.name,
                            'path': str(file_path.relative_to(self.run_dir)),
                            'size_bytes': file_path.stat().st_size,
                            'modified': datetime.fromtimestamp(
                                file_path.stat().st_mtime
                            ).isoformat()
                        })
                manifest['generated_files'][dir_name] = files
        
        # Save manifest
        manifest_path = self.run_dir / 'file_manifest.json'
        try:
            with open(manifest_path, 'w') as f:
                json.dump(manifest, f, indent=2)
            
            logger.info(f"File manifest created: {manifest_path}")
            return manifest_path
            
        except Exception as e:
            logger.error(f"Failed to create file manifest: {e}")
            raise
    
    def get_output_summary(self) -> Dict[str, Any]:
        """
        Get summary of all outputs in this run.
        
        Returns:
            Dictionary containing output summary information
        """
        summary = {
            'run_info': {
                'study_area': self.study_area_name,
                'timestamp': self.timestamp,
                'output_directory': str(self.run_dir)
            },
            'directories': {},
            'file_counts': {},
            'total_size_mb': 0
        }
        
        total_size = 0
        for dir_name, dir_path in self.directories.items():
            if dir_path.exists():
                files = list(dir_path.rglob('*'))
                file_count = len([f for f in files if f.is_file()])
                dir_size = sum(f.stat().st_size for f in files if f.is_file())
                
                summary['directories'][dir_name] = str(dir_path)
                summary['file_counts'][dir_name] = file_count
                total_size += dir_size
        
        summary['total_size_mb'] = round(total_size / (1024 * 1024), 2)
        
        return summary
    
    def cleanup_empty_directories(self) -> List[str]:
        """
        Remove empty directories from the output structure.
        
        Returns:
            List of removed directory paths
        """
        removed_dirs = []
        
        # Check directories in reverse order (deepest first)
        for dir_name, dir_path in reversed(list(self.directories.items())):
            if dir_path.exists() and not any(dir_path.iterdir()):
                try:
                    dir_path.rmdir()
                    removed_dirs.append(str(dir_path))
                    logger.debug(f"Removed empty directory: {dir_path}")
                except Exception as e:
                    logger.warning(f"Could not remove empty directory {dir_path}: {e}")
        
        if removed_dirs:
            logger.info(f"Cleaned up {len(removed_dirs)} empty directories")
        
        return removed_dirs
    
    @classmethod
    def from_config(cls, config: Dict[str, Any], 
                    study_area_name: Optional[str] = None) -> 'OutputManager':
        """
        Create OutputManager from configuration dictionary.
        
        Args:
            config: Configuration dictionary
            study_area_name: Override study area name
            
        Returns:
            Configured OutputManager instance
        """
        output_settings = config.get('output_settings', {})
        base_dir = output_settings.get('base_dir', 'outputs')
        
        # Extract study area name from bounds if not provided
        if not study_area_name and 'study_area_bounds' in config:
            bounds = config['study_area_bounds']
            study_area_name = f"area_{bounds[0]:.1f}_{bounds[1]:.1f}_{bounds[2]:.1f}_{bounds[3]:.1f}"
        
        return cls(
            base_output_dir=base_dir,
            study_area_name=study_area_name
        )


def create_readme_file(output_dir: Path, config: Dict[str, Any], 
                      summary: Dict[str, Any]) -> Path:
    """
    Create a README file explaining the output structure and contents.
    
    Args:
        output_dir: Output directory path
        config: Pipeline configuration
        summary: Output summary information
        
    Returns:
        Path to created README file
    """
    readme_content = f"""# Solar Energy Potential Mapping - Analysis Results

## Analysis Information

- **Study Area**: {summary['run_info']['study_area']}
- **Analysis Date**: {summary['run_info']['timestamp']}
- **Output Directory**: {summary['run_info']['output_directory']}

## Study Area Configuration

- **Geographic Bounds**: {config.get('study_area_bounds', 'Not specified')}
- **Temporal Range**: {config.get('temporal_range', 'Not specified')}
- **Spatial Resolution**: {config.get('processing_parameters', {}).get('spatial_resolution', 'Not specified')} meters

## Directory Structure

### `/data/`
Contains processed satellite data and derived metrics:
- `raw/` - Raw satellite data exports from Google Earth Engine
- `processed/` - Cleaned and processed solar irradiance and cloud cover data

### `/maps/`
Generated visualization maps:
- `high_resolution/` - High-resolution maps for publication
- `thumbnails/` - Quick preview thumbnails
- Solar irradiance maps showing energy potential
- Cloud cover frequency maps
- Final suitability assessment maps

### `/reports/`
Analysis reports and documentation:
- `figures/` - Additional analysis figures and charts
- Statistical summaries and area calculations
- Processing logs and quality assessments

### `/validation/`
Validation results and comparison with reference data:
- `comparison_plots/` - Validation scatter plots and comparisons
- Statistical validation metrics (RMSE, correlation, bias)
- Accuracy assessment reports

### `/metadata/`
Configuration and metadata files:
- Pipeline configuration used for this analysis
- Processing metadata and parameters
- File manifest and output inventory

### `/logs/`
Processing logs and execution records

## Key Output Files

- **Final Suitability Map**: `maps/final_suitability_*.png` - Main result showing optimal solar installation zones
- **Pipeline Summary**: `metadata/pipeline_summary_*.json` - Complete analysis summary
- **Validation Report**: `validation/validation_report_*.html` - Accuracy assessment results
- **Configuration**: `metadata/configuration_*.yaml` - Reproducible analysis parameters

## File Naming Convention

All files follow the pattern: `{{type}}_{{study_area}}_{{timestamp}}.{{extension}}`

- `type`: File type (e.g., solar_irradiance, suitability)
- `study_area`: Study area identifier
- `timestamp`: Analysis run timestamp (YYYYMMDD_HHMMSS)
- `extension`: File format (png, json, yaml, etc.)

## Reproducibility

To reproduce this analysis:
1. Use the configuration file in `metadata/configuration_*.yaml`
2. Run the pipeline with: `python main.py --config metadata/configuration_*.yaml`
3. Ensure the same temporal range and study area bounds

## Data Sources

- **MODIS**: MOD11A1 and MYD11A1 Land Surface Temperature
- **Sentinel-2**: Level-2A Surface Reflectance with cloud masking
- **Reference Data**: {config.get('validation_settings', {}).get('reference_source', 'None specified')}

## Analysis Summary

- **Total Output Size**: {summary.get('total_size_mb', 0)} MB
- **Number of Maps Generated**: {summary.get('file_counts', {}).get('maps', 0)}
- **Validation Data Available**: {'Yes' if config.get('output_settings', {}).get('include_validation', False) else 'No'}

## Contact

For questions about this analysis or the Solar Energy Potential Mapping System,
please refer to the project documentation or contact the development team.

Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    readme_path = output_dir / 'README.md'
    try:
        with open(readme_path, 'w') as f:
            f.write(readme_content)
        
        logger.info(f"README file created: {readme_path}")
        return readme_path
        
    except Exception as e:
        logger.error(f"Failed to create README file: {e}")
        raise