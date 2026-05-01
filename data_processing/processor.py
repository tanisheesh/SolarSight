"""
Main data processing module with memory-efficient processing capabilities.

This module integrates all data processing components and provides memory-efficient
processing of large satellite datasets using chunked operations.
"""

import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

from config.config_manager import SystemConfiguration
from pipeline.memory_manager import MemoryManager
from utils.chunked_processing import ChunkedRasterProcessor, chunked_array_operation
from .data_loader import SatelliteDataLoader
from .solar_calculations import SolarCalculator
from .cloud_analysis import CloudAnalyzer
from .data_cleaning import DataCleaner

logger = logging.getLogger(__name__)


class DataProcessor:
    """
    Main data processor with memory-efficient processing capabilities.
    
    Coordinates all data processing operations including loading, solar calculations,
    cloud analysis, and data cleaning with automatic memory management.
    """
    
    def __init__(self, config: SystemConfiguration, memory_manager: Optional[MemoryManager] = None):
        """
        Initialize data processor.
        
        Args:
            config: System configuration
            memory_manager: Memory manager instance. If None, creates default.
        """
        self.config = config
        self.memory_manager = memory_manager or MemoryManager()
        
        # Initialize component processors
        self.data_loader = SatelliteDataLoader(config)
        self.solar_calculator = SolarCalculator(config)
        self.cloud_analyzer = CloudAnalyzer(config)
        self.data_cleaner = DataCleaner(config)
        self.chunked_processor = ChunkedRasterProcessor(self.memory_manager)
        
        logger.info("Data processor initialized with memory management")
    
    def load_satellite_data(self, 
                           modis_files: List[str], 
                           sentinel_files: List[str]) -> Dict[str, Any]:
        """
        Load satellite data files with memory-efficient processing.
        
        Args:
            modis_files: List of MODIS data file paths
            sentinel_files: List of Sentinel-2 data file paths
            
        Returns:
            Dictionary containing loaded satellite data
        """
        logger.info("Loading satellite data with memory management")
        
        with self.memory_manager.memory_monitor("satellite_data_loading"):
            # Load MODIS data
            logger.info(f"Loading {len(modis_files)} MODIS files")
            modis_data = {}
            
            for file_path in modis_files:
                file_key = Path(file_path).stem
                
                # Check memory before loading
                if not self.memory_manager.check_memory_usage():
                    logger.warning("High memory usage, clearing cache before loading")
                    self.memory_manager.clear_memory_cache()
                
                data = self.data_loader.load_modis_data(file_path)
                
                # Optimize data type to save memory
                if isinstance(data, np.ndarray):
                    data = self.memory_manager.optimize_array_dtype(data)
                
                modis_data[file_key] = data
            
            # Load Sentinel-2 data
            logger.info(f"Loading {len(sentinel_files)} Sentinel-2 files")
            sentinel_data = {}
            
            for file_path in sentinel_files:
                file_key = Path(file_path).stem
                
                # Check memory before loading
                if not self.memory_manager.check_memory_usage():
                    logger.warning("High memory usage, clearing cache before loading")
                    self.memory_manager.clear_memory_cache()
                
                data = self.data_loader.load_sentinel2_data(file_path)
                
                # Optimize data type to save memory
                if isinstance(data, np.ndarray):
                    data = self.memory_manager.optimize_array_dtype(data)
                
                sentinel_data[file_key] = data
        
        return {
            "modis": modis_data,
            "sentinel2": sentinel_data,
            "spatial_info": self.data_loader.get_spatial_info(),
            "temporal_info": self.data_loader.get_temporal_info()
        }
    
    @chunked_array_operation(chunk_size_mb=200)
    def calculate_solar_irradiance(self, satellite_data: Dict[str, Any]) -> np.ndarray:
        """
        Calculate solar irradiance from satellite data using chunked processing.
        
        Args:
            satellite_data: Dictionary containing satellite data
            
        Returns:
            Solar irradiance array
        """
        logger.info("Calculating solar irradiance with chunked processing")
        
        modis_data = satellite_data["modis"]
        
        # Extract relevant MODIS datasets
        lst_data = None
        for key, data in modis_data.items():
            if "LST" in key or "temperature" in key.lower():
                lst_data = data
                break
        
        if lst_data is None:
            raise ValueError("No land surface temperature data found in MODIS data")
        
        # Calculate solar irradiance using chunked processing
        with self.memory_manager.memory_monitor("solar_irradiance_calculation"):
            irradiance = self.solar_calculator.calculate_irradiance_from_lst(lst_data)
        
        return irradiance
    
    @chunked_array_operation(chunk_size_mb=150)
    def calculate_cloud_frequency(self, satellite_data: Dict[str, Any]) -> np.ndarray:
        """
        Calculate cloud cover frequency from Sentinel-2 data using chunked processing.
        
        Args:
            satellite_data: Dictionary containing satellite data
            
        Returns:
            Cloud frequency array
        """
        logger.info("Calculating cloud frequency with chunked processing")
        
        sentinel_data = satellite_data["sentinel2"]
        
        # Extract cloud probability data
        cloud_data = None
        for key, data in sentinel_data.items():
            if "cloud" in key.lower() or "probability" in key.lower():
                cloud_data = data
                break
        
        if cloud_data is None:
            raise ValueError("No cloud probability data found in Sentinel-2 data")
        
        # Calculate cloud frequency using chunked processing
        with self.memory_manager.memory_monitor("cloud_frequency_calculation"):
            cloud_frequency = self.cloud_analyzer.calculate_cloud_frequency(cloud_data)
        
        return cloud_frequency
    
    def clean_and_validate_data(self, 
                               irradiance_data: np.ndarray, 
                               cloud_data: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Clean and validate processed data with memory-efficient operations.
        
        Args:
            irradiance_data: Solar irradiance array
            cloud_data: Cloud frequency array
            
        Returns:
            Dictionary containing cleaned data and quality flags
        """
        logger.info("Cleaning and validating data")
        
        with self.memory_manager.memory_monitor("data_cleaning"):
            # Clean irradiance data
            cleaned_irradiance, irradiance_quality = self.data_cleaner.clean_irradiance_data(
                irradiance_data
            )
            
            # Clean cloud data
            cleaned_cloud, cloud_quality = self.data_cleaner.clean_cloud_data(cloud_data)
            
            # Combine quality flags
            combined_quality = self.data_cleaner.combine_quality_flags(
                irradiance_quality, cloud_quality
            )
            
            # Optimize data types
            cleaned_irradiance = self.memory_manager.optimize_array_dtype(cleaned_irradiance)
            cleaned_cloud = self.memory_manager.optimize_array_dtype(cleaned_cloud)
        
        return {
            "irradiance": cleaned_irradiance,
            "cloud_frequency": cleaned_cloud,
            "quality_flags": combined_quality,
            "spatial_info": self.data_loader.get_spatial_info()
        }
    
    def process_large_dataset(self, 
                             input_files: Dict[str, List[str]],
                             output_dir: str,
                             chunk_processing: bool = True) -> Dict[str, Any]:
        """
        Process large datasets with automatic chunking and memory management.
        
        Args:
            input_files: Dictionary with 'modis' and 'sentinel2' file lists
            output_dir: Output directory for processed data
            chunk_processing: Whether to use chunked processing
            
        Returns:
            Dictionary containing processing results and statistics
        """
        logger.info("Processing large dataset with memory management")
        
        # Get memory report before processing
        initial_memory = self.memory_manager.get_memory_report()
        logger.info(f"Initial memory usage: {initial_memory['process_memory']['current_gb']:.1f}GB")
        
        results = {}
        
        try:
            # Load data
            satellite_data = self.load_satellite_data(
                input_files.get("modis", []),
                input_files.get("sentinel2", [])
            )
            results["data_loading"] = "completed"
            
            # Calculate solar irradiance
            if chunk_processing:
                irradiance = self.calculate_solar_irradiance(satellite_data)
            else:
                with self.memory_manager.memory_monitor("solar_irradiance_calculation"):
                    modis_data = list(satellite_data["modis"].values())[0]
                    irradiance = self.solar_calculator.calculate_irradiance_from_lst(modis_data)
            
            results["solar_calculation"] = "completed"
            
            # Calculate cloud frequency
            if chunk_processing:
                cloud_frequency = self.calculate_cloud_frequency(satellite_data)
            else:
                with self.memory_manager.memory_monitor("cloud_frequency_calculation"):
                    sentinel_data = list(satellite_data["sentinel2"].values())[0]
                    cloud_frequency = self.cloud_analyzer.calculate_cloud_frequency(sentinel_data)
            
            results["cloud_analysis"] = "completed"
            
            # Clean and validate data
            cleaned_data = self.clean_and_validate_data(irradiance, cloud_frequency)
            results["data_cleaning"] = "completed"
            
            # Save processed data
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Save arrays as compressed numpy files
            np.savez_compressed(
                output_path / "processed_data.npz",
                irradiance=cleaned_data["irradiance"],
                cloud_frequency=cleaned_data["cloud_frequency"],
                quality_flags=cleaned_data["quality_flags"]
            )
            
            results["output_files"] = [str(output_path / "processed_data.npz")]
            results["processing_status"] = "completed"
            
        except Exception as e:
            logger.error(f"Dataset processing failed: {e}", exc_info=True)
            results["processing_status"] = "failed"
            results["error"] = str(e)
        
        finally:
            # Get final memory report
            final_memory = self.memory_manager.get_memory_report()
            results["memory_usage"] = {
                "initial_gb": initial_memory["process_memory"]["current_gb"],
                "final_gb": final_memory["process_memory"]["current_gb"],
                "peak_usage_gb": final_memory["process_memory"]["current_gb"]
            }
            
            # Clear memory cache
            self.memory_manager.clear_memory_cache()
        
        return results
    
    def get_processing_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive processing statistics.
        
        Returns:
            Dictionary with processing and memory statistics
        """
        return {
            "memory_report": self.memory_manager.get_memory_report(),
            "data_loader_stats": self.data_loader.get_statistics(),
            "solar_calculator_stats": self.solar_calculator.get_statistics(),
            "cloud_analyzer_stats": self.cloud_analyzer.get_statistics(),
            "data_cleaner_stats": self.data_cleaner.get_statistics()
        }