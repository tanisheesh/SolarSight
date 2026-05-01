"""Precision output generation for building-level analysis."""

import logging
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import geopandas as gpd
from datetime import datetime
import simplekml


class PrecisionExporter:
    """Exports building-level analysis results in various formats."""
    
    def __init__(self, output_dir: str = "outputs/precision"):
        """
        Initialize precision exporter.
        
        Args:
            output_dir: Output directory path
        """
        self.logger = logging.getLogger(__name__)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def export_building_csv(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        filename: str = "buildings_analysis.csv"
    ) -> str:
        """
        Export building-by-building analysis to CSV.
        
        Args:
            buildings_gdf: Buildings with analysis results
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info("Exporting building analysis to CSV")
        
        output_path = self.output_dir / filename
        
        # Select columns for export
        export_columns = [
            'building_id', 'classification', 'rooftop_area_m2', 'usable_area_m2',
            'suitability_score', 'suitability_class', 'annual_energy_kwh',
            'num_panels', 'panel_capacity_kw', 'mean_irradiance_w_m2',
            'priority_rank', 'priority_tier'
        ]
        
        # Filter to available columns
        available_columns = [col for col in export_columns if col in buildings_gdf.columns]
        
        # Add coordinates
        buildings_gdf['centroid_lon'] = buildings_gdf.geometry.centroid.x
        buildings_gdf['centroid_lat'] = buildings_gdf.geometry.centroid.y
        available_columns.extend(['centroid_lon', 'centroid_lat'])
        
        # Export
        export_df = buildings_gdf[available_columns].copy()
        export_df.to_csv(output_path, index=False)
        
        self.logger.info(f"Exported CSV to {output_path}")
        
        return str(output_path)
    
    def export_kml(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        filename: str = "buildings_solar_potential.kml"
    ) -> str:
        """
        Export buildings to KML for Google Earth visualization.
        
        Args:
            buildings_gdf: Buildings with analysis
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info("Exporting to KML")
        
        output_path = self.output_dir / filename
        
        kml = simplekml.Kml()
        
        # Color mapping
        color_map = {
            'high': simplekml.Color.green,
            'medium': simplekml.Color.orange,
            'low': simplekml.Color.red
        }
        
        for idx, building in buildings_gdf.iterrows():
            # Get building info
            building_id = building.get('building_id', f'building_{idx}')
            suitability = building.get('suitability_class', 'low')
            annual_energy = building.get('annual_energy_kwh', 0)
            
            # Create polygon
            coords = list(building.geometry.exterior.coords)
            pol = kml.newpolygon(name=building_id)
            pol.outerboundaryis = coords
            
            # Set style
            pol.style.polystyle.color = color_map.get(suitability, simplekml.Color.gray)
            pol.style.polystyle.outline = 1
            
            # Add description
            pol.description = self._create_kml_description(building)
        
        kml.save(str(output_path))
        
        self.logger.info(f"Exported KML to {output_path}")
        
        return str(output_path)
    
    def export_geojson(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        filename: str = "buildings_analysis.geojson"
    ) -> str:
        """
        Export buildings to GeoJSON for GIS integration.
        
        Args:
            buildings_gdf: Buildings with analysis
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info("Exporting to GeoJSON")
        
        output_path = self.output_dir / filename
        
        buildings_gdf.to_file(output_path, driver='GeoJSON')
        
        self.logger.info(f"Exported GeoJSON to {output_path}")
        
        return str(output_path)
    
    def export_priority_list(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        top_n: int = 100,
        filename: str = "installation_priority_list.csv"
    ) -> str:
        """
        Export installation priority list.
        
        Args:
            buildings_gdf: Ranked buildings
            top_n: Number of top buildings
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info(f"Exporting top {top_n} priority list")
        
        output_path = self.output_dir / filename
        
        # Select top buildings
        top_buildings = buildings_gdf.head(top_n)
        
        # Create priority list
        priority_data = []
        for idx, building in top_buildings.iterrows():
            priority_data.append({
                'Rank': building.get('priority_rank', idx + 1),
                'Building ID': building.get('building_id', f'bldg_{idx}'),
                'Type': building.get('classification', 'Unknown'),
                'Suitability Score': round(building.get('suitability_score', 0), 2),
                'Annual Energy (kWh)': round(building.get('annual_energy_kwh', 0), 0),
                'Panel Capacity (kW)': round(building.get('panel_capacity_kw', 0), 1),
                'Number of Panels': building.get('num_panels', 0),
                'Rooftop Area (m²)': round(building.get('rooftop_area_m2', 0), 1),
                'Latitude': round(building.geometry.centroid.y, 6),
                'Longitude': round(building.geometry.centroid.x, 6)
            })
        
        priority_df = pd.DataFrame(priority_data)
        priority_df.to_csv(output_path, index=False)
        
        self.logger.info(f"Exported priority list to {output_path}")
        
        return str(output_path)
    
    def export_economic_analysis(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        panel_cost_per_kw: float = 1000.0,
        electricity_rate_per_kwh: float = 0.10,
        filename: str = "economic_analysis.csv"
    ) -> str:
        """
        Export economic analysis with ROI and payback period.
        
        Args:
            buildings_gdf: Buildings with analysis
            panel_cost_per_kw: Installation cost per kW
            electricity_rate_per_kwh: Electricity rate
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info("Exporting economic analysis")
        
        output_path = self.output_dir / filename
        
        economic_data = []
        for idx, building in buildings_gdf.iterrows():
            capacity_kw = building.get('panel_capacity_kw', 0)
            annual_energy = building.get('annual_energy_kwh', 0)
            
            # Calculate economics
            installation_cost = capacity_kw * panel_cost_per_kw
            annual_savings = annual_energy * electricity_rate_per_kwh
            payback_years = installation_cost / annual_savings if annual_savings > 0 else 999
            roi_percent = (annual_savings / installation_cost * 100) if installation_cost > 0 else 0
            
            economic_data.append({
                'Building ID': building.get('building_id', f'bldg_{idx}'),
                'Panel Capacity (kW)': round(capacity_kw, 1),
                'Installation Cost ($)': round(installation_cost, 0),
                'Annual Energy (kWh)': round(annual_energy, 0),
                'Annual Savings ($)': round(annual_savings, 0),
                'Payback Period (years)': round(payback_years, 1),
                'ROI (%)': round(roi_percent, 1),
                'Priority Rank': building.get('priority_rank', idx + 1)
            })
        
        economic_df = pd.DataFrame(economic_data)
        economic_df = economic_df.sort_values('Priority Rank')
        economic_df.to_csv(output_path, index=False)
        
        self.logger.info(f"Exported economic analysis to {output_path}")
        
        return str(output_path)
    
    def export_summary_report(
        self,
        buildings_gdf: gpd.GeoDataFrame,
        analysis_metadata: Dict[str, Any],
        filename: str = "analysis_summary.json"
    ) -> str:
        """
        Export summary report in JSON format.
        
        Args:
            buildings_gdf: Buildings with analysis
            analysis_metadata: Analysis metadata
            filename: Output filename
            
        Returns:
            str: Path to exported file
        """
        self.logger.info("Exporting summary report")
        
        output_path = self.output_dir / filename
        
        # Calculate summary statistics
        summary = {
            'analysis_date': datetime.now().isoformat(),
            'total_buildings': len(buildings_gdf),
            'high_suitability_buildings': len(buildings_gdf[buildings_gdf['suitability_class'] == 'high']),
            'medium_suitability_buildings': len(buildings_gdf[buildings_gdf['suitability_class'] == 'medium']),
            'low_suitability_buildings': len(buildings_gdf[buildings_gdf['suitability_class'] == 'low']),
            'total_annual_energy_kwh': float(buildings_gdf['annual_energy_kwh'].sum()),
            'total_panel_capacity_kw': float(buildings_gdf['panel_capacity_kw'].sum()),
            'total_rooftop_area_m2': float(buildings_gdf['rooftop_area_m2'].sum()),
            'average_suitability_score': float(buildings_gdf['suitability_score'].mean()),
            'metadata': analysis_metadata
        }
        
        with open(output_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        self.logger.info(f"Exported summary report to {output_path}")
        
        return str(output_path)
    
    def _create_kml_description(self, building: gpd.GeoSeries) -> str:
        """Create HTML description for KML placemark."""
        description = f"""
        <![CDATA[
        <h3>Building Solar Potential</h3>
        <table>
            <tr><td><b>Building ID:</b></td><td>{building.get('building_id', 'N/A')}</td></tr>
            <tr><td><b>Type:</b></td><td>{building.get('classification', 'Unknown')}</td></tr>
            <tr><td><b>Suitability:</b></td><td>{building.get('suitability_class', 'N/A')}</td></tr>
            <tr><td><b>Score:</b></td><td>{building.get('suitability_score', 0):.2f}</td></tr>
            <tr><td><b>Annual Energy:</b></td><td>{building.get('annual_energy_kwh', 0):.0f} kWh</td></tr>
            <tr><td><b>Panel Capacity:</b></td><td>{building.get('panel_capacity_kw', 0):.1f} kW</td></tr>
            <tr><td><b>Number of Panels:</b></td><td>{building.get('num_panels', 0)}</td></tr>
            <tr><td><b>Rooftop Area:</b></td><td>{building.get('rooftop_area_m2', 0):.1f} m²</td></tr>
        </table>
        ]]>
        """
        return description.strip()


def export_precision_outputs(
    buildings_gdf: gpd.GeoDataFrame,
    output_dir: str = "outputs/precision",
    formats: List[str] = ['csv', 'kml', 'geojson']
) -> Dict[str, str]:
    """
    Convenience function to export precision outputs in multiple formats.
    
    Args:
        buildings_gdf: Buildings with analysis
        output_dir: Output directory
        formats: List of formats to export
        
    Returns:
        dict: Paths to exported files
    """
    exporter = PrecisionExporter(output_dir)
    
    exported_files = {}
    
    if 'csv' in formats:
        exported_files['csv'] = exporter.export_building_csv(buildings_gdf)
        exported_files['priority_list'] = exporter.export_priority_list(buildings_gdf)
        exported_files['economic'] = exporter.export_economic_analysis(buildings_gdf)
    
    if 'kml' in formats:
        exported_files['kml'] = exporter.export_kml(buildings_gdf)
    
    if 'geojson' in formats:
        exported_files['geojson'] = exporter.export_geojson(buildings_gdf)
    
    return exported_files
