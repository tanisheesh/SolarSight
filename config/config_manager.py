"""
Configuration management system for the Solar Energy Mapping System.

This module provides centralized configuration management for study areas,
processing parameters, and system settings.
"""

import json
import yaml
import os
from typing import Dict, Any, Tuple, Optional
from datetime import datetime
import logging


class SystemConfiguration:
    """System configuration and parameters management."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_path: Path to configuration file (JSON or YAML)
        """
        self.study_area_bounds: Optional[Tuple[float, float, float, float]] = None
        self.temporal_range: Optional[Tuple[str, str]] = None
        self.processing_parameters: Dict[str, Any] = {}
        self.scoring_weights: Dict[str, float] = {}
        self.output_settings: Dict[str, Any] = {}
        
        # Set default configuration
        self._set_defaults()
        
        # Load from file if provided
        if config_path:
            self.load_from_file(config_path)
    
    def _set_defaults(self):
        """Set default configuration values."""
        # Default study area (example: Delhi region)
        self.study_area_bounds = (28.4, 28.9, 76.8, 77.5)  # (min_lat, max_lat, min_lon, max_lon)
        
        # Default temporal range (1 year)
        self.temporal_range = ("2023-01-01", "2023-12-31")
        
        # Default processing parameters
        self.processing_parameters = {
            "spatial_resolution": 1000,  # meters
            "cloud_threshold": 0.3,      # cloud probability threshold
            "quality_flags": ["clear", "water"],  # acceptable quality flags
            "temporal_aggregation": "monthly",    # aggregation period
            "missing_data_threshold": 0.2,       # max fraction of missing data
            "outlier_detection": True,            # enable outlier detection
            "smoothing_kernel_size": 3            # spatial smoothing kernel
        }
        
        # Default scoring weights
        self.scoring_weights = {
            "solar_irradiance": 0.7,    # weight for solar irradiance
            "cloud_frequency": 0.3      # weight for cloud cover frequency
        }
        
        # Default output settings
        self.output_settings = {
            "base_dir": "outputs",       # base output directory
            "map_resolution": 300,       # DPI for map exports
            "image_format": "png",       # output image format
            "include_validation": True,   # include validation reports
            "create_summary": True,      # create analysis summary
            "coordinate_system": "EPSG:4326",  # output coordinate system
            "color_scheme": "viridis"    # default color scheme for maps
        }
        
        # Optional study area settings
        self.study_area_name = None
        self.description = None
        self.expected_irradiance_range = None
        self.climate_zone = None
    
    def load_from_file(self, config_path: str):
        """
        Load configuration from JSON or YAML file.
        
        Args:
            config_path: Path to configuration file
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config file format is invalid
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        try:
            with open(config_path, 'r') as f:
                if config_path.endswith('.json'):
                    config_data = json.load(f)
                elif config_path.endswith(('.yml', '.yaml')):
                    config_data = yaml.safe_load(f)
                else:
                    raise ValueError("Configuration file must be JSON or YAML format")
            
            # Update configuration with loaded data
            self._update_from_dict(config_data)
            
            logging.info(f"Configuration loaded from {config_path}")
            
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            raise ValueError(f"Invalid configuration file format: {e}")
    
    def save_to_file(self, config_path: str):
        """
        Save current configuration to file.
        
        Args:
            config_path: Path where to save configuration
        """
        config_data = self.to_dict()
        
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        
        with open(config_path, 'w') as f:
            if config_path.endswith('.json'):
                json.dump(config_data, f, indent=2)
            elif config_path.endswith(('.yml', '.yaml')):
                yaml.dump(config_data, f, default_flow_style=False, indent=2)
            else:
                raise ValueError("Configuration file must be JSON or YAML format")
        
        logging.info(f"Configuration saved to {config_path}")
    
    def _update_from_dict(self, config_data: Dict[str, Any]):
        """Update configuration from dictionary."""
        if 'study_area_bounds' in config_data:
            bounds = config_data['study_area_bounds']
            if isinstance(bounds, list) and len(bounds) == 4:
                self.study_area_bounds = tuple(bounds)
        
        if 'temporal_range' in config_data:
            temporal = config_data['temporal_range']
            if isinstance(temporal, list) and len(temporal) == 2:
                self.temporal_range = tuple(temporal)
        
        if 'processing_parameters' in config_data:
            self.processing_parameters.update(config_data['processing_parameters'])
        
        if 'scoring_weights' in config_data:
            self.scoring_weights.update(config_data['scoring_weights'])
        
        if 'output_settings' in config_data:
            self.output_settings.update(config_data['output_settings'])
        
        # Update optional study area settings
        if 'study_area_name' in config_data:
            self.study_area_name = config_data['study_area_name']
        
        if 'description' in config_data:
            self.description = config_data['description']
        
        if 'expected_irradiance_range' in config_data:
            self.expected_irradiance_range = config_data['expected_irradiance_range']
        
        if 'climate_zone' in config_data:
            self.climate_zone = config_data['climate_zone']
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        config_dict = {
            'study_area_bounds': list(self.study_area_bounds) if self.study_area_bounds else None,
            'temporal_range': list(self.temporal_range) if self.temporal_range else None,
            'processing_parameters': self.processing_parameters,
            'scoring_weights': self.scoring_weights,
            'output_settings': self.output_settings
        }
        
        # Add optional fields if they exist
        if self.study_area_name:
            config_dict['study_area_name'] = self.study_area_name
        
        if self.description:
            config_dict['description'] = self.description
        
        if self.expected_irradiance_range:
            config_dict['expected_irradiance_range'] = self.expected_irradiance_range
        
        if self.climate_zone:
            config_dict['climate_zone'] = self.climate_zone
        
        return config_dict
    
    def validate_configuration(self) -> bool:
        """
        Validate configuration parameters.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        try:
            # Validate study area bounds
            if self.study_area_bounds:
                min_lat, max_lat, min_lon, max_lon = self.study_area_bounds
                if not (-90 <= min_lat < max_lat <= 90):
                    logging.error("Invalid latitude bounds")
                    return False
                if not (-180 <= min_lon < max_lon <= 180):
                    logging.error("Invalid longitude bounds")
                    return False
            
            # Validate temporal range
            if self.temporal_range:
                start_date, end_date = self.temporal_range
                try:
                    start = datetime.strptime(start_date, "%Y-%m-%d")
                    end = datetime.strptime(end_date, "%Y-%m-%d")
                    if start >= end:
                        logging.error("Start date must be before end date")
                        return False
                except ValueError:
                    logging.error("Invalid date format. Use YYYY-MM-DD")
                    return False
            
            # Validate scoring weights
            if self.scoring_weights:
                total_weight = sum(self.scoring_weights.values())
                if abs(total_weight - 1.0) > 0.001:
                    logging.error(f"Scoring weights must sum to 1.0, got {total_weight}")
                    return False
            
            # Validate processing parameters
            if 'spatial_resolution' in self.processing_parameters:
                if self.processing_parameters['spatial_resolution'] <= 0:
                    logging.error("Spatial resolution must be positive")
                    return False
            
            if 'cloud_threshold' in self.processing_parameters:
                threshold = self.processing_parameters['cloud_threshold']
                if not (0 <= threshold <= 1):
                    logging.error("Cloud threshold must be between 0 and 1")
                    return False
            
            logging.info("Configuration validation passed")
            return True
            
        except Exception as e:
            logging.error(f"Configuration validation failed: {e}")
            return False
    
    def get_study_area_info(self) -> Dict[str, Any]:
        """Get formatted study area information."""
        if not self.study_area_bounds:
            return {}
        
        min_lat, max_lat, min_lon, max_lon = self.study_area_bounds
        
        return {
            'bounds': {
                'min_latitude': min_lat,
                'max_latitude': max_lat,
                'min_longitude': min_lon,
                'max_longitude': max_lon
            },
            'center': {
                'latitude': (min_lat + max_lat) / 2,
                'longitude': (min_lon + max_lon) / 2
            },
            'area_degrees': (max_lat - min_lat) * (max_lon - min_lon)
        }
    
    def create_example_config(self, output_path: str):
        """
        Create an example configuration file for India study area.
        
        Args:
            output_path: Path where to save example configuration
        """
        example_config = {
            'study_area_bounds': [20.0, 30.0, 70.0, 85.0],  # Northern India region
            'temporal_range': ['2023-01-01', '2023-12-31'],
            'processing_parameters': {
                'spatial_resolution': 1000,
                'cloud_threshold': 0.3,
                'quality_flags': ['clear', 'water'],
                'temporal_aggregation': 'monthly',
                'missing_data_threshold': 0.2,
                'outlier_detection': True,
                'smoothing_kernel_size': 3
            },
            'scoring_weights': {
                'solar_irradiance': 0.7,
                'cloud_frequency': 0.3
            },
            'output_settings': {
                'base_dir': 'outputs',
                'map_resolution': 300,
                'image_format': 'png',
                'include_validation': True,
                'create_summary': True,
                'coordinate_system': 'EPSG:4326',
                'color_scheme': 'viridis'
            },
            'study_area_name': 'northern_india',
            'description': 'Solar potential analysis for Northern India region - mixed climate zones',
            'expected_irradiance_range': [500, 1000],
            'climate_zone': 'mixed_subtropical'
        }
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            if output_path.endswith('.json'):
                json.dump(example_config, f, indent=2)
            else:
                yaml.dump(example_config, f, default_flow_style=False, indent=2)
        
        logging.info(f"Example configuration created at {output_path}")


def load_config(config_path: Optional[str] = None) -> SystemConfiguration:
    """
    Convenience function to load system configuration.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        SystemConfiguration instance
    """
    return SystemConfiguration(config_path)