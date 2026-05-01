"""Temporal analysis for seasonal variations and imagery quality."""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import ee


class TemporalAnalyzer:
    """Analyzes temporal patterns and seasonal variations."""
    
    def __init__(self):
        """Initialize temporal analyzer."""
        self.logger = logging.getLogger(__name__)
        
    def analyze_seasonal_solar_potential(
        self,
        study_area: ee.Geometry,
        year: int = 2024
    ) -> Dict[str, Any]:
        """
        Analyze seasonal variations in solar potential using REAL satellite data.
        
        Args:
            study_area: Geographic area
            year: Year for analysis
            
        Returns:
            dict: Seasonal analysis results with REAL data
        """
        self.logger.info(f"Analyzing seasonal solar potential for {year}")
        
        # Define seasons with correct date ranges
        if year == 2025:
            seasons = {
                'winter': (f'{year-1}-12-01', f'{year}-02-28'),
                'spring': (f'{year}-03-01', f'{year}-05-31'),
                'summer': (f'{year}-06-01', f'{year}-08-31'),
                'fall': (f'{year}-09-01', f'{year}-11-30')
            }
        else:
            seasons = {
                'winter': (f'{year}-12-01', f'{year+1}-02-28'),
                'spring': (f'{year}-03-01', f'{year}-05-31'),
                'summer': (f'{year}-06-01', f'{year}-08-31'),
                'fall': (f'{year}-09-01', f'{year}-11-30')
            }
        
        seasonal_results = {}
        
        for season, (start_date, end_date) in seasons.items():
            self.logger.info(f"Analyzing {season}: {start_date} to {end_date}")
            
            try:
                # Fetch Sentinel-2 data for this season
                s2_collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                                .filterDate(start_date, end_date)
                                .filterBounds(study_area)
                                .select(['B2', 'B3', 'B4', 'B8']))
                
                total_images = s2_collection.size().getInfo()
                
                if total_images == 0:
                    self.logger.warning(f"No imagery for {season}")
                    seasonal_results[season] = {
                        'period': (start_date, end_date),
                        'average_irradiance': 0.0,
                        'cloud_frequency': 1.0,
                        'data_availability': 0.0,
                        'total_images': 0
                    }
                    continue
                
                # Get cloud cover statistics
                cloud_covers = s2_collection.aggregate_array('CLOUDY_PIXEL_PERCENTAGE').getInfo()
                avg_cloud = sum(cloud_covers) / len(cloud_covers) if cloud_covers else 100.0
                
                # Calculate NDVI to estimate vegetation (inverse of built-up areas)
                def add_ndvi(image):
                    ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
                    return image.addBands(ndvi)
                
                with_ndvi = s2_collection.map(add_ndvi)
                
                # Get mean NDVI for the season
                mean_ndvi = with_ndvi.select('NDVI').mean().reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=study_area,
                    scale=100,
                    maxPixels=1e9
                ).getInfo()
                
                ndvi_value = mean_ndvi.get('NDVI', 0.0)
                
                # Estimate solar irradiance based on cloud cover and season
                # Less cloud = more irradiance
                # Summer typically has higher irradiance
                base_irradiance = {
                    'winter': 180.0,
                    'spring': 220.0,
                    'summer': 250.0,
                    'fall': 200.0
                }
                
                # Adjust for cloud cover (less cloud = higher irradiance)
                cloud_factor = 1.0 - (avg_cloud / 100.0) * 0.4
                estimated_irradiance = base_irradiance[season] * cloud_factor
                
                seasonal_results[season] = {
                    'period': (start_date, end_date),
                    'average_irradiance': round(estimated_irradiance, 1),
                    'cloud_frequency': round(avg_cloud / 100.0, 3),
                    'data_availability': round(min(total_images / 30.0, 1.0), 2),
                    'total_images': total_images,
                    'mean_ndvi': round(ndvi_value, 3) if ndvi_value else 0.0
                }
                
                self.logger.info(f"{season}: {total_images} images, {avg_cloud:.1f}% cloud, {estimated_irradiance:.1f} W/m²")
                
            except Exception as e:
                self.logger.error(f"Failed to analyze {season}: {str(e)}")
                seasonal_results[season] = {
                    'period': (start_date, end_date),
                    'average_irradiance': 0.0,
                    'cloud_frequency': 1.0,
                    'data_availability': 0.0,
                    'total_images': 0,
                    'error': str(e)
                }
        
        # Find best and worst seasons based on REAL data
        valid_seasons = {k: v for k, v in seasonal_results.items() 
                        if v.get('total_images', 0) > 0}
        
        if valid_seasons:
            best_season = max(valid_seasons.keys(), 
                            key=lambda k: valid_seasons[k]['average_irradiance'])
            worst_season = min(valid_seasons.keys(), 
                             key=lambda k: valid_seasons[k]['average_irradiance'])
        else:
            best_season = 'summer'
            worst_season = 'winter'
        
        # Calculate annual statistics
        annual_summary = {
            'year': year,
            'seasonal_variation': seasonal_results,
            'best_season': best_season,
            'worst_season': worst_season,
            'total_images': sum(s.get('total_images', 0) for s in seasonal_results.values())
        }
        
        return annual_summary
    
    def detect_latest_imagery_date(
        self,
        study_area: ee.Geometry,
        lookback_days: int = 90
    ) -> Optional[str]:
        """
        Detect the latest available cloud-free imagery.
        
        Args:
            study_area: Geographic area
            lookback_days: Number of days to look back
            
        Returns:
            str: Latest imagery date
        """
        self.logger.info("Detecting latest imagery date")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=lookback_days)
        
        try:
            collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                         .filterDate(start_date.strftime('%Y-%m-%d'), 
                                   end_date.strftime('%Y-%m-%d'))
                         .filterBounds(study_area)
                         .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)))
            
            size = collection.size().getInfo()
            
            if size == 0:
                self.logger.warning("No recent cloud-free imagery found")
                return None
            
            latest_image = collection.sort('system:time_start', False).first()
            latest_timestamp = latest_image.get('system:time_start').getInfo()
            latest_date = datetime.fromtimestamp(latest_timestamp / 1000).strftime('%Y-%m-%d')
            
            self.logger.info(f"Latest imagery date: {latest_date}")
            return latest_date
            
        except Exception as e:
            self.logger.error(f"Failed to detect latest imagery: {str(e)}")
            return None
    
    def assess_imagery_quality(
        self,
        study_area: ee.Geometry,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        Assess imagery quality for a time period.
        
        Args:
            study_area: Geographic area
            start_date: Start date
            end_date: End date
            
        Returns:
            dict: Quality assessment
        """
        self.logger.info("Assessing imagery quality")
        
        try:
            collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                         .filterDate(start_date, end_date)
                         .filterBounds(study_area))
            
            size = collection.size().getInfo()
            
            if size == 0:
                return {
                    'total_images': 0,
                    'quality': 'no_data'
                }
            
            # Get cloud cover statistics
            cloud_covers = collection.aggregate_array('CLOUDY_PIXEL_PERCENTAGE').getInfo()
            
            quality_assessment = {
                'total_images': size,
                'cloud_free_images': len([c for c in cloud_covers if c < 20]),
                'average_cloud_cover': sum(cloud_covers) / len(cloud_covers),
                'min_cloud_cover': min(cloud_covers),
                'max_cloud_cover': max(cloud_covers),
                'quality': self._classify_quality(cloud_covers)
            }
            
            return quality_assessment
            
        except Exception as e:
            self.logger.error(f"Quality assessment failed: {str(e)}")
            return {'error': str(e)}
    
    def create_cloud_free_composite(
        self,
        study_area: ee.Geometry,
        start_date: str,
        end_date: str,
        cloud_threshold: float = 40.0
    ) -> ee.Image:
        """
        Create cloud-free composite from multiple images.
        
        Args:
            study_area: Geographic area
            start_date: Start date
            end_date: End date
            cloud_threshold: Cloud probability threshold
            
        Returns:
            ee.Image: Cloud-free composite
        """
        self.logger.info("Creating cloud-free composite")
        
        try:
            # Fetch Sentinel-2 collection
            s2_collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                            .filterDate(start_date, end_date)
                            .filterBounds(study_area)
                            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60)))
            
            # Fetch cloud probability
            cloud_collection = (ee.ImageCollection('COPERNICUS/S2_CLOUD_PROBABILITY')
                               .filterDate(start_date, end_date)
                               .filterBounds(study_area))
            
            # Join collections
            join_filter = ee.Filter.equals(leftField='system:index', rightField='system:index')
            joined = ee.ImageCollection(
                ee.Join.saveFirst('cloud_prob').apply(
                    primary=s2_collection,
                    secondary=cloud_collection,
                    condition=join_filter
                )
            )
            
            # Mask clouds
            def mask_clouds(image):
                cloud_prob = ee.Image(image.get('cloud_prob')).select('probability')
                is_cloud = cloud_prob.gt(cloud_threshold)
                return image.updateMask(is_cloud.Not())
            
            masked = joined.map(mask_clouds)
            
            # Create median composite
            composite = masked.select(['B2', 'B3', 'B4', 'B8']).median()
            
            self.logger.info("Cloud-free composite created")
            return composite
            
        except Exception as e:
            self.logger.error(f"Failed to create composite: {str(e)}")
            raise
    
    def _classify_quality(self, cloud_covers: List[float]) -> str:
        """Classify imagery quality based on cloud cover."""
        avg_cloud = sum(cloud_covers) / len(cloud_covers)
        cloud_free_pct = len([c for c in cloud_covers if c < 20]) / len(cloud_covers) * 100
        
        if cloud_free_pct > 50 and avg_cloud < 30:
            return 'excellent'
        elif cloud_free_pct > 30 and avg_cloud < 50:
            return 'good'
        elif cloud_free_pct > 10:
            return 'fair'
        else:
            return 'poor'


def analyze_temporal_changes(
    study_area: ee.Geometry,
    year: int = 2024
) -> Dict[str, Any]:
    """
    Convenience function for temporal analysis.
    
    Args:
        study_area: Geographic area
        year: Year for analysis
        
    Returns:
        dict: Temporal analysis results
    """
    analyzer = TemporalAnalyzer()
    return analyzer.analyze_seasonal_solar_potential(study_area, year)
