"""Main suitability analysis module integrating scoring, classification, and spatial filtering."""

import logging
import numpy as np
from typing import Dict, List, Optional, Union, Tuple, Any
from datetime import datetime

from .scoring import SuitabilityScorer, create_suitability_scorer
from .classification import SuitabilityClassifier, SuitabilityClass, create_suitability_classifier
from .spatial_filtering import SpatialFilter, create_spatial_filter


class SuitabilityAnalyzer:
    """
    Comprehensive suitability analyzer that integrates scoring, classification, and spatial filtering.
    """
    
    def __init__(
        self,
        scoring_weights: Optional[Dict[str, float]] = None,
        classification_thresholds: Optional[Dict[str, float]] = None,
        spatial_filter_params: Optional[Dict[str, Any]] = None,
        pixel_area_km2: float = 1.0
    ):
        """
        Initialize comprehensive suitability analyzer.
        
        Args:
            scoring_weights: Weights for suitability scoring
            classification_thresholds: Thresholds for classification
            spatial_filter_params: Parameters for spatial filtering
            pixel_area_km2: Area per pixel in km²
        """
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.scorer = create_suitability_scorer(scoring_weights)
        self.classifier = create_suitability_classifier(
            classification_thresholds, pixel_area_km2
        )
        
        # Initialize spatial filter with default or custom parameters
        filter_params = spatial_filter_params or {}
        self.spatial_filter = create_spatial_filter(**filter_params)
        
        self.pixel_area_km2 = pixel_area_km2
        
    def analyze_suitability(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray,
        additional_metrics: Optional[Dict[str, np.ndarray]] = None,
        constraint_masks: Optional[Dict[str, np.ndarray]] = None,
        apply_spatial_filtering: bool = True,
        include_area_stats: bool = True
    ) -> Dict[str, Any]:
        """
        Perform comprehensive suitability analysis.
        
        Args:
            solar_irradiance: Solar irradiance array (W/m²)
            cloud_frequency: Cloud frequency array (0-1)
            additional_metrics: Optional additional metrics
            constraint_masks: Optional spatial constraint masks
            apply_spatial_filtering: Whether to apply spatial filtering
            include_area_stats: Whether to calculate area statistics
            
        Returns:
            dict: Comprehensive suitability analysis results
        """
        self.logger.info("Starting comprehensive suitability analysis")
        
        analysis_start_time = datetime.now()
        
        # Step 1: Calculate suitability scores
        self.logger.info("Step 1: Calculating suitability scores")
        scoring_result = self.scorer.calculate_suitability_scores(
            solar_irradiance, cloud_frequency, additional_metrics=additional_metrics
        )
        
        suitability_scores = scoring_result['suitability_scores']
        
        # Step 2: Apply spatial filtering if requested
        if apply_spatial_filtering:
            self.logger.info("Step 2: Applying spatial filtering")
            
            # Apply data sufficiency filter
            filter_result = self.spatial_filter.apply_data_sufficiency_filter(
                suitability_scores
            )
            suitability_scores = filter_result['filtered_scores']
            
            # Apply noise reduction
            noise_result = self.spatial_filter.apply_noise_reduction(
                suitability_scores
            )
            suitability_scores = noise_result['filtered_scores']
            
            # Apply spatial constraints if provided
            if constraint_masks:
                constraint_result = self.spatial_filter.apply_spatial_constraints(
                    suitability_scores, constraint_masks
                )
                suitability_scores = constraint_result['constrained_scores']
            else:
                constraint_result = None
                
        else:
            filter_result = None
            noise_result = None
            constraint_result = None
            
        # Step 3: Classify suitability
        self.logger.info("Step 3: Classifying suitability")
        classification_result = self.classifier.classify_suitability(
            suitability_scores, include_area_stats=include_area_stats
        )
        
        # Step 4: Compile comprehensive results
        analysis_end_time = datetime.now()
        processing_time = (analysis_end_time - analysis_start_time).total_seconds()
        
        result = {
            'final_suitability_scores': suitability_scores,
            'classification_map': classification_result['classification_map'],
            'classification_statistics': classification_result['classification_statistics'],
            'area_statistics': classification_result['area_statistics'],
            
            # Detailed component results
            'scoring_results': scoring_result,
            'spatial_filtering_results': {
                'data_sufficiency': filter_result,
                'noise_reduction': noise_result,
                'spatial_constraints': constraint_result
            },
            'classification_results': classification_result,
            
            # Analysis metadata
            'analysis_metadata': {
                'processing_time_seconds': processing_time,
                'spatial_filtering_applied': apply_spatial_filtering,
                'constraints_applied': constraint_masks is not None,
                'pixel_area_km2': self.pixel_area_km2,
                'analysis_time': analysis_end_time.isoformat(),
                'input_shape': solar_irradiance.shape
            }
        }
        
        # Add summary statistics
        result['summary'] = self._create_analysis_summary(result)
        
        self.logger.info(f"Suitability analysis completed in {processing_time:.1f} seconds")
        
        return result
        
    def batch_analysis(
        self,
        datasets: List[Dict[str, np.ndarray]],
        analysis_configs: Optional[List[Dict[str, Any]]] = None,
        dataset_names: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Perform batch suitability analysis on multiple datasets.
        
        Args:
            datasets: List of datasets with solar_irradiance and cloud_frequency
            analysis_configs: Optional list of analysis configurations
            dataset_names: Optional names for datasets
            
        Returns:
            dict: Batch analysis results
        """
        self.logger.info(f"Starting batch analysis of {len(datasets)} datasets")
        
        # Generate dataset names if not provided
        if dataset_names is None:
            dataset_names = [f"dataset_{i+1}" for i in range(len(datasets))]
            
        # Use default config for all datasets if not provided
        if analysis_configs is None:
            analysis_configs = [{}] * len(datasets)
            
        batch_results = {}
        
        for i, (dataset, config, name) in enumerate(zip(datasets, analysis_configs, dataset_names)):
            self.logger.info(f"Analyzing dataset {i+1}/{len(datasets)}: {name}")
            
            # Extract required data
            solar_irradiance = dataset.get('solar_irradiance')
            cloud_frequency = dataset.get('cloud_frequency')
            
            if solar_irradiance is None or cloud_frequency is None:
                self.logger.warning(f"Missing required data in dataset {name}")
                continue
                
            # Extract optional data
            additional_metrics = {k: v for k, v in dataset.items() 
                                if k not in ['solar_irradiance', 'cloud_frequency']}
            
            # Perform analysis
            try:
                result = self.analyze_suitability(
                    solar_irradiance=solar_irradiance,
                    cloud_frequency=cloud_frequency,
                    additional_metrics=additional_metrics if additional_metrics else None,
                    **config
                )
                
                batch_results[name] = result
                
            except Exception as e:
                self.logger.error(f"Error analyzing dataset {name}: {str(e)}")
                batch_results[name] = {'error': str(e)}
                
        # Calculate batch comparison statistics
        comparison_stats = self._calculate_batch_comparison_stats(batch_results)
        
        return {
            'batch_results': batch_results,
            'comparison_statistics': comparison_stats,
            'metadata': {
                'num_datasets': len(datasets),
                'successful_analyses': len([r for r in batch_results.values() if 'error' not in r]),
                'failed_analyses': len([r for r in batch_results.values() if 'error' in r])
            }
        }
        
    def sensitivity_analysis(
        self,
        solar_irradiance: np.ndarray,
        cloud_frequency: np.ndarray,
        parameter_variations: Optional[Dict[str, List[Any]]] = None,
        num_samples: int = 10
    ) -> Dict[str, Any]:
        """
        Perform sensitivity analysis on suitability analysis parameters.
        
        Args:
            solar_irradiance: Solar irradiance array
            cloud_frequency: Cloud frequency array
            parameter_variations: Dictionary of parameter variations to test
            num_samples: Number of samples for each parameter
            
        Returns:
            dict: Sensitivity analysis results
        """
        self.logger.info("Performing sensitivity analysis")
        
        # Default parameter variations
        if parameter_variations is None:
            parameter_variations = {
                'irradiance_weight': [0.4, 0.5, 0.6, 0.7, 0.8],
                'high_threshold': [0.6, 0.65, 0.7, 0.75, 0.8],
                'medium_threshold': [0.3, 0.35, 0.4, 0.45, 0.5]
            }
            
        sensitivity_results = {}
        
        for param_name, param_values in parameter_variations.items():
            self.logger.info(f"Testing sensitivity to {param_name}")
            
            param_results = []
            
            for value in param_values:
                # Create modified configuration
                if param_name == 'irradiance_weight':
                    weights = {
                        'solar_irradiance': value,
                        'cloud_frequency': 1.0 - value
                    }
                    analyzer = SuitabilityAnalyzer(scoring_weights=weights)
                    
                elif param_name in ['high_threshold', 'medium_threshold']:
                    thresholds = self.classifier.thresholds.copy()
                    thresholds[param_name.split('_')[0]] = value
                    analyzer = SuitabilityAnalyzer(classification_thresholds=thresholds)
                    
                else:
                    # For other parameters, use current analyzer
                    analyzer = self
                    
                # Perform analysis
                result = analyzer.analyze_suitability(
                    solar_irradiance, cloud_frequency, apply_spatial_filtering=False
                )
                
                param_results.append({
                    'parameter_value': value,
                    'high_suitability_percentage': result['classification_statistics'][SuitabilityClass.HIGH]['percentage'],
                    'medium_suitability_percentage': result['classification_statistics'][SuitabilityClass.MEDIUM]['percentage'],
                    'mean_score': result['scoring_results']['score_statistics']['mean']
                })
                
            sensitivity_results[param_name] = param_results
            
        return {
            'sensitivity_results': sensitivity_results,
            'parameter_variations': parameter_variations,
            'metadata': {
                'num_parameters_tested': len(parameter_variations),
                'total_analyses': sum(len(values) for values in parameter_variations.values())
            }
        }
        
    def _create_analysis_summary(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary statistics for analysis results."""
        class_stats = analysis_result['classification_statistics']
        area_stats = analysis_result.get('area_statistics')
        
        summary = {
            'suitability_distribution': {
                'high_percentage': class_stats[SuitabilityClass.HIGH]['percentage'],
                'medium_percentage': class_stats[SuitabilityClass.MEDIUM]['percentage'],
                'low_percentage': class_stats[SuitabilityClass.LOW]['percentage']
            },
            'score_statistics': analysis_result['scoring_results']['score_statistics']
        }
        
        if area_stats:
            summary['area_summary'] = {
                'total_suitable_area_km2': area_stats['summary']['total_suitable_area_km2'],
                'high_suitability_area_km2': area_stats[SuitabilityClass.HIGH]['area_km2'],
                'medium_suitability_area_km2': area_stats[SuitabilityClass.MEDIUM]['area_km2']
            }
            
        return summary
        
    def _calculate_batch_comparison_stats(
        self,
        batch_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate comparison statistics for batch analysis."""
        successful_results = {k: v for k, v in batch_results.items() if 'error' not in v}
        
        if len(successful_results) < 2:
            return {}
            
        # Extract key metrics from all successful analyses
        high_percentages = []
        mean_scores = []
        suitable_areas = []
        
        for result in successful_results.values():
            high_percentages.append(
                result['classification_statistics'][SuitabilityClass.HIGH]['percentage']
            )
            mean_scores.append(
                result['scoring_results']['score_statistics']['mean']
            )
            
            if result.get('area_statistics'):
                suitable_areas.append(
                    result['area_statistics']['summary']['total_suitable_area_km2']
                )
                
        comparison_stats = {
            'high_suitability_variation': {
                'min': float(np.min(high_percentages)),
                'max': float(np.max(high_percentages)),
                'mean': float(np.mean(high_percentages)),
                'std': float(np.std(high_percentages))
            },
            'mean_score_variation': {
                'min': float(np.min(mean_scores)),
                'max': float(np.max(mean_scores)),
                'mean': float(np.mean(mean_scores)),
                'std': float(np.std(mean_scores))
            }
        }
        
        if suitable_areas:
            comparison_stats['suitable_area_variation'] = {
                'min': float(np.min(suitable_areas)),
                'max': float(np.max(suitable_areas)),
                'mean': float(np.mean(suitable_areas)),
                'std': float(np.std(suitable_areas))
            }
            
        return comparison_stats


def create_suitability_analyzer(
    scoring_weights: Optional[Dict[str, float]] = None,
    classification_thresholds: Optional[Dict[str, float]] = None,
    spatial_filter_params: Optional[Dict[str, Any]] = None,
    pixel_area_km2: float = 1.0
) -> SuitabilityAnalyzer:
    """
    Convenience function to create a suitability analyzer.
    
    Args:
        scoring_weights: Weights for suitability scoring
        classification_thresholds: Thresholds for classification
        spatial_filter_params: Parameters for spatial filtering
        pixel_area_km2: Area per pixel in km²
        
    Returns:
        SuitabilityAnalyzer: Initialized suitability analyzer
    """
    return SuitabilityAnalyzer(
        scoring_weights=scoring_weights,
        classification_thresholds=classification_thresholds,
        spatial_filter_params=spatial_filter_params,
        pixel_area_km2=pixel_area_km2
    )


def analyze_solar_suitability(
    solar_irradiance: np.ndarray,
    cloud_frequency: np.ndarray,
    irradiance_weight: float = 0.6,
    cloud_weight: float = 0.4,
    high_threshold: float = 0.7,
    medium_threshold: float = 0.4,
    pixel_area_km2: float = 1.0,
    apply_spatial_filtering: bool = True
) -> Dict[str, Any]:
    """
    Simple convenience function for solar suitability analysis.
    
    Args:
        solar_irradiance: Solar irradiance array (W/m²)
        cloud_frequency: Cloud frequency array (0-1)
        irradiance_weight: Weight for solar irradiance
        cloud_weight: Weight for cloud frequency
        high_threshold: Threshold for high suitability
        medium_threshold: Threshold for medium suitability
        pixel_area_km2: Area per pixel in km²
        apply_spatial_filtering: Whether to apply spatial filtering
        
    Returns:
        dict: Suitability analysis results
    """
    # Create analyzer with specified parameters
    scoring_weights = {
        'solar_irradiance': irradiance_weight,
        'cloud_frequency': cloud_weight
    }
    
    classification_thresholds = {
        'high': high_threshold,
        'medium': medium_threshold,
        'low': 0.0
    }
    
    analyzer = create_suitability_analyzer(
        scoring_weights=scoring_weights,
        classification_thresholds=classification_thresholds,
        pixel_area_km2=pixel_area_km2
    )
    
    return analyzer.analyze_suitability(
        solar_irradiance=solar_irradiance,
        cloud_frequency=cloud_frequency,
        apply_spatial_filtering=apply_spatial_filtering
    )