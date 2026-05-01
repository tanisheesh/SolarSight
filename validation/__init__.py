"""
Validation module for solar energy mapping system.

This module provides comprehensive validation functionality including:
- Reference data loading and spatial/temporal alignment
- Statistical validation metrics calculation
- Comprehensive validation reporting and visualization
"""

from .reference_data import ReferenceDataLoader, SpatialTemporalAligner
from .metrics import ValidationMetrics, StatisticalValidator
from .reporting import ValidationReporter

__all__ = [
    'ReferenceDataLoader',
    'SpatialTemporalAligner', 
    'ValidationMetrics',
    'StatisticalValidator',
    'ValidationReporter'
]