"""Precision suitability scoring at 10m resolution for building-level analysis."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd


class PrecisionScorer:
    """Calculates building-specific suitability scores at high resolution."""
    
    def __init__(
        self,
        weights: Optional[Dict[str, float]] = None,
        classification_thresholds: Optional[Dict[str, float]] = None
    ):
        """
        Initialize precision scorer.
        
        Args:
            weights: Scoring weights for different factors
            classification_thresholds: Thresholds for suitability classification
        """
        self.logger = logging.getLogger(__name__)
        
        # Default weights for precision scoring
        self.weights = weights or {
            'solar_irradiance': 0.35,
            'cloud_frequency': 0.20,
            'rooftop_area': 0.15,
            'accessibility': 0.15,
            'structural_quality': 0.15
        }
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        # Classification thresholds
        self.thresholds = classification_thresholds or {
            'high': 0.70,
            'medium': 0.40
        }
        
    def calculate_building_suitability(
        self,
        building: gpd.GeoSeries,
        solar_analysis: Dict[str, Any],
        shading_analysis: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive suitability score for a building.
        
        Args:
            building: Building with attributes
            solar_analysis: Solar potential analysis results
            shading_analysis: Shading analysis results (optional)
            
        Returns:
            dict: Suitability scoring results
        """
        # Extract metrics
        irradiance = solar_analysis.get('mean_irradiance_w_m2', 0)
        if irradiance == 0:
            irradiance = solar_analysis.get('effective_irradiance_w_m2', 200)
        
        # Cloud frequency should come from solar analysis
        cloud_freq = solar_analysis.get('cloud_frequency', 0.25)
        rooftop_area = building.get('rooftop_area_m2', 0)
        if rooftop_area == 0:
            rooftop_area = solar_analysis.get('rooftop_area_m2', 100)
        
        # Normalize metrics
        irradiance_score = self._normalize_irradiance(irradiance)
        cloud_score = 1.0 - cloud_freq  # Lower cloud frequency = higher score
        area_score = self._normalize_area(rooftop_area)
        
        # Calculate accessibility score
        accessibility_score = self._calculate_accessibility_score(building)
        
        # Calculate structural quality score
        structural_score = self._calculate_structural_quality(building, shading_analysis)
        
        # Calculate weighted suitability score
        suitability_score = (
            self.weights['solar_irradiance'] * irradiance_score +
            self.weights['cloud_frequency'] * cloud_score +
            self.weights['rooftop_area'] * area_score +
            self.weights['accessibility'] * accessibility_score +
            self.weights['structural_quality'] * structural_score
        )
        
        # Classify suitability
        suitability_class = self._classify_suitability(suitability_score)
        
        result = {
            'suitability_score': float(suitability_score),
            'suitability_class': suitability_class,
            'component_scores': {
                'irradiance': float(irradiance_score),
                'cloud': float(cloud_score),
                'area': float(area_score),
                'accessibility': float(accessibility_score),
                'structural': float(structural_score)
            },
            'weights_used': self.weights
        }
        
        return result
    
    def batch_score_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """
        Calculate suitability scores for multiple buildings.
        
        Args:
            buildings_gdf: GeoDataFrame with buildings and solar analysis
            
        Returns:
            GeoDataFrame: Buildings with suitability scores
        """
        self.logger.info(f"Calculating precision suitability for {len(buildings_gdf)} buildings")
        
        scores = []
        
        for idx, building in buildings_gdf.iterrows():
            # Prepare solar analysis dict
            solar_analysis = {
                'effective_irradiance_w_m2': building.get('effective_irradiance_w_m2', 0),
                'shading_factor': building.get('shading_factor', 0.8)
            }
            
            # Calculate suitability
            score_result = self.calculate_building_suitability(building, solar_analysis)
            scores.append(score_result)
        
        # Add scores to GeoDataFrame
        buildings_gdf['suitability_score'] = [s['suitability_score'] for s in scores]
        buildings_gdf['suitability_class'] = [s['suitability_class'] for s in scores]
        buildings_gdf['irradiance_score'] = [s['component_scores']['irradiance'] for s in scores]
        buildings_gdf['accessibility_score'] = [s['component_scores']['accessibility'] for s in scores]
        buildings_gdf['structural_score'] = [s['component_scores']['structural'] for s in scores]
        
        self.logger.info("Precision scoring complete")
        
        return buildings_gdf
    
    def _normalize_irradiance(self, irradiance: float) -> float:
        """Normalize irradiance to 0-1 scale."""
        # Typical range: 100-300 W/m² effective
        min_irr = 100
        max_irr = 300
        
        normalized = (irradiance - min_irr) / (max_irr - min_irr)
        return max(0.0, min(1.0, normalized))
    
    def _normalize_area(self, area_m2: float) -> float:
        """Normalize rooftop area to 0-1 scale."""
        # Scoring based on area ranges
        if area_m2 < 50:
            return 0.3  # Too small
        elif area_m2 < 100:
            return 0.6  # Small but viable
        elif area_m2 < 500:
            return 0.9  # Good size
        else:
            return 1.0  # Large rooftop
    
    def _calculate_accessibility_score(self, building: gpd.GeoSeries) -> float:
        """Calculate rooftop accessibility score."""
        # Factors: building type, height, location
        
        building_type = building.get('classification', 'unknown') or 'unknown'
        try:
            h = building.get('height')
            height = float(h) if h is not None and str(h) not in ('nan', 'None', '') else 10.0
        except (ValueError, TypeError):
            height = 10.0
        try:
            l = building.get('levels')
            levels = int(float(l)) if l is not None and str(l) not in ('nan', 'None', '') else 2
        except (ValueError, TypeError):
            levels = 2
        
        # Base score by building type
        type_scores = {
            'residential': 0.7,  # Moderate access
            'commercial': 0.9,   # Good access
            'industrial': 0.95,  # Excellent access
            'institutional': 0.85,
            'unknown': 0.6
        }
        
        base_score = type_scores.get(building_type, 0.6)
        
        # Adjust for height (lower buildings = easier access)
        if height < 10:
            height_factor = 1.0
        elif height < 20:
            height_factor = 0.9
        else:
            height_factor = 0.7
        
        accessibility_score = base_score * height_factor
        
        return accessibility_score
    
    def _calculate_structural_quality(
        self,
        building: gpd.GeoSeries,
        shading_analysis: Optional[Dict[str, Any]]
    ) -> float:
        """Calculate structural quality and rooftop condition score."""
        # Factors: building age (if available), shading, roof type
        
        # Base structural score
        structural_score = 0.8  # Default assumption
        
        # Adjust for shading (less shading = better quality score)
        if shading_analysis:
            shading_factor = shading_analysis.get('shading_factor', 0.8)
            structural_score *= (0.7 + 0.3 * shading_factor)
        
        # Adjust for building type (some types have better structural integrity)
        building_type = building.get('classification', 'unknown')
        
        if building_type == 'industrial':
            structural_score *= 1.1  # Industrial buildings often have strong roofs
        elif building_type == 'residential':
            structural_score *= 0.95  # May need reinforcement
        
        return min(1.0, structural_score)
    
    def _classify_suitability(self, score: float) -> str:
        """Classify suitability score into categories using configured thresholds."""
        if score >= self.thresholds['high']:
            return 'high'
        elif score >= self.thresholds['medium']:
            return 'medium'
        else:
            return 'low'
    
    def assess_rooftop_quality(
        self,
        building: gpd.GeoSeries
    ) -> Dict[str, Any]:
        """
        Assess rooftop quality (flat vs sloped, material type).
        
        Args:
            building: Building with attributes
            
        Returns:
            dict: Rooftop quality assessment
        """
        # Estimate roof type from building characteristics
        building_type = building.get('classification', 'unknown')
        area = building.get('rooftop_area_m2', 0)
        
        # Estimate roof slope
        if building_type in ['industrial', 'commercial']:
            roof_type = 'flat'
            slope_degrees = 5
            quality_score = 0.95  # Flat roofs are ideal
        else:
            roof_type = 'sloped'
            slope_degrees = 25
            quality_score = 0.80  # Sloped roofs are acceptable
        
        # Estimate material (simplified)
        if building_type == 'industrial':
            material = 'metal'
            material_score = 0.90
        elif building_type == 'commercial':
            material = 'concrete'
            material_score = 0.95
        else:
            material = 'tile'
            material_score = 0.75
        
        overall_quality = (quality_score + material_score) / 2
        
        return {
            'roof_type': roof_type,
            'estimated_slope_degrees': slope_degrees,
            'estimated_material': material,
            'quality_score': overall_quality,
            'suitable_for_panels': overall_quality > 0.6
        }


def create_precision_scorer(
    weights: Optional[Dict[str, float]] = None
) -> PrecisionScorer:
    """
    Convenience function to create a precision scorer.
    
    Args:
        weights: Scoring weights
        
    Returns:
        PrecisionScorer: Initialized precision scorer
    """
    return PrecisionScorer(weights)


def score_buildings_precision(
    buildings_gdf: gpd.GeoDataFrame,
    weights: Optional[Dict[str, float]] = None
) -> gpd.GeoDataFrame:
    """
    Convenience function for precision building scoring.
    
    Args:
        buildings_gdf: Buildings with solar analysis
        weights: Scoring weights
        
    Returns:
        GeoDataFrame: Buildings with suitability scores
    """
    scorer = create_precision_scorer(weights)
    return scorer.batch_score_buildings(buildings_gdf)
