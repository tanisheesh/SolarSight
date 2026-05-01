"""Suitability classification system for solar installation assessment."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime
from enum import Enum
import warnings

# Suppress numpy warnings for cleaner output
warnings.filterwarnings("ignore", category=RuntimeWarning)


class SuitabilityClass(Enum):
    """Enumeration for suitability classification levels."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNSUITABLE = "unsuitable"


class SuitabilityClassifier:
    """Classifies suitability scores into discrete categories with area statistics."""
    
    def __init__(
        self,
        thresholds: Optional[Dict[str, float]] = None,
        pixel_area_km2: Optional[float] = None
    ):
        """
        Initialize suitability classifier.
        
        Args:
            thresholds: Custom classification thresholds
            pixel_area_km2: Area per pixel in km² for area calculations
        """
        self.logger = logging.getLogger(__name__)
        
        # Default classification thresholds based on design document
        self.thresholds = thresholds or {
            'high': 0.7,      # Score > 0.7 = High suitability
            'medium': 0.4,    # 0.4 < Score ≤ 0.7 = Medium suitability
            'low': 0.0        # Score ≤ 0.4 = Low suitability
        }
        
        # Validate thresholds
        self._validate_thresholds(self.thresholds)
        
        # Pixel area for area calculations (default assumes 1km resolution)
        self.pixel_area_km2 = pixel_area_km2 or 1.0
        
        # Classification labels and colors for visualization
        self.class_info = {
            SuitabilityClass.HIGH: {
                'label': 'High Suitability',
                'color': '#2E8B57',  # Sea Green
                'description': 'Excellent conditions for solar installation'
            },
            SuitabilityClass.MEDIUM: {
                'label': 'Medium Suitability',
                'color': '#FFD700',  # Gold
                'description': 'Good conditions with some limitations'
            },
            SuitabilityClass.LOW: {
                'label': 'Low Suitability',
                'color': '#FF6347',  # Tomato
                'description': 'Poor conditions for solar installation'
            },
            SuitabilityClass.UNSUITABLE: {
                'label': 'Unsuitable',
                'color': '#696969',  # Dim Gray
                'description': 'Insufficient data or unsuitable conditions'
            }
        }
        
    def classify_suitability(
        self,
        suitability_scores: np.ndarray,
        custom_thresholds: Optional[Dict[str, float]] = None,
        include_area_stats: bool = True
    ) -> Dict[str, Any]:
        """
        Classify suitability scores into discrete categories.
        
        Args:
            suitability_scores: Array of suitability scores (0-1)
            custom_thresholds: Optional custom thresholds for this classification
            include_area_stats: Whether to calculate area statistics
            
        Returns:
            dict: Classification results with statistics and area calculations
        """
        self.logger.info("Classifying suitability scores into categories")
        
        # Use custom thresholds if provided
        thresholds = custom_thresholds or self.thresholds
        self._validate_thresholds(thresholds)
        
        # Validate input scores
        self._validate_scores(suitability_scores)
        
        # Create classification array
        classification_map = self._create_classification_map(suitability_scores, thresholds)
        
        # Calculate classification statistics
        class_stats = self._calculate_classification_statistics(
            classification_map, suitability_scores
        )
        
        # Calculate area statistics if requested
        area_stats = None
        if include_area_stats:
            area_stats = self._calculate_area_statistics(classification_map)
            
        # Create result dictionary
        result = {
            'classification_map': classification_map,
            'classification_statistics': class_stats,
            'area_statistics': area_stats,
            'thresholds_used': thresholds,
            'class_info': self.class_info,
            'metadata': {
                'input_shape': suitability_scores.shape,
                'pixel_area_km2': self.pixel_area_km2,
                'total_pixels': suitability_scores.size,
                'valid_pixels': int(np.sum(np.isfinite(suitability_scores))),
                'classification_time': datetime.now().isoformat()
            }
        }
        
        self.logger.info(f"Classification completed. High suitability: "
                        f"{class_stats[SuitabilityClass.HIGH]['pixel_count']} pixels "
                        f"({class_stats[SuitabilityClass.HIGH]['percentage']:.1f}%)")
        
        return result
        
    def multi_threshold_analysis(
        self,
        suitability_scores: np.ndarray,
        threshold_variations: List[Dict[str, float]],
        include_area_stats: bool = True
    ) -> Dict[str, Any]:
        """
        Perform classification with multiple threshold configurations.
        
        Args:
            suitability_scores: Array of suitability scores
            threshold_variations: List of threshold configurations to test
            include_area_stats: Whether to calculate area statistics
            
        Returns:
            dict: Multi-threshold analysis results
        """
        self.logger.info(f"Performing multi-threshold analysis with "
                        f"{len(threshold_variations)} configurations")
        
        analysis_results = {}
        comparison_stats = {}
        
        for i, thresholds in enumerate(threshold_variations):
            config_name = f"threshold_config_{i+1}"
            
            # Classify with current thresholds
            result = self.classify_suitability(
                suitability_scores, thresholds, include_area_stats
            )
            
            analysis_results[config_name] = {
                'thresholds': thresholds,
                'classification_map': result['classification_map'],
                'statistics': result['classification_statistics'],
                'area_statistics': result['area_statistics']
            }
            
        # Calculate comparison statistics
        if len(analysis_results) > 1:
            comparison_stats = self._calculate_threshold_comparison_stats(analysis_results)
            
        return {
            'threshold_analysis': analysis_results,
            'comparison_statistics': comparison_stats,
            'metadata': {
                'num_configurations': len(threshold_variations),
                'input_shape': suitability_scores.shape
            }
        }
        
    def adaptive_classification(
        self,
        suitability_scores: np.ndarray,
        target_percentages: Optional[Dict[str, float]] = None,
        include_area_stats: bool = True
    ) -> Dict[str, Any]:
        """
        Perform adaptive classification based on score distribution.
        
        Args:
            suitability_scores: Array of suitability scores
            target_percentages: Target percentages for each class
            include_area_stats: Whether to calculate area statistics
            
        Returns:
            dict: Adaptive classification results
        """
        self.logger.info("Performing adaptive classification based on score distribution")
        
        # Default target percentages (top 20% high, next 30% medium, rest low)
        target_percentages = target_percentages or {
            'high': 20.0,    # Top 20%
            'medium': 30.0,  # Next 30%
            'low': 50.0      # Bottom 50%
        }
        
        # Validate target percentages
        if abs(sum(target_percentages.values()) - 100.0) > 1e-6:
            raise ValueError("Target percentages must sum to 100%")
            
        # Calculate adaptive thresholds based on percentiles
        valid_scores = suitability_scores[np.isfinite(suitability_scores)]
        
        if len(valid_scores) == 0:
            raise ValueError("No valid scores for adaptive classification")
            
        # Calculate percentile thresholds
        high_threshold = np.percentile(valid_scores, 100 - target_percentages['high'])
        medium_threshold = np.percentile(
            valid_scores, 
            100 - target_percentages['high'] - target_percentages['medium']
        )
        
        adaptive_thresholds = {
            'high': high_threshold,
            'medium': medium_threshold,
            'low': 0.0
        }
        
        # Perform classification with adaptive thresholds
        result = self.classify_suitability(
            suitability_scores, adaptive_thresholds, include_area_stats
        )
        
        # Add adaptive classification metadata
        result['adaptive_info'] = {
            'target_percentages': target_percentages,
            'calculated_thresholds': adaptive_thresholds,
            'score_percentiles': {
                'p20': float(np.percentile(valid_scores, 20)),
                'p50': float(np.percentile(valid_scores, 50)),
                'p80': float(np.percentile(valid_scores, 80)),
                'p90': float(np.percentile(valid_scores, 90)),
                'p95': float(np.percentile(valid_scores, 95))
            }
        }
        
        self.logger.info(f"Adaptive thresholds calculated: High ≥ {high_threshold:.3f}, "
                        f"Medium ≥ {medium_threshold:.3f}")
        
        return result
        
    def spatial_classification_analysis(
        self,
        suitability_scores: np.ndarray,
        classification_map: np.ndarray,
        window_size: int = 5
    ) -> Dict[str, Any]:
        """
        Analyze spatial patterns in classification results.
        
        Args:
            suitability_scores: Array of suitability scores
            classification_map: Classification map from classify_suitability
            window_size: Size of spatial analysis window
            
        Returns:
            dict: Spatial analysis results
        """
        self.logger.info(f"Performing spatial classification analysis with "
                        f"window size {window_size}")
        
        # Calculate spatial clustering metrics
        clustering_metrics = self._calculate_spatial_clustering(
            classification_map, window_size
        )
        
        # Calculate spatial continuity
        continuity_metrics = self._calculate_spatial_continuity(classification_map)
        
        # Calculate edge effects
        edge_metrics = self._calculate_edge_effects(classification_map)
        
        return {
            'clustering_metrics': clustering_metrics,
            'continuity_metrics': continuity_metrics,
            'edge_metrics': edge_metrics,
            'metadata': {
                'window_size': window_size,
                'analysis_shape': classification_map.shape
            }
        }
        
    def _validate_thresholds(self, thresholds: Dict[str, float]) -> None:
        """Validate threshold dictionary."""
        required_keys = ['high', 'medium', 'low']
        
        for key in required_keys:
            if key not in thresholds:
                raise ValueError(f"Missing threshold for '{key}' class")
                
        # Check threshold ordering
        if not (thresholds['high'] > thresholds['medium'] >= thresholds['low']):
            raise ValueError("Thresholds must be ordered: high > medium >= low")
            
        # Check threshold ranges
        for key, value in thresholds.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"Threshold for '{key}' must be between 0 and 1")
                
    def _validate_scores(self, scores: np.ndarray) -> None:
        """Validate suitability scores array."""
        if not isinstance(scores, np.ndarray):
            raise ValueError("Suitability scores must be a numpy array")
            
        # Check for reasonable score range
        valid_scores = scores[np.isfinite(scores)]
        if len(valid_scores) > 0:
            if np.any(valid_scores < 0) or np.any(valid_scores > 1):
                self.logger.warning("Some scores are outside [0,1] range")
                
    def _create_classification_map(
        self,
        scores: np.ndarray,
        thresholds: Dict[str, float]
    ) -> np.ndarray:
        """Create classification map from scores and thresholds."""
        # Initialize classification map with unsuitable class
        classification_map = np.full(scores.shape, SuitabilityClass.UNSUITABLE, dtype=object)
        
        # Create valid data mask
        valid_mask = np.isfinite(scores)
        valid_scores = scores[valid_mask]
        
        if len(valid_scores) == 0:
            self.logger.warning("No valid scores for classification")
            return classification_map
            
        # Apply classification thresholds
        # High suitability: score > high_threshold
        high_mask = valid_mask & (scores > thresholds['high'])
        classification_map[high_mask] = SuitabilityClass.HIGH
        
        # Medium suitability: medium_threshold < score <= high_threshold
        medium_mask = valid_mask & (scores > thresholds['medium']) & (scores <= thresholds['high'])
        classification_map[medium_mask] = SuitabilityClass.MEDIUM
        
        # Low suitability: low_threshold <= score <= medium_threshold
        low_mask = valid_mask & (scores >= thresholds['low']) & (scores <= thresholds['medium'])
        classification_map[low_mask] = SuitabilityClass.LOW
        
        return classification_map
        
    def _calculate_classification_statistics(
        self,
        classification_map: np.ndarray,
        scores: np.ndarray
    ) -> Dict[SuitabilityClass, Dict[str, Any]]:
        """Calculate statistics for each classification class."""
        stats = {}
        total_valid_pixels = np.sum(np.isfinite(scores))
        
        for suit_class in SuitabilityClass:
            class_mask = classification_map == suit_class
            class_pixel_count = np.sum(class_mask)
            
            # Calculate percentage of total valid pixels
            if total_valid_pixels > 0:
                percentage = (class_pixel_count / total_valid_pixels) * 100
            else:
                percentage = 0.0
                
            # Calculate score statistics for this class
            class_scores = scores[class_mask & np.isfinite(scores)]
            
            if len(class_scores) > 0:
                score_stats = {
                    'min': float(np.min(class_scores)),
                    'max': float(np.max(class_scores)),
                    'mean': float(np.mean(class_scores)),
                    'std': float(np.std(class_scores)),
                    'median': float(np.median(class_scores))
                }
            else:
                score_stats = None
                
            stats[suit_class] = {
                'pixel_count': int(class_pixel_count),
                'percentage': float(percentage),
                'score_statistics': score_stats
            }
            
        return stats
        
    def _calculate_area_statistics(
        self,
        classification_map: np.ndarray
    ) -> Dict[SuitabilityClass, Dict[str, float]]:
        """Calculate area statistics for each classification class."""
        area_stats = {}
        
        for suit_class in SuitabilityClass:
            class_mask = classification_map == suit_class
            pixel_count = np.sum(class_mask)
            area_km2 = pixel_count * self.pixel_area_km2
            
            area_stats[suit_class] = {
                'area_km2': float(area_km2),
                'area_hectares': float(area_km2 * 100),  # 1 km² = 100 hectares
                'pixel_count': int(pixel_count)
            }
            
        # Calculate total suitable area (high + medium)
        total_suitable_area = (
            area_stats[SuitabilityClass.HIGH]['area_km2'] +
            area_stats[SuitabilityClass.MEDIUM]['area_km2']
        )
        
        area_stats['summary'] = {
            'total_suitable_area_km2': float(total_suitable_area),
            'total_suitable_area_hectares': float(total_suitable_area * 100),
            'high_suitability_fraction': (
                area_stats[SuitabilityClass.HIGH]['area_km2'] / 
                max(total_suitable_area, 1e-10)  # Avoid division by zero
            )
        }
        
        return area_stats
        
    def _calculate_spatial_clustering(
        self,
        classification_map: np.ndarray,
        window_size: int
    ) -> Dict[str, Any]:
        """Calculate spatial clustering metrics."""
        from scipy import ndimage
        
        clustering_metrics = {}
        
        for suit_class in [SuitabilityClass.HIGH, SuitabilityClass.MEDIUM, SuitabilityClass.LOW]:
            class_binary = (classification_map == suit_class).astype(int)
            
            if np.sum(class_binary) == 0:
                clustering_metrics[suit_class.value] = {
                    'cluster_count': 0,
                    'largest_cluster_size': 0,
                    'mean_cluster_size': 0.0,
                    'clustering_index': 0.0
                }
                continue
                
            # Label connected components
            labeled_array, num_clusters = ndimage.label(class_binary)
            
            if num_clusters > 0:
                # Calculate cluster sizes
                cluster_sizes = [
                    np.sum(labeled_array == i) for i in range(1, num_clusters + 1)
                ]
                
                largest_cluster = max(cluster_sizes)
                mean_cluster_size = np.mean(cluster_sizes)
                
                # Calculate clustering index (ratio of largest cluster to total pixels)
                total_pixels = np.sum(class_binary)
                clustering_index = largest_cluster / total_pixels if total_pixels > 0 else 0.0
            else:
                largest_cluster = 0
                mean_cluster_size = 0.0
                clustering_index = 0.0
                
            clustering_metrics[suit_class.value] = {
                'cluster_count': int(num_clusters),
                'largest_cluster_size': int(largest_cluster),
                'mean_cluster_size': float(mean_cluster_size),
                'clustering_index': float(clustering_index)
            }
            
        return clustering_metrics
        
    def _calculate_spatial_continuity(
        self,
        classification_map: np.ndarray
    ) -> Dict[str, float]:
        """Calculate spatial continuity metrics."""
        # Calculate edge density (number of class boundaries)
        total_edges = 0
        total_comparisons = 0
        
        rows, cols = classification_map.shape
        
        # Check horizontal edges
        for i in range(rows):
            for j in range(cols - 1):
                if (classification_map[i, j] != SuitabilityClass.UNSUITABLE and
                    classification_map[i, j+1] != SuitabilityClass.UNSUITABLE):
                    total_comparisons += 1
                    if classification_map[i, j] != classification_map[i, j+1]:
                        total_edges += 1
                        
        # Check vertical edges
        for i in range(rows - 1):
            for j in range(cols):
                if (classification_map[i, j] != SuitabilityClass.UNSUITABLE and
                    classification_map[i+1, j] != SuitabilityClass.UNSUITABLE):
                    total_comparisons += 1
                    if classification_map[i, j] != classification_map[i+1, j]:
                        total_edges += 1
                        
        # Calculate continuity metrics
        edge_density = total_edges / max(total_comparisons, 1)
        continuity_index = 1.0 - edge_density  # Higher values = more continuous
        
        return {
            'edge_density': float(edge_density),
            'continuity_index': float(continuity_index),
            'total_edges': int(total_edges),
            'total_comparisons': int(total_comparisons)
        }
        
    def _calculate_edge_effects(
        self,
        classification_map: np.ndarray
    ) -> Dict[str, Any]:
        """Calculate edge effects in classification."""
        rows, cols = classification_map.shape
        
        # Define edge pixels (border of the array)
        edge_mask = np.zeros_like(classification_map, dtype=bool)
        edge_mask[0, :] = True    # Top edge
        edge_mask[-1, :] = True   # Bottom edge
        edge_mask[:, 0] = True    # Left edge
        edge_mask[:, -1] = True   # Right edge
        
        # Calculate class distribution at edges vs interior
        edge_stats = {}
        interior_stats = {}
        
        for suit_class in SuitabilityClass:
            class_mask = classification_map == suit_class
            
            edge_count = np.sum(class_mask & edge_mask)
            interior_count = np.sum(class_mask & ~edge_mask)
            
            edge_stats[suit_class.value] = int(edge_count)
            interior_stats[suit_class.value] = int(interior_count)
            
        return {
            'edge_distribution': edge_stats,
            'interior_distribution': interior_stats,
            'edge_pixels': int(np.sum(edge_mask)),
            'interior_pixels': int(np.sum(~edge_mask))
        }
        
    def _calculate_threshold_comparison_stats(
        self,
        analysis_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate comparison statistics for multi-threshold analysis."""
        comparison_stats = {}
        
        # Extract high suitability percentages from all configurations
        high_percentages = []
        medium_percentages = []
        
        for config_name, config_data in analysis_results.items():
            stats = config_data['statistics']
            high_percentages.append(stats[SuitabilityClass.HIGH]['percentage'])
            medium_percentages.append(stats[SuitabilityClass.MEDIUM]['percentage'])
            
        if len(high_percentages) > 1:
            comparison_stats = {
                'high_suitability_variation': {
                    'min': float(np.min(high_percentages)),
                    'max': float(np.max(high_percentages)),
                    'range': float(np.max(high_percentages) - np.min(high_percentages)),
                    'std': float(np.std(high_percentages)),
                    'mean': float(np.mean(high_percentages))
                },
                'medium_suitability_variation': {
                    'min': float(np.min(medium_percentages)),
                    'max': float(np.max(medium_percentages)),
                    'range': float(np.max(medium_percentages) - np.min(medium_percentages)),
                    'std': float(np.std(medium_percentages)),
                    'mean': float(np.mean(medium_percentages))
                }
            }
            
        return comparison_stats


def create_suitability_classifier(
    thresholds: Optional[Dict[str, float]] = None,
    pixel_area_km2: Optional[float] = None
) -> SuitabilityClassifier:
    """
    Convenience function to create a suitability classifier.
    
    Args:
        thresholds: Custom classification thresholds
        pixel_area_km2: Area per pixel in km²
        
    Returns:
        SuitabilityClassifier: Initialized classifier
    """
    return SuitabilityClassifier(thresholds=thresholds, pixel_area_km2=pixel_area_km2)


def classify_simple_suitability(
    suitability_scores: np.ndarray,
    high_threshold: float = 0.7,
    medium_threshold: float = 0.4,
    pixel_area_km2: float = 1.0
) -> Dict[str, Any]:
    """
    Simple convenience function for basic suitability classification.
    
    Args:
        suitability_scores: Array of suitability scores (0-1)
        high_threshold: Threshold for high suitability
        medium_threshold: Threshold for medium suitability
        pixel_area_km2: Area per pixel in km²
        
    Returns:
        dict: Classification results
    """
    thresholds = {
        'high': high_threshold,
        'medium': medium_threshold,
        'low': 0.0
    }
    
    classifier = SuitabilityClassifier(
        thresholds=thresholds,
        pixel_area_km2=pixel_area_km2
    )
    
    return classifier.classify_suitability(suitability_scores)