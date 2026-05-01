"""Comprehensive Output Generator — complete analysis reports."""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import io

from streamlit_app.utils.session_state import get_state, set_state


def render():
    st.title("📋 Comprehensive Output Generator")
    st.caption("Generate complete analysis reports with all visualizations and data")
    
    gdf = get_state("buildings_gdf")
    ranked = get_state("ranked_buildings")
    bounds = get_state("analysis_bounds")
    
    if gdf is None or ranked is None:
        st.warning("No analysis data available. Run Fresh Analysis first.")
        if st.button("Go to Fresh Analysis"):
            set_state("current_page", "Analysis")
            st.rerun()
        return
    
    st.markdown("""
Generate a comprehensive analysis package including:
- Executive summary with key metrics
- All visualization maps (suitability, energy, rooftop area, top buildings)
- Detailed building rankings and statistics
- GeoJSON, CSV, Excel, and KML exports
- Installation priority recommendations
    """)
    
    st.markdown("---")
    
    # Report configuration
    st.subheader("Report Configuration")
    
    c1, c2 = st.columns(2)
    
    with c1:
        report_title = st.text_input("Report Title", value="Solar Energy Analysis Report")
        location_name = st.text_input("Location Name", value="Analysis Area")
        
    with c2:
        include_maps = st.checkbox("Include Visualization Maps", value=True)
        include_stats = st.checkbox("Include Statistical Analysis", value=True)
        include_recommendations = st.checkbox("Include Recommendations", value=True)
    
    # Output format
    st.markdown("### Output Formats")
    formats = st.multiselect(
        "Select formats to generate",
        ["PDF Report", "Excel Workbook", "GeoJSON", "CSV", "KML", "Markdown Summary"],
        default=["Excel Workbook", "GeoJSON", "CSV"]
    )
    
    # Map resolution
    if include_maps:
        map_dpi = st.select_slider("Map Resolution (DPI)", [72, 150, 300, 600], value=300)
    else:
        map_dpi = 150
    
    st.markdown("---")
    
    # Generate button
    if st.button("🚀 Generate Comprehensive Output", type="primary"):
        with st.spinner("Generating comprehensive output package..."):
            try:
                # Create output directory
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = Path(f"outputs/comprehensive_{location_name.replace(' ', '_')}_{timestamp}")
                output_dir.mkdir(parents=True, exist_ok=True)
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # 1. Generate summary statistics
                status_text.text("📊 Generating summary statistics...")
                progress_bar.progress(10)
                
                summary_stats = generate_summary_stats(gdf, ranked, bounds)
                
                # Save summary
                summary_path = output_dir / "summary_statistics.txt"
                with open(summary_path, 'w', encoding='utf-8') as f:
                    f.write(f"{report_title}\n")
                    f.write(f"{'=' * len(report_title)}\n\n")
                    f.write(f"Location: {location_name}\n")
                    f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                    f.write(summary_stats)
                
                progress_bar.progress(20)
                
                # 2. Generate maps
                if include_maps:
                    status_text.text("🗺️ Generating visualization maps...")
                    
                    maps_dir = output_dir / "maps"
                    maps_dir.mkdir(exist_ok=True)
                    
                    # Suitability map
                    generate_suitability_map(gdf, bounds, maps_dir / "suitability_map.png", map_dpi)
                    progress_bar.progress(35)
                    
                    # Energy map
                    generate_energy_map(gdf, bounds, maps_dir / "energy_potential_map.png", map_dpi)
                    progress_bar.progress(50)
                    
                    # Top 10 map
                    generate_top10_map(gdf, bounds, maps_dir / "top_10_buildings_map.png", map_dpi)
                    progress_bar.progress(65)
                
                # 3. Export data files
                status_text.text("💾 Exporting data files...")
                
                data_dir = output_dir / "data"
                data_dir.mkdir(exist_ok=True)
                
                if "GeoJSON" in formats:
                    gdf.to_file(data_dir / "buildings.geojson", driver='GeoJSON')
                
                if "CSV" in formats:
                    gdf.drop(columns=['geometry'], errors='ignore').to_csv(
                        data_dir / "buildings.csv", index=False
                    )
                
                if "Excel Workbook" in formats:
                    generate_excel_workbook(gdf, ranked, summary_stats, data_dir / "analysis_report.xlsx")
                
                if "KML" in formats:
                    generate_kml(gdf, data_dir / "buildings.kml")
                
                progress_bar.progress(80)
                
                # 4. Generate recommendations
                if include_recommendations:
                    status_text.text("📝 Generating recommendations...")
                    
                    recommendations = generate_recommendations(gdf, ranked)
                    
                    rec_path = output_dir / "recommendations.txt"
                    with open(rec_path, 'w', encoding='utf-8') as f:
                        f.write(recommendations)
                
                progress_bar.progress(90)
                
                # 5. Create README
                status_text.text("📄 Creating README...")
                
                readme_content = f"""# {report_title}
                
**Location:** {location_name}
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Contents

### Data Files (`data/`)
- `buildings.geojson` - Building footprints with all attributes
- `buildings.csv` - Tabular data (no geometry)
- `analysis_report.xlsx` - Excel workbook with multiple sheets
- `buildings.kml` - Google Earth compatible format

### Maps (`maps/`)
- `suitability_map.png` - Solar installation suitability
- `energy_potential_map.png` - Annual energy potential
- `top_10_buildings_map.png` - Highest priority buildings

### Reports
- `summary_statistics.txt` - Key metrics and statistics
- `recommendations.txt` - Installation recommendations

## Quick Stats

- **Total Buildings:** {len(gdf)}
- **Total Energy Potential:** {sum(b.get('annual_energy_kwh', 0) for b in ranked):,.0f} kWh/year
- **Total Capacity:** {sum(b.get('panel_capacity_kw', 0) for b in ranked):.1f} kW
- **High Suitability Buildings:** {sum(1 for b in ranked if b.get('suitability_class') == 'high')}

## Usage

1. Review `summary_statistics.txt` for overview
2. Open `analysis_report.xlsx` for detailed data
3. View maps in `maps/` folder
4. Import `buildings.geojson` into QGIS/ArcGIS for spatial analysis
5. Use `buildings.kml` in Google Earth for visualization

---
Generated by Solar Sight Analysis System
"""
                
                readme_path = output_dir / "README.md"
                with open(readme_path, 'w', encoding='utf-8') as f:
                    f.write(readme_content)
                
                progress_bar.progress(100)
                status_text.text("✅ Complete!")
                
                # Create ZIP file of entire output
                import zipfile
                
                zip_path = output_dir.parent / f"{output_dir.name}.zip"
                
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file in output_dir.rglob("*"):
                        if file.is_file():
                            arcname = file.relative_to(output_dir.parent)
                            zipf.write(file, arcname)
                
                st.success(f"✅ Comprehensive output generated successfully!")
                st.info(f"📁 Output location: `{output_dir}`")
                
                # Show summary
                st.markdown("---")
                st.subheader("Generated Package Contents")
                
                all_files = list(output_dir.rglob("*"))
                file_list = [str(f.relative_to(output_dir)) for f in all_files if f.is_file()]
                
                # Group files by type
                reports = [f for f in file_list if f.endswith('.txt') or f.endswith('.md')]
                data_files = [f for f in file_list if 'data/' in f]
                map_files = [f for f in file_list if 'maps/' in f]
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown("**📄 Reports**")
                    for f in reports:
                        st.text(f"• {f}")
                
                with col2:
                    st.markdown("**📊 Data Files**")
                    for f in data_files:
                        st.text(f"• {f.split('/')[-1]}")
                
                with col3:
                    st.markdown("**🗺️ Maps**")
                    for f in map_files:
                        st.text(f"• {f.split('/')[-1]}")
                
                # Single download button for ZIP
                st.markdown("---")
                
                with open(zip_path, 'rb') as f:
                    zip_content = f.read()
                
                st.download_button(
                    label="📦 Download Complete Package (ZIP)",
                    data=zip_content,
                    file_name=f"{location_name.replace(' ', '_')}_solar_analysis.zip",
                    mime="application/zip",
                    type="primary",
                    use_container_width=True
                )
                
                st.caption(f"Package size: {len(zip_content) / 1024 / 1024:.2f} MB")
                st.info("💡 Extract the ZIP file to access all reports, data files, and maps")
                
            except Exception as e:
                st.error(f"Failed to generate output: {str(e)}")
                import traceback
                st.code(traceback.format_exc())


def generate_summary_stats(gdf, ranked, bounds):
    """Generate summary statistics text."""
    
    total_buildings = len(gdf)
    total_energy = sum(b.get('annual_energy_kwh', 0) for b in ranked)
    total_capacity = sum(b.get('panel_capacity_kw', 0) for b in ranked)
    total_panels = sum(b.get('num_panels', 0) for b in ranked)
    total_area = sum(b.get('rooftop_area_m2', 0) for b in ranked)
    
    high_count = sum(1 for b in ranked if b.get('suitability_class') == 'high')
    med_count = sum(1 for b in ranked if b.get('suitability_class') == 'medium')
    low_count = sum(1 for b in ranked if b.get('suitability_class') == 'low')
    
    avg_energy = total_energy / total_buildings if total_buildings > 0 else 0
    avg_area = total_area / total_buildings if total_buildings > 0 else 0
    
    summary = f"""SUMMARY STATISTICS
==================

Analysis Area
-------------
Latitude:  {bounds[0]:.6f} to {bounds[1]:.6f}
Longitude: {bounds[2]:.6f} to {bounds[3]:.6f}

Building Statistics
-------------------
Total Buildings:        {total_buildings:,}
Total Rooftop Area:     {total_area:,.1f} m²
Average Building Area:  {avg_area:.1f} m²

Solar Potential
---------------
Total Energy Potential: {total_energy:,.0f} kWh/year
Total Panel Capacity:   {total_capacity:,.1f} kW
Total Solar Panels:     {total_panels:,}
Average Energy/Building: {avg_energy:,.0f} kWh/year

Suitability Distribution
------------------------
High Suitability:   {high_count:,} buildings ({high_count/total_buildings*100:.1f}%)
Medium Suitability: {med_count:,} buildings ({med_count/total_buildings*100:.1f}%)
Low Suitability:    {low_count:,} buildings ({low_count/total_buildings*100:.1f}%)

Top 10 Buildings
----------------
"""
    
    for i, building in enumerate(ranked[:10], 1):
        summary += f"\n{i}. {building.get('building_id', 'N/A')}\n"
        summary += f"   Energy: {building.get('annual_energy_kwh', 0):,.0f} kWh/year\n"
        summary += f"   Capacity: {building.get('panel_capacity_kw', 0):.1f} kW\n"
        summary += f"   Suitability: {building.get('suitability_class', 'N/A').title()}\n"
    
    return summary


def generate_suitability_map(gdf, bounds, output_path, dpi):
    """Generate suitability map."""
    min_lat, max_lat, min_lon, max_lon = bounds
    
    # Validate bounds
    if not all(np.isfinite([min_lat, max_lat, min_lon, max_lon])):
        raise ValueError("Invalid bounds: contains non-finite values")
    
    if min_lat >= max_lat or min_lon >= max_lon:
        raise ValueError(f"Invalid bounds: min must be less than max")
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    color_map = {"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}
    gdf["_color"] = gdf["suitability_class"].map(color_map).fillna("#95a5a6")
    
    # Plot with aspect=None to prevent geopandas from setting aspect
    gdf.plot(ax=ax, color=gdf["_color"], edgecolor="black", linewidth=0.5, alpha=0.8, aspect=None)
    
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Solar Installation Suitability", fontsize=16, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3)
    ax.ticklabel_format(useOffset=False, style="plain")
    
    import matplotlib.patches as mpatches
    patches = [
        mpatches.Patch(color="#2ecc71", label="High"),
        mpatches.Patch(color="#f39c12", label="Medium"),
        mpatches.Patch(color="#e74c3c", label="Low")
    ]
    ax.legend(handles=patches, loc="upper right")
    
    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_energy_map(gdf, bounds, output_path, dpi):
    """Generate energy potential map."""
    min_lat, max_lat, min_lon, max_lon = bounds
    
    # Validate bounds
    if not all(np.isfinite([min_lat, max_lat, min_lon, max_lon])):
        raise ValueError("Invalid bounds: contains non-finite values")
    
    if min_lat >= max_lat or min_lon >= max_lon:
        raise ValueError(f"Invalid bounds: min must be less than max")
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Plot with aspect=None to prevent geopandas from setting aspect
    gdf.plot(ax=ax, column="annual_energy_kwh", cmap="YlOrRd", edgecolor="black",
             linewidth=0.5, legend=True, aspect=None,
             legend_kwds={"label": "Annual Energy (kWh/yr)", "orientation": "vertical"})
    
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Annual Energy Potential", fontsize=16, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3)
    ax.ticklabel_format(useOffset=False, style="plain")
    
    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_top10_map(gdf, bounds, output_path, dpi):
    """Generate top 10 buildings map."""
    min_lat, max_lat, min_lon, max_lon = bounds
    
    # Validate bounds
    if not all(np.isfinite([min_lat, max_lat, min_lon, max_lon])):
        raise ValueError("Invalid bounds: contains non-finite values")
    
    if min_lat >= max_lat or min_lon >= max_lon:
        raise ValueError(f"Invalid bounds: min must be less than max (lat: {min_lat}-{max_lat}, lon: {min_lon}-{max_lon})")
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Check if building_id exists (building analysis) or use index (field analysis)
    if "building_id" in gdf.columns:
        top10_ids = gdf.sort_values("priority_rank").head(10)["building_id"].tolist()
        gdf["_is_top"] = gdf["building_id"].isin(top10_ids)
    else:
        # Field analysis - use index
        top10_indices = gdf.sort_values("priority_rank").head(10).index.tolist()
        gdf["_is_top"] = gdf.index.isin(top10_indices)
    
    # Separate top and non-top buildings
    top_buildings = gdf[gdf["_is_top"]]
    other_buildings = gdf[~gdf["_is_top"]]
    
    # Plot with aspect=None to prevent geopandas from setting aspect
    if len(other_buildings) > 0:
        other_buildings.plot(ax=ax, color="lightgray", edgecolor="black", linewidth=0.5, alpha=0.5, aspect=None)
    
    if len(top_buildings) > 0:
        top_buildings.plot(ax=ax, color="#e74c3c", edgecolor="black", linewidth=1, alpha=0.9, aspect=None)
    
    for _, row in top_buildings.iterrows():
        try:
            c = row.geometry.centroid
            rank = row.get("priority_rank", "?")
            ax.annotate(str(rank), xy=(c.x, c.y), ha="center", fontsize=8,
                       fontweight="bold", color="white",
                       bbox=dict(boxstyle="circle", facecolor="#e74c3c", edgecolor="black"))
        except:
            pass
    
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Top 10 Buildings for Solar Installation", fontsize=16, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3)
    ax.ticklabel_format(useOffset=False, style="plain")
    
    import matplotlib.patches as mpatches
    patches = [
        mpatches.Patch(color="#e74c3c", label="Top 10"),
        mpatches.Patch(color="lightgray", label="Others")
    ]
    ax.legend(handles=patches, loc="upper right")
    
    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_excel_workbook(gdf, ranked, summary_stats, output_path):
    """Generate Excel workbook with multiple sheets."""
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: Summary
        summary_df = pd.DataFrame([line.split(': ') for line in summary_stats.split('\n') 
                                   if ': ' in line], columns=['Metric', 'Value'])
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Sheet 2: All Buildings
        buildings_df = gdf.drop(columns=['geometry'], errors='ignore')
        buildings_df.to_excel(writer, sheet_name='All Buildings', index=False)
        
        # Sheet 3: Top 50
        top50_df = pd.DataFrame(ranked[:50])
        top50_df.to_excel(writer, sheet_name='Top 50 Buildings', index=False)
        
        # Sheet 4: High Suitability
        high_df = buildings_df[buildings_df['suitability_class'] == 'high']
        high_df.to_excel(writer, sheet_name='High Suitability', index=False)


def generate_kml(gdf, output_path):
    """Generate KML file for Google Earth."""
    
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        '<Document>',
        '<name>Solar Analysis Buildings</name>'
    ]
    
    for _, row in gdf.head(100).iterrows():  # Limit to 100 for KML
        try:
            c = row.geometry.centroid
            bid = row.get("building_id", "?")
            score = row.get("suitability_score", 0)
            energy = row.get("annual_energy_kwh", 0)
            
            lines += [
                "<Placemark>",
                f"<name>{bid}</name>",
                f"<description>Score: {score:.2f} | Energy: {energy:.0f} kWh/yr</description>",
                f"<Point><coordinates>{c.x},{c.y},0</coordinates></Point>",
                "</Placemark>"
            ]
        except:
            continue
    
    lines += ["</Document>", "</kml>"]
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))


def generate_recommendations(gdf, ranked):
    """Generate installation recommendations."""
    
    total_energy = sum(b.get('annual_energy_kwh', 0) for b in ranked)
    high_count = sum(1 for b in ranked if b.get('suitability_class') == 'high')
    
    recommendations = f"""INSTALLATION RECOMMENDATIONS
============================

Priority Strategy
-----------------
1. Focus on High Suitability Buildings ({high_count} buildings)
   - These offer the best return on investment
   - Minimal shading and optimal orientation
   - Start with top 20% for pilot program

2. Phased Rollout Approach
   - Phase 1: Top 10 buildings (immediate deployment)
   - Phase 2: Top 50 buildings (6-month timeline)
   - Phase 3: All high suitability buildings (12-month timeline)

3. Technical Considerations
   - Conduct detailed site surveys for top buildings
   - Verify structural capacity for panel installation
   - Check electrical infrastructure compatibility
   - Assess roof condition and remaining lifespan

4. Financial Planning
   - Estimated total investment: ₹{total_energy * 60 / 1000:,.0f} (@ ₹60/W)
   - Expected annual savings: ₹{total_energy * 8:,.0f} (@ ₹8/kWh)
   - Payback period: ~7-8 years
   - 25-year ROI: ~300%

5. Next Steps
   - Engage with building owners/managers
   - Obtain necessary permits and approvals
   - Select qualified solar installers
   - Establish monitoring and maintenance plan

Risk Mitigation
----------------
- Verify building ownership and permissions
- Assess grid connection capacity
- Plan for seasonal variations
- Consider insurance and warranties
- Establish performance guarantees

Monitoring & Evaluation
-----------------------
- Install monitoring systems on all installations
- Track actual vs predicted performance
- Conduct annual maintenance inspections
- Update analysis with real performance data
"""
    
    return recommendations
