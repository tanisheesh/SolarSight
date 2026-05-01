"""Suitability analysis module for solar installation assessment."""

from .scoring import (
    SuitabilityScorer,
    create_suitability_scorer,
    calculate_simple_suitability
)

from .classification import (
    SuitabilityClassifier,
    SuitabilityClass,
    create_suitability_classifier,
    classify_simple_suitability
)

from .spatial_filtering import (
    SpatialFilter,
    create_spatial_filter,
    apply_simple_spatial_filter
)

from .suitability_analyzer import (
    SuitabilityAnalyzer,
    create_suitability_analyzer,
    analyze_solar_suitability
)

__all__ = [
    # Main analyzer
    'SuitabilityAnalyzer',
    'create_suitability_analyzer',
    'analyze_solar_suitability',
    
    # Scoring components
    'SuitabilityScorer',
    'create_suitability_scorer',
    'calculate_simple_suitability',
    
    # Classification components
    'SuitabilityClassifier',
    'SuitabilityClass',
    'create_suitability_classifier',
    'classify_simple_suitability',
    
    # Spatial filtering components
    'SpatialFilter',
    'create_spatial_filter',
    'apply_simple_spatial_filter'
]