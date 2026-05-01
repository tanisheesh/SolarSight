"""Building ranking system for installation priority."""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
import geopandas as gpd


class BuildingRanker:
    """Ranks buildings by solar installation potential and priority."""
    
    def __init__(self):
        """Initialize building ranker."""
        self.logger = logging.getLogger(__name__)
        
    def rank_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        ranking_criteria: Optional[Dict[str, float]] = None
    ) -> gpd.GeoDataFrame:
        """
        Rank buildings from highest to lowest potential.
        
        Args:
            buildings_gdf: GeoDataFrame with buildings and suitability scores
            ranking_criteria: Weights for ranking criteria
            
        Returns:
            GeoDataFrame: Buildings ranked by priority
        """
        self.logger.info(f"Ranking {len(buildings_gdf)} buildings by potential")
        
        # Default ranking criteria
        if ranking_criteria is None:
            ranking_criteria = {
                'suitability_score': 0.40,
                'annual_energy_kwh': 0.30,
                'rooftop_area_m2': 0.15,
                'accessibility_score': 0.15
            }
        
        # Calculate composite ranking score
        buildings_gdf['ranking_score'] = 0.0
        
        for criterion, weight in ranking_criteria.items():
            if criterion in buildings_gdf.columns:
                # Normalize criterion to 0-1 scale
                values = buildings_gdf[criterion].fillna(0)
                if values.max() > 0:
                    normalized = (values - values.min()) / (values.max() - values.min())
                else:
                    normalized = 0
                
                buildings_gdf['ranking_score'] += weight * normalized
        
        # Sort by ranking score
        buildings_gdf = buildings_gdf.sort_values('ranking_score', ascending=False)
        
        # Add rank number
        buildings_gdf['priority_rank'] = range(1, len(buildings_gdf) + 1)
        
        self.logger.info("Building ranking complete")
        
        return buildings_gdf
    
    def get_top_buildings(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        n: int = 10,
        min_suitability: float = 0.5
    ) -> gpd.GeoDataFrame:
        """
        Get top N buildings by potential.
        
        Args:
            buildings_gdf: Ranked buildings
            n: Number of top buildings to return
            min_suitability: Minimum suitability score threshold
            
        Returns:
            GeoDataFrame: Top N buildings
        """
        # Filter by minimum suitability
        suitable = buildings_gdf[
            buildings_gdf['suitability_score'] >= min_suitability
        ]
        
        # Get top N
        top_buildings = suitable.head(n)
        
        self.logger.info(f"Selected top {len(top_buildings)} buildings")
        
        return top_buildings
    
    def create_priority_tiers(
        self,
        buildings_gdf: gpd.GeoDataFrame
    ) -> gpd.GeoDataFrame:
        """
        Create priority tiers (Tier 1, 2, 3) for installation planning.
        
        Args:
            buildings_gdf: Ranked buildings
            
        Returns:
            GeoDataFrame: Buildings with priority tiers
        """
        self.logger.info("Creating priority tiers")
        
        total_buildings = len(buildings_gdf)
        
        # Define tier thresholds
        tier1_threshold = int(total_buildings * 0.20)  # Top 20%
        tier2_threshold = int(total_buildings * 0.50)  # Next 30%
        
        def assign_tier(rank):
            if rank <= tier1_threshold:
                return 'Tier 1 - High Priority'
            elif rank <= tier2_threshold:
                return 'Tier 2 - Medium Priority'
            else:
                return 'Tier 3 - Low Priority'
        
        buildings_gdf['priority_tier'] = buildings_gdf['priority_rank'].apply(assign_tier)
        
        # Log tier distribution
        tier_counts = buildings_gdf['priority_tier'].value_counts()
        self.logger.info(f"Tier distribution: {tier_counts.to_dict()}")
        
        return buildings_gdf
    
    def generate_installation_priority_list(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        top_n: int = 100
    ) -> pd.DataFrame:
        """
        Generate installation priority list with key metrics.
        
        Args:
            buildings_gdf: Ranked buildings
            top_n: Number of buildings to include
            
        Returns:
            DataFrame: Priority list with key metrics
        """
        self.logger.info(f"Generating installation priority list (top {top_n})")
        
        # Select top buildings
        top_buildings = buildings_gdf.head(top_n)
        
        # Select key columns for priority list
        priority_columns = [
            'priority_rank',
            'building_id',
            'classification',
            'suitability_score',
            'suitability_class',
            'annual_energy_kwh',
            'num_panels',
            'panel_capacity_kw',
            'rooftop_area_m2',
            'usable_area_m2'
        ]
        
        # Filter to available columns
        available_columns = [col for col in priority_columns if col in top_buildings.columns]
        
        priority_list = top_buildings[available_columns].copy()
        
        # Round numeric columns
        numeric_columns = priority_list.select_dtypes(include=[np.number]).columns
        priority_list[numeric_columns] = priority_list[numeric_columns].round(2)
        
        return priority_list
    
    def calculate_cumulative_potential(
        self,
        buildings_gdf: gpd.GeoDataFrame
    ) -> Dict[str, Any]:
        """
        Calculate cumulative potential across ranked buildings.
        
        Args:
            buildings_gdf: Ranked buildings
            
        Returns:
            dict: Cumulative potential statistics
        """
        self.logger.info("Calculating cumulative potential")
        
        # Calculate cumulative sums
        buildings_gdf['cumulative_energy_kwh'] = buildings_gdf['annual_energy_kwh'].cumsum()
        buildings_gdf['cumulative_capacity_kw'] = buildings_gdf['panel_capacity_kw'].cumsum()
        buildings_gdf['cumulative_area_m2'] = buildings_gdf['rooftop_area_m2'].cumsum()
        
        # Calculate statistics
        total_energy = buildings_gdf['annual_energy_kwh'].sum()
        total_capacity = buildings_gdf['panel_capacity_kw'].sum()
        total_area = buildings_gdf['rooftop_area_m2'].sum()
        
        # Find how many buildings needed for 80% of potential
        energy_80_pct = total_energy * 0.8
        buildings_for_80_pct = len(
            buildings_gdf[buildings_gdf['cumulative_energy_kwh'] <= energy_80_pct]
        )
        
        result = {
            'total_buildings': len(buildings_gdf),
            'total_annual_energy_kwh': float(total_energy),
            'total_capacity_kw': float(total_capacity),
            'total_rooftop_area_m2': float(total_area),
            'buildings_for_80_percent_potential': buildings_for_80_pct,
            'efficiency_ratio': buildings_for_80_pct / len(buildings_gdf) if len(buildings_gdf) > 0 else 0
        }
        
        return result


def rank_buildings_by_potential(
    buildings_gdf: gpd.GeoDataFrame,
    ranking_criteria: Optional[Dict[str, float]] = None,
    create_tiers: bool = True
) -> gpd.GeoDataFrame:
    """
    Convenience function to rank buildings by potential.
    
    Args:
        buildings_gdf: Buildings with suitability scores
        ranking_criteria: Ranking criteria weights
        create_tiers: Whether to create priority tiers
        
    Returns:
        GeoDataFrame: Ranked buildings
    """
    ranker = BuildingRanker()
    ranked = ranker.rank_buildings(buildings_gdf, ranking_criteria)
    
    if create_tiers:
        ranked = ranker.create_priority_tiers(ranked)
    
    return ranked
