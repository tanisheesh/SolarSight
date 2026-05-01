"""
Comprehensive error handling and user feedback module.

Provides user-friendly error messages, recovery suggestions, and
guidance for common issues in the Solar Energy Mapping System.

**Validates: Requirements 1.5, 6.5**
"""

import logging
import traceback
from typing import Optional, Dict, Any, List
from enum import Enum


class ErrorCategory(Enum):
    """Categories of errors that can occur in the system."""
    AUTHENTICATION = "authentication"
    DATA_EXTRACTION = "data_extraction"
    DATA_PROCESSING = "data_processing"
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    MEMORY = "memory"
    FILE_IO = "file_io"
    UNKNOWN = "unknown"


class SolarMappingError(Exception):
    """Base exception class for Solar Energy Mapping System errors."""
    
    def __init__(self, message: str, category: ErrorCategory = ErrorCategory.UNKNOWN,
                 recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        """
        Initialize error with user-friendly message and recovery suggestions.
        
        Args:
            message: User-friendly error message
            category: Category of the error
            recovery_suggestions: List of suggested recovery actions
            technical_details: Technical error details for debugging
        """
        super().__init__(message)
        self.message = message
        self.category = category
        self.recovery_suggestions = recovery_suggestions or []
        self.technical_details = technical_details


class AuthenticationError(SolarMappingError):
    """Error related to Google Earth Engine authentication."""
    
    def __init__(self, message: str, recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        if recovery_suggestions is None:
            recovery_suggestions = [
                "Ensure you have a Google Earth Engine account (sign up at https://earthengine.google.com/)",
                "Set the GEE_PROJECT_ID environment variable to your Google Cloud project ID",
                "Run 'earthengine authenticate' in your terminal to set up credentials",
                "If using a service account, verify the service account key file path is correct",
                "Check that your Google Cloud project has Earth Engine API enabled"
            ]
        super().__init__(message, ErrorCategory.AUTHENTICATION, recovery_suggestions, technical_details)


class DataExtractionError(SolarMappingError):
    """Error related to satellite data extraction."""
    
    def __init__(self, message: str, recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        if recovery_suggestions is None:
            recovery_suggestions = [
                "Check your internet connection",
                "Verify the study area bounds are valid (latitude: -90 to 90, longitude: -180 to 180)",
                "Ensure the date range is valid and not in the future",
                "Try reducing the study area size if the request is too large",
                "Check Google Earth Engine status at https://status.earthengine.google.com/"
            ]
        super().__init__(message, ErrorCategory.DATA_EXTRACTION, recovery_suggestions, technical_details)


class DataProcessingError(SolarMappingError):
    """Error related to data processing."""
    
    def __init__(self, message: str, recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        if recovery_suggestions is None:
            recovery_suggestions = [
                "Verify input data files exist and are not corrupted",
                "Check that data files are in the expected format (GeoTIFF or CSV)",
                "Ensure sufficient disk space is available",
                "Try processing a smaller area or shorter time period",
                "Check processing parameters in configuration file"
            ]
        super().__init__(message, ErrorCategory.DATA_PROCESSING, recovery_suggestions, technical_details)


class MemoryError(SolarMappingError):
    """Error related to memory limitations."""
    
    def __init__(self, message: str, recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        if recovery_suggestions is None:
            recovery_suggestions = [
                "Reduce the study area size",
                "Shorten the temporal range",
                "Enable chunked processing in configuration",
                "Close other applications to free up memory",
                "Consider processing the area in multiple smaller regions"
            ]
        super().__init__(message, ErrorCategory.MEMORY, recovery_suggestions, technical_details)


class ConfigurationError(SolarMappingError):
    """Error related to configuration."""
    
    def __init__(self, message: str, recovery_suggestions: Optional[List[str]] = None,
                 technical_details: Optional[str] = None):
        if recovery_suggestions is None:
            recovery_suggestions = [
                "Check configuration file syntax (YAML format)",
                "Verify all required parameters are present",
                "Ensure parameter values are within valid ranges",
                "Refer to example configuration files in config/ directory",
                "Check documentation for parameter descriptions"
            ]
        super().__init__(message, ErrorCategory.CONFIGURATION, recovery_suggestions, technical_details)


class ErrorHandler:
    """Centralized error handling and user feedback system."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize error handler.
        
        Args:
            logger: Logger instance for error logging
        """
        self.logger = logger or logging.getLogger(__name__)
        self.error_history: List[Dict[str, Any]] = []
    
    def handle_error(self, error: Exception, context: Optional[str] = None,
                    show_recovery: bool = True) -> Dict[str, Any]:
        """
        Handle an error with user-friendly feedback.
        
        Args:
            error: The exception that occurred
            context: Additional context about where the error occurred
            show_recovery: Whether to show recovery suggestions
            
        Returns:
            Dictionary containing error information and suggestions
        """
        # Determine error category and create appropriate error object
        if isinstance(error, SolarMappingError):
            solar_error = error
        else:
            solar_error = self._categorize_error(error)
        
        # Log the error
        log_message = f"Error in {context}: {solar_error.message}" if context else solar_error.message
        self.logger.error(log_message)
        
        if solar_error.technical_details:
            self.logger.debug(f"Technical details: {solar_error.technical_details}")
        
        # Create user-friendly error report
        error_report = {
            "category": solar_error.category.value,
            "message": solar_error.message,
            "context": context,
            "recovery_suggestions": solar_error.recovery_suggestions if show_recovery else [],
            "technical_details": solar_error.technical_details
        }
        
        # Add to error history
        self.error_history.append(error_report)
        
        return error_report
    
    def _categorize_error(self, error: Exception) -> SolarMappingError:
        """
        Categorize a generic exception into a specific error type.
        
        Args:
            error: The exception to categorize
            
        Returns:
            Categorized SolarMappingError
        """
        error_str = str(error).lower()
        error_type = type(error).__name__
        
        # Authentication errors
        if any(keyword in error_str for keyword in ["authenticate", "credentials", "project", "permission"]):
            return AuthenticationError(
                f"Authentication failed: {str(error)}",
                technical_details=traceback.format_exc()
            )
        
        # Network errors
        if any(keyword in error_str for keyword in ["network", "connection", "timeout", "unreachable"]):
            return DataExtractionError(
                f"Network error: {str(error)}",
                recovery_suggestions=[
                    "Check your internet connection",
                    "Try again in a few moments",
                    "Check if Google Earth Engine services are available",
                    "Verify firewall settings allow Earth Engine connections"
                ],
                technical_details=traceback.format_exc()
            )
        
        # Memory errors
        if "memory" in error_str or error_type == "MemoryError":
            return MemoryError(
                f"Insufficient memory: {str(error)}",
                technical_details=traceback.format_exc()
            )
        
        # File I/O errors
        if any(keyword in error_str for keyword in ["file", "directory", "path", "permission denied"]):
            return SolarMappingError(
                f"File system error: {str(error)}",
                category=ErrorCategory.FILE_IO,
                recovery_suggestions=[
                    "Check that the file or directory exists",
                    "Verify you have read/write permissions",
                    "Ensure the path is correct",
                    "Check available disk space"
                ],
                technical_details=traceback.format_exc()
            )
        
        # Configuration errors
        if any(keyword in error_str for keyword in ["config", "parameter", "invalid", "missing"]):
            return ConfigurationError(
                f"Configuration error: {str(error)}",
                technical_details=traceback.format_exc()
            )
        
        # Data processing errors
        if any(keyword in error_str for keyword in ["data", "array", "shape", "dimension", "nan", "invalid"]):
            return DataProcessingError(
                f"Data processing error: {str(error)}",
                technical_details=traceback.format_exc()
            )
        
        # Generic error
        return SolarMappingError(
            f"An unexpected error occurred: {str(error)}",
            category=ErrorCategory.UNKNOWN,
            recovery_suggestions=[
                "Check the log files for more details",
                "Verify your configuration settings",
                "Try running with a smaller study area",
                "Contact support if the issue persists"
            ],
            technical_details=traceback.format_exc()
        )
    
    def format_error_message(self, error_report: Dict[str, Any], 
                           include_technical: bool = False) -> str:
        """
        Format error report as user-friendly message.
        
        Args:
            error_report: Error report dictionary
            include_technical: Whether to include technical details
            
        Returns:
            Formatted error message
        """
        lines = [
            "=" * 70,
            f"❌ ERROR: {error_report['category'].upper()}",
            "=" * 70,
            "",
            error_report['message'],
            ""
        ]
        
        if error_report.get('context'):
            lines.extend([
                f"Context: {error_report['context']}",
                ""
            ])
        
        if error_report.get('recovery_suggestions'):
            lines.extend([
                "💡 Suggested Actions:",
                ""
            ])
            for i, suggestion in enumerate(error_report['recovery_suggestions'], 1):
                lines.append(f"  {i}. {suggestion}")
            lines.append("")
        
        if include_technical and error_report.get('technical_details'):
            lines.extend([
                "🔧 Technical Details:",
                "",
                error_report['technical_details'],
                ""
            ])
        
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    def get_error_summary(self) -> Dict[str, Any]:
        """
        Get summary of all errors encountered.
        
        Returns:
            Dictionary with error statistics and history
        """
        if not self.error_history:
            return {
                "total_errors": 0,
                "by_category": {},
                "recent_errors": []
            }
        
        # Count errors by category
        by_category = {}
        for error in self.error_history:
            category = error['category']
            by_category[category] = by_category.get(category, 0) + 1
        
        return {
            "total_errors": len(self.error_history),
            "by_category": by_category,
            "recent_errors": self.error_history[-5:]  # Last 5 errors
        }
    
    def clear_history(self) -> None:
        """Clear error history."""
        self.error_history.clear()


def create_user_guidance(operation: str) -> str:
    """
    Create user guidance message for common operations.
    
    Args:
        operation: The operation being performed
        
    Returns:
        User guidance message
    """
    guidance = {
        "data_extraction": """
📡 DATA EXTRACTION IN PROGRESS

This step downloads satellite data from Google Earth Engine.
Depending on your study area size and date range, this may take several minutes.

What's happening:
  • Connecting to Google Earth Engine
  • Fetching MODIS satellite data (1km resolution)
  • Fetching Sentinel-2 optical imagery (10m resolution)
  • Applying cloud masking
  • Exporting data for local processing

Tips:
  • Larger areas take longer to process
  • First-time authentication may require browser interaction
  • Progress is logged to the console and log files
        """,
        
        "data_processing": """
⚙️  DATA PROCESSING IN PROGRESS

Processing satellite data to compute solar energy metrics.

What's happening:
  • Loading exported satellite data
  • Calculating solar irradiance from temperature data
  • Computing cloud cover frequency
  • Cleaning and validating data quality
  • Aggregating temporal data

This step is usually faster than data extraction.
        """,
        
        "suitability_analysis": """
🎯 SUITABILITY ANALYSIS IN PROGRESS

Analyzing solar installation potential across your study area.

What's happening:
  • Combining solar irradiance and cloud cover data
  • Applying weighted scoring based on your configuration
  • Classifying locations into suitability categories
  • Calculating area statistics

Results will show high, medium, and low suitability zones.
        """,
        
        "visualization": """
🗺️  GENERATING VISUALIZATIONS

Creating maps and charts for your analysis.

What's happening:
  • Generating solar irradiance map
  • Creating cloud cover frequency map
  • Producing suitability assessment map
  • Adding geographic context and legends
  • Exporting high-resolution images

Maps will be saved in the output directory.
        """,
        
        "validation": """
✅ VALIDATING RESULTS

Comparing computed results with reference datasets.

What's happening:
  • Loading reference solar radiation data
  • Aligning datasets spatially
  • Calculating validation metrics (correlation, RMSE)
  • Generating validation report

Note: Validation is skipped if reference data is unavailable.
        """
    }
    
    return guidance.get(operation, f"Processing: {operation}")


# Global error handler instance
_global_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """
    Get the global error handler instance.
    
    Returns:
        Global ErrorHandler instance
    """
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler


def handle_error(error: Exception, context: Optional[str] = None,
                show_recovery: bool = True) -> Dict[str, Any]:
    """
    Convenience function to handle errors using global error handler.
    
    Args:
        error: The exception that occurred
        context: Additional context about where the error occurred
        show_recovery: Whether to show recovery suggestions
        
    Returns:
        Dictionary containing error information and suggestions
    """
    return get_error_handler().handle_error(error, context, show_recovery)
