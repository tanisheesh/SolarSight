"""
Logging configuration for the Solar Energy Mapping System.

This module provides centralized logging setup for reproducible processing
and debugging across all system components.
"""

import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_dir: str = "logs",
    log_filename: Optional[str] = None,
    enable_console: bool = True,
    enable_file: bool = True,
    max_file_size: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Set up comprehensive logging for the solar energy mapping system.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory to store log files
        log_filename: Custom log filename (default: auto-generated with timestamp)
        enable_console: Whether to log to console
        enable_file: Whether to log to file
        max_file_size: Maximum size of log file before rotation (bytes)
        backup_count: Number of backup log files to keep
        
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    os.makedirs(log_dir, exist_ok=True)
    
    # Generate log filename if not provided
    if log_filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"solar_mapping_{timestamp}.log"
    
    log_filepath = os.path.join(log_dir, log_filename)
    
    # Configure root logger
    logger = logging.getLogger("solar_energy_mapping")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    if enable_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler with rotation
    if enable_file:
        file_handler = logging.handlers.RotatingFileHandler(
            log_filepath,
            maxBytes=max_file_size,
            backupCount=backup_count
        )
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Log initial setup information
    logger.info("=" * 80)
    logger.info("Solar Energy Mapping System - Logging Initialized")
    logger.info(f"Log Level: {log_level}")
    logger.info(f"Log Directory: {log_dir}")
    logger.info(f"Log File: {log_filename}")
    logger.info(f"Console Logging: {enable_console}")
    logger.info(f"File Logging: {enable_file}")
    logger.info("=" * 80)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Logger name (typically __name__ from calling module)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(f"solar_energy_mapping.{name}")


def log_system_info(logger: logging.Logger):
    """
    Log system information for reproducibility.
    
    Args:
        logger: Logger instance to use
    """
    import platform
    import sys
    
    logger.info("System Information:")
    logger.info(f"  Platform: {platform.platform()}")
    logger.info(f"  Python Version: {sys.version}")
    logger.info(f"  Working Directory: {os.getcwd()}")
    logger.info(f"  Process ID: {os.getpid()}")


def log_processing_start(logger: logging.Logger, task_name: str, parameters: dict):
    """
    Log the start of a processing task with parameters.
    
    Args:
        logger: Logger instance to use
        task_name: Name of the processing task
        parameters: Dictionary of processing parameters
    """
    logger.info(f"Starting task: {task_name}")
    logger.info("Processing parameters:")
    for key, value in parameters.items():
        logger.info(f"  {key}: {value}")


def log_processing_end(logger: logging.Logger, task_name: str, success: bool, 
                      duration: Optional[float] = None, results: Optional[dict] = None):
    """
    Log the completion of a processing task.
    
    Args:
        logger: Logger instance to use
        task_name: Name of the processing task
        success: Whether the task completed successfully
        duration: Task duration in seconds
        results: Dictionary of results/metrics
    """
    status = "COMPLETED" if success else "FAILED"
    logger.info(f"Task {status}: {task_name}")
    
    if duration is not None:
        logger.info(f"Duration: {duration:.2f} seconds")
    
    if results:
        logger.info("Results:")
        for key, value in results.items():
            logger.info(f"  {key}: {value}")


def log_data_info(logger: logging.Logger, data_description: str, 
                  shape: tuple, dtype: str, memory_usage: Optional[float] = None):
    """
    Log information about data arrays/datasets.
    
    Args:
        logger: Logger instance to use
        data_description: Description of the data
        shape: Shape of the data array
        dtype: Data type
        memory_usage: Memory usage in MB
    """
    logger.info(f"Data: {data_description}")
    logger.info(f"  Shape: {shape}")
    logger.info(f"  Data Type: {dtype}")
    if memory_usage is not None:
        logger.info(f"  Memory Usage: {memory_usage:.2f} MB")


def log_validation_results(logger: logging.Logger, validation_metrics: dict):
    """
    Log validation results and metrics.
    
    Args:
        logger: Logger instance to use
        validation_metrics: Dictionary of validation metrics
    """
    logger.info("Validation Results:")
    for metric, value in validation_metrics.items():
        if isinstance(value, float):
            logger.info(f"  {metric}: {value:.4f}")
        else:
            logger.info(f"  {metric}: {value}")


class ProcessingTimer:
    """Context manager for timing processing operations."""
    
    def __init__(self, logger: logging.Logger, operation_name: str):
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.info(f"Starting: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(f"Completed: {self.operation_name} ({duration:.2f}s)")
        else:
            self.logger.error(f"Failed: {self.operation_name} ({duration:.2f}s) - {exc_val}")


# Example usage and configuration
if __name__ == "__main__":
    # Example of setting up logging
    logger = setup_logging(log_level="INFO", log_dir="logs")
    
    # Log system information
    log_system_info(logger)
    
    # Example of using the timer
    with ProcessingTimer(logger, "Example Operation"):
        import time
        time.sleep(1)  # Simulate processing
    
    logger.info("Logging setup example completed")