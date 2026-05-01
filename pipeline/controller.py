"""
Main pipeline controller for the Solar Energy Potential Mapping System.

This module provides the central orchestration logic for executing the complete
analysis pipeline with dependency management and error handling.
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import logging

from config.config_manager import SystemConfiguration
from .progress_tracker import ProgressTracker, TaskStatus
from .memory_manager import MemoryManager
from utils.output_manager import OutputManager, create_readme_file
from utils.comprehensive_output_generator import ComprehensiveOutputGenerator

logger = logging.getLogger(__name__)


class PipelineController:
    """
    Main controller for orchestrating the solar energy mapping pipeline.
    
    Manages sequential execution of pipeline modules with dependency checking,
    progress tracking, and error handling.
    """
    
    def __init__(self, config: SystemConfiguration):
        """
        Initialize the pipeline controller.
        
        Args:
            config: System configuration object
        """
        self.config = config
        self.progress_tracker = ProgressTracker()
        self.memory_manager = MemoryManager()
        self.results: Dict[str, Any] = {}
        
        # Initialize output manager
        study_area_name = self._extract_study_area_name()
        self.output_manager = OutputManager.from_config(
            config.to_dict(), 
            study_area_name=study_area_name
        )
        
        self._setup_pipeline_tasks()
    
    def _setup_pipeline_tasks(self) -> None:
        """Define pipeline tasks and their dependencies."""
        
        # Define all pipeline tasks with dependencies
        tasks = [
            {
                "name": "data_extraction",
                "description": "Extract satellite data from Google Earth Engine",
                "dependencies": []
            },
            {
                "name": "data_processing", 
                "description": "Process raw satellite data into solar metrics",
                "dependencies": ["data_extraction"]
            },
            {
                "name": "suitability_analysis",
                "description": "Analyze solar installation suitability",
                "dependencies": ["data_processing"]
            },
            {
                "name": "visualization",
                "description": "Generate maps and visualizations",
                "dependencies": ["suitability_analysis"]
            },
            {
                "name": "validation",
                "description": "Validate results against reference data",
                "dependencies": ["data_processing"]
            },
            {
                "name": "output_generation",
                "description": "Generate final outputs and reports",
                "dependencies": ["visualization", "validation"]
            }
        ]
        
        # Add tasks to progress tracker
        for task in tasks:
            self.progress_tracker.add_task(
                name=task["name"],
                description=task["description"],
                dependencies=task["dependencies"]
            )
        
        logger.info(f"Initialized pipeline with {len(tasks)} tasks")
    
    def execute_pipeline(self, 
                         skip_validation: bool = False,
                         memory_limit_gb: Optional[float] = None) -> Dict[str, Any]:
        """
        Execute the complete pipeline.
        
        Args:
            skip_validation: Whether to skip validation step
            memory_limit_gb: Memory limit in GB for processing
            
        Returns:
            Dictionary containing execution results and statistics
            
        Raises:
            RuntimeError: If pipeline execution fails
        """
        logger.info("Starting pipeline execution")
        
        # Configure memory management
        if memory_limit_gb:
            self.memory_manager.set_memory_limit(memory_limit_gb)
        
        # Create structured output directories
        self._create_output_directories()
        
        try:
            # Execute tasks in dependency order
            while not self.progress_tracker.is_pipeline_complete():
                ready_tasks = self.progress_tracker.get_ready_tasks()
                
                if not ready_tasks:
                    if self.progress_tracker.has_failed_tasks():
                        failed_tasks = self.progress_tracker.get_failed_tasks()
                        error_msg = f"Pipeline failed due to task failures: {[t.name for t in failed_tasks]}"
                        logger.error(error_msg)
                        raise RuntimeError(error_msg)
                    else:
                        # No ready tasks and no failures - should not happen
                        logger.error("No ready tasks found but pipeline not complete")
                        break
                
                # Execute ready tasks (sequential execution for now)
                for task_name in ready_tasks:
                    if skip_validation and task_name == "validation":
                        self.progress_tracker.skip_task(task_name, "Validation skipped by user")
                        continue
                    
                    success = self._execute_task(task_name)
                    if not success:
                        break
            
            # Generate execution summary
            summary = self.progress_tracker.get_execution_summary()
            
            if self.progress_tracker.has_failed_tasks():
                logger.error("Pipeline completed with failures")
                summary["status"] = "failed"
            else:
                logger.info("Pipeline completed successfully")
                summary["status"] = "completed"
            
            summary["results"] = self.results
            return summary
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}", exc_info=True)
            raise RuntimeError(f"Pipeline execution failed: {e}") from e
    
    def _execute_task(self, task_name: str) -> bool:
        """
        Execute a single pipeline task.
        
        Args:
            task_name: Name of the task to execute
            
        Returns:
            True if task completed successfully, False otherwise
        """
        logger.info(f"Executing task: {task_name}")
        
        try:
            self.progress_tracker.start_task(task_name)
            
            # Execute the appropriate task function
            if task_name == "data_extraction":
                result = self._execute_data_extraction()
            elif task_name == "data_processing":
                result = self._execute_data_processing()
            elif task_name == "suitability_analysis":
                result = self._execute_suitability_analysis()
            elif task_name == "visualization":
                result = self._execute_visualization()
            elif task_name == "validation":
                result = self._execute_validation()
            elif task_name == "output_generation":
                result = self._execute_output_generation()
            else:
                raise ValueError(f"Unknown task: {task_name}")
            
            # Store results
            self.results[task_name] = result
            
            self.progress_tracker.complete_task(task_name, success=True)
            return True
            
        except Exception as e:
            error_msg = f"Task '{task_name}' failed: {e}"
            logger.error(error_msg, exc_info=True)
            self.progress_tracker.complete_task(task_name, success=False, error_message=str(e))
            return False
    
    def _execute_data_extraction(self) -> Dict[str, Any]:
        """Execute data extraction task."""
        from data_extraction.gee_extractor import GEEExtractor
        
        logger.info("Starting data extraction from Google Earth Engine")
        
        extractor = GEEExtractor()
        
        # Update progress
        self.progress_tracker.update_progress("data_extraction", 0.1)
        
        # Authenticate with GEE
        extractor.authenticate()
        self.progress_tracker.update_progress("data_extraction", 0.2)
        
        # Define study area
        bounds = self.config.study_area_bounds
        study_area = extractor.define_study_area(bounds)
        self.progress_tracker.update_progress("data_extraction", 0.3)
        
        # Extract MODIS data
        logger.info("Extracting MODIS data")
        modis_data = extractor.fetch_modis_data(
            study_area=study_area,
            start_date=self.config.temporal_range[0],
            end_date=self.config.temporal_range[1]
        )
        self.progress_tracker.update_progress("data_extraction", 0.6)
        
        # Extract Sentinel-2 data
        logger.info("Extracting Sentinel-2 data")
        sentinel_data = extractor.fetch_sentinel2_data(
            study_area=study_area,
            start_date=self.config.temporal_range[0],
            end_date=self.config.temporal_range[1]
        )
        self.progress_tracker.update_progress("data_extraction", 0.8)
        
        # Export data
        logger.info("Exporting extracted data")
        export_results = extractor.export_data(
            modis_data=modis_data,
            sentinel_data=sentinel_data,
            output_dir=self.config.output_settings.get('data_dir', 'data/processed')
        )
        self.progress_tracker.update_progress("data_extraction", 1.0)
        
        return {
            "modis_files": export_results.get("modis_files", []),
            "sentinel_files": export_results.get("sentinel_files", []),
            "study_area": study_area,
            "temporal_range": self.config.temporal_range
        }
    
    def _execute_data_processing(self) -> Dict[str, Any]:
        """Execute data processing task."""
        from data_processing.processor import DataProcessor
        
        logger.info("Starting data processing")
        
        processor = DataProcessor(self.config)
        extraction_results = self.results["data_extraction"]
        
        self.progress_tracker.update_progress("data_processing", 0.1)
        
        # Load satellite data
        logger.info("Loading satellite data")
        satellite_data = processor.load_satellite_data(
            modis_files=extraction_results["modis_files"],
            sentinel_files=extraction_results["sentinel_files"]
        )
        self.progress_tracker.update_progress("data_processing", 0.3)
        
        # Calculate solar irradiance
        logger.info("Calculating solar irradiance")
        irradiance_data = processor.calculate_solar_irradiance(satellite_data)
        self.progress_tracker.update_progress("data_processing", 0.6)
        
        # Calculate cloud frequency
        logger.info("Calculating cloud cover frequency")
        cloud_data = processor.calculate_cloud_frequency(satellite_data)
        self.progress_tracker.update_progress("data_processing", 0.8)
        
        # Clean and validate data
        logger.info("Cleaning and validating data")
        cleaned_data = processor.clean_and_validate_data(irradiance_data, cloud_data)
        self.progress_tracker.update_progress("data_processing", 1.0)
        
        return {
            "solar_irradiance": cleaned_data["irradiance"],
            "cloud_frequency": cleaned_data["cloud_frequency"],
            "data_quality": cleaned_data["quality_flags"],
            "spatial_grid": cleaned_data["spatial_info"]
        }
    
    def _execute_suitability_analysis(self) -> Dict[str, Any]:
        """Execute suitability analysis task."""
        from suitability_analysis.analyzer import SuitabilityAnalyzer
        
        logger.info("Starting suitability analysis")
        
        analyzer = SuitabilityAnalyzer(self.config)
        processing_results = self.results["data_processing"]
        
        self.progress_tracker.update_progress("suitability_analysis", 0.2)
        
        # Calculate suitability scores
        logger.info("Calculating suitability scores")
        scores = analyzer.calculate_suitability_scores(
            irradiance=processing_results["solar_irradiance"],
            cloud_frequency=processing_results["cloud_frequency"]
        )
        self.progress_tracker.update_progress("suitability_analysis", 0.6)
        
        # Classify suitability
        logger.info("Classifying suitability levels")
        classifications = analyzer.classify_suitability(scores)
        self.progress_tracker.update_progress("suitability_analysis", 0.8)
        
        # Calculate statistics
        logger.info("Calculating area statistics")
        statistics = analyzer.calculate_area_statistics(classifications)
        self.progress_tracker.update_progress("suitability_analysis", 1.0)
        
        return {
            "suitability_scores": scores,
            "classifications": classifications,
            "area_statistics": statistics,
            "weights_used": analyzer.get_weights()
        }
    
    def _execute_visualization(self) -> Dict[str, Any]:
        """Execute visualization task."""
        from visualization.map_generator import MapGenerator
        
        logger.info("Starting visualization generation")
        
        generator = MapGenerator(self.config)
        processing_results = self.results["data_processing"]
        analysis_results = self.results["suitability_analysis"]
        
        self.progress_tracker.update_progress("visualization", 0.1)
        
        # Generate irradiance map
        logger.info("Generating solar irradiance map")
        irradiance_map = generator.create_irradiance_map(
            processing_results["solar_irradiance"],
            processing_results["spatial_grid"]
        )
        self.progress_tracker.update_progress("visualization", 0.3)
        
        # Generate cloud cover map
        logger.info("Generating cloud cover map")
        cloud_map = generator.create_cloud_cover_map(
            processing_results["cloud_frequency"],
            processing_results["spatial_grid"]
        )
        self.progress_tracker.update_progress("visualization", 0.6)
        
        # Generate suitability map
        logger.info("Generating suitability map")
        suitability_map = generator.create_suitability_map(
            analysis_results["suitability_scores"],
            analysis_results["classifications"],
            processing_results["spatial_grid"]
        )
        self.progress_tracker.update_progress("visualization", 0.9)
        
        # Export all maps using output manager
        logger.info("Exporting visualization maps")
        output_manager = self.results.get("output_manager", self.output_manager)
        
        exported_files = {}
        for map_name, map_obj in {'irradiance': irradiance_map, 'cloud_cover': cloud_map, 'suitability': suitability_map}.items():
            # Generate high-resolution version
            high_res_path = output_manager.get_file_path(f'{map_name}_map', 'png', subdirectory='high_resolution')
            map_obj.savefig(high_res_path, dpi=300, bbox_inches='tight')
            
            # Generate thumbnail version
            thumbnail_path = output_manager.get_file_path(f'{map_name}_map', 'png', subdirectory='thumbnails')
            map_obj.savefig(thumbnail_path, dpi=150, bbox_inches='tight')
            
            exported_files[map_name] = {
                'high_resolution': str(high_res_path),
                'thumbnail': str(thumbnail_path)
            }
        
        self.progress_tracker.update_progress("visualization", 1.0)
        
        return {
            "map_files": exported_files,
            "output_directory": str(output_manager.directories['maps'])
        }
    
    def _execute_validation(self) -> Dict[str, Any]:
        """Execute validation task."""
        from validation.validator import ValidationManager
        
        logger.info("Starting validation against reference data")
        
        validator = ValidationManager(self.config)
        processing_results = self.results["data_processing"]
        
        self.progress_tracker.update_progress("validation", 0.2)
        
        # Load reference data if available
        try:
            reference_data = validator.load_reference_data()
            self.progress_tracker.update_progress("validation", 0.4)
            
            # Perform validation
            logger.info("Calculating validation metrics")
            validation_results = validator.validate_solar_irradiance(
                computed=processing_results["solar_irradiance"],
                reference=reference_data,
                spatial_grid=processing_results["spatial_grid"]
            )
            self.progress_tracker.update_progress("validation", 0.8)
            
            # Generate validation report
            logger.info("Generating validation report")
            report = validator.generate_validation_report(validation_results)
            self.progress_tracker.update_progress("validation", 1.0)
            
            return {
                "validation_metrics": validation_results,
                "validation_report": report,
                "reference_data_available": True
            }
            
        except Exception as e:
            logger.warning(f"Validation failed or reference data unavailable: {e}")
            self.progress_tracker.update_progress("validation", 1.0)
            
            return {
                "validation_metrics": None,
                "validation_report": None,
                "reference_data_available": False,
                "error": str(e)
            }
    
    def _execute_output_generation(self) -> Dict[str, Any]:
        """Execute final output generation task."""
        logger.info("Generating comprehensive outputs and organizing results")
        
        self.progress_tracker.update_progress("output_generation", 0.1)
        
        # Initialize comprehensive output generator
        output_generator = ComprehensiveOutputGenerator(
            self.output_manager, 
            self.config.to_dict()
        )
        
        self.progress_tracker.update_progress("output_generation", 0.2)
        
        # Generate all comprehensive outputs
        logger.info("Generating all required maps and reports")
        comprehensive_outputs = output_generator.generate_all_outputs(self.results)
        
        self.progress_tracker.update_progress("output_generation", 0.6)
        
        # Create comprehensive output summary
        output_summary = {
            "pipeline_config": self.config.to_dict(),
            "execution_summary": self.progress_tracker.get_execution_summary(),
            "data_extraction": self.results.get("data_extraction", {}),
            "processing_results": self.results.get("data_processing", {}),
            "analysis_results": self.results.get("suitability_analysis", {}),
            "visualization_results": self.results.get("visualization", {}),
            "validation_results": self.results.get("validation", {}),
            "comprehensive_outputs": comprehensive_outputs
        }
        
        # Save pipeline summary using output manager
        summary_path = self.output_manager.get_file_path('pipeline_summary', 'json')
        with open(summary_path, 'w') as f:
            json.dump(output_summary, f, indent=2, default=str)
        
        logger.info(f"Pipeline summary saved to: {summary_path}")
        
        self.progress_tracker.update_progress("output_generation", 0.7)
        
        # Save comprehensive metadata
        metadata = {
            "analysis_info": {
                "study_area": self.output_manager.study_area_name,
                "temporal_range": self.config.temporal_range,
                "spatial_bounds": self.config.study_area_bounds,
                "processing_parameters": self.config.processing_parameters,
                "scoring_weights": self.config.scoring_weights
            },
            "execution_info": {
                "start_time": output_summary["execution_summary"].get("start_time"),
                "end_time": output_summary["execution_summary"].get("end_time"),
                "total_duration": output_summary["execution_summary"].get("total_duration"),
                "completed_tasks": output_summary["execution_summary"].get("completed_tasks", []),
                "failed_tasks": output_summary["execution_summary"].get("failed_tasks", [])
            },
            "data_sources": {
                "modis_datasets": ["MOD11A1", "MYD11A1"],
                "sentinel2_dataset": "Sentinel-2 Level-2A",
                "cloud_masking": "s2cloudless"
            },
            "output_info": self.output_manager.get_output_summary(),
            "generated_outputs": comprehensive_outputs
        }
        
        metadata_path = self.output_manager.save_metadata(metadata)
        logger.info(f"Analysis metadata saved to: {metadata_path}")
        
        self.progress_tracker.update_progress("output_generation", 0.8)
        
        # Create file manifest
        manifest_path = self.output_manager.create_file_manifest()
        logger.info(f"File manifest created: {manifest_path}")
        
        # Create README file
        output_summary_info = self.output_manager.get_output_summary()
        readme_path = create_readme_file(
            self.output_manager.run_dir,
            self.config.to_dict(),
            output_summary_info
        )
        logger.info(f"README file created: {readme_path}")
        
        self.progress_tracker.update_progress("output_generation", 0.9)
        
        # Clean up empty directories
        removed_dirs = self.output_manager.cleanup_empty_directories()
        if removed_dirs:
            logger.info(f"Cleaned up {len(removed_dirs)} empty directories")
        
        self.progress_tracker.update_progress("output_generation", 1.0)
        
        logger.info("Comprehensive output generation completed successfully")
        
        return {
            "output_directory": str(self.output_manager.run_dir),
            "summary_file": str(summary_path),
            "metadata_file": str(metadata_path),
            "manifest_file": str(manifest_path),
            "readme_file": str(readme_path),
            "comprehensive_outputs": comprehensive_outputs,
            "total_outputs": len(output_summary),
            "directory_structure": {
                name: str(path) for name, path in self.output_manager.directories.items()
            }
        }
    
    def _create_output_directories(self) -> None:
        """Create structured output directories using OutputManager."""
        try:
            created_dirs = self.output_manager.create_directory_structure()
            logger.info(f"Created {len(created_dirs)} output directories")
            
            # Save configuration for reproducibility
            config_path = self.output_manager.save_configuration(self.config.to_dict())
            logger.info(f"Configuration saved to: {config_path}")
            
        except Exception as e:
            logger.error(f"Failed to create output directories: {e}")
            raise
    
    def _extract_study_area_name(self) -> str:
        """Extract a meaningful study area name from configuration."""
        # Use configured study area name if available
        if hasattr(self.config, 'study_area_name') and self.config.study_area_name:
            return self.config.study_area_name
        
        # Generate name from bounds if available
        if self.config.study_area_bounds:
            min_lat, max_lat, min_lon, max_lon = self.config.study_area_bounds
            return f"area_{min_lat:.1f}_{max_lat:.1f}_{min_lon:.1f}_{max_lon:.1f}"
        
        return "default_study_area"
    
    def add_progress_callback(self, callback: Callable) -> None:
        """Add a progress callback function."""
        self.progress_tracker.add_progress_callback(callback)
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current pipeline execution status."""
        return {
            "overall_progress": self.progress_tracker.get_overall_progress(),
            "task_summary": self.progress_tracker.get_status_summary(),
            "ready_tasks": self.progress_tracker.get_ready_tasks(),
            "failed_tasks": [t.name for t in self.progress_tracker.get_failed_tasks()],
            "is_complete": self.progress_tracker.is_pipeline_complete()
        }