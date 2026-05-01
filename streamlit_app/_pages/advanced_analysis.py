"""Advanced Analysis page — MODIS data, CV detection, shading analysis."""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import date
import os
from dotenv import load_dotenv

from streamlit_app.utils.session_state import get_state, set_state

load_dotenv()


def render():
    st.title("🔬 Advanced Analysis")
    st.caption("MODIS data, computer vision detection, and shading analysis")
    
    tab1, tab2, tab3 = st.tabs([
        "🛰️ MODIS Data (1km)",
        "👁️ CV Building Detection",
        "🌑 Shading Analysis"
    ])
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 1: MODIS Data
    # ══════════════════════════════════════════════════════════════════════
    with tab1:
        st.subheader("MODIS Land Surface Temperature (1km Resolution)")
        st.caption("Large-area analysis using MODIS Terra/Aqua satellites")
        
        st.markdown("""
**MODIS vs Sentinel-2:**
- **MODIS**: 1km resolution, daily coverage, better for large regions (>10 km²)
- **Sentinel-2**: 10m resolution, 5-day revisit, better for building-level analysis

Use MODIS for:
- District/city-level surveys
- Initial feasibility studies
- Large solar farm site selection
        """)
        
        bounds = get_state("analysis_bounds")
        
        if bounds is None:
            st.warning("Define analysis area first")
            if st.button("Go to Fresh Analysis"):
                set_state("current_page", "Analysis")
                st.rerun()
            return
        
        # Date range
        c1, c2 = st.columns(2)
        start_date = c1.date_input("Start Date", value=date(2025, 1, 1), key="modis_start")
        end_date = c2.date_input("End Date", value=date(2025, 12, 31), key="modis_end")
        
        # Satellite selection
        satellite = st.radio("Select Satellite", 
                            ["Terra (MOD11A1)", "Aqua (MYD11A1)", "Both (Combined)"],
                            key="modis_sat")
        
        if st.button("Fetch MODIS Data", type="primary"):
            with st.spinner("Fetching MODIS data from Google Earth Engine..."):
                try:
                    from data_extraction.gee_auth import GEEAuthenticator
                    from data_extraction.modis_extractor import MODISExtractor
                    import ee
                    
                    # Authenticate
                    auth = GEEAuthenticator(
                        service_account_key=os.getenv("GEE_SERVICE_ACCOUNT_KEY"),
                        project_id=os.getenv("GEE_PROJECT_ID")
                    )
                    
                    if not auth.authenticate():
                        st.error("GEE authentication failed")
                        return
                    
                    # Create study area
                    min_lat, max_lat, min_lon, max_lon = bounds
                    study_area = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
                    
                    # Fetch MODIS data
                    extractor = MODISExtractor(auth)
                    
                    if satellite == "Terra (MOD11A1)":
                        collection = extractor.fetch_mod11a1_data(study_area, str(start_date), str(end_date))
                        source = "Terra"
                    elif satellite == "Aqua (MYD11A1)":
                        collection = extractor.fetch_myd11a1_data(study_area, str(start_date), str(end_date))
                        source = "Aqua"
                    else:
                        data = extractor.fetch_combined_modis_data(study_area, str(start_date), str(end_date))
                        collection = extractor.merge_terra_aqua_collections(data['terra'], data['aqua'])
                        source = "Terra + Aqua"
                    
                    # Get collection info
                    info = extractor.get_collection_info(collection)
                    
                    # Store results
                    set_state("modis_collection", collection)
                    set_state("modis_info", info)
                    set_state("modis_source", source)
                    
                    st.success(f"✅ Fetched {info['size']} MODIS images from {source}")
                    
                except Exception as e:
                    st.error(f"MODIS fetch failed: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
        
        # Display results
        modis_info = get_state("modis_info")
        modis_source = get_state("modis_source")
        
        if modis_info:
            st.markdown("---")
            st.subheader("MODIS Data Summary")
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Source", modis_source)
            c2.metric("Total Images", modis_info['size'])
            
            if modis_info['date_range']:
                c3.metric("Date Range", f"{modis_info['date_range'][0]} to {modis_info['date_range'][1]}")
            
            if modis_info['bands']:
                st.markdown("**Available Bands:**")
                st.write(", ".join(modis_info['bands']))
            
            # Export options
            st.markdown("---")
            st.subheader("Export MODIS Data")
            
            export_format = st.selectbox("Export Format", ["CSV", "GeoTIFF", "JSON Summary"])
            
            if st.button("Export MODIS Data"):
                try:
                    modis_collection = get_state("modis_collection")
                    
                    if export_format == "CSV":
                        # Export as CSV with statistics
                        st.info("Calculating statistics from MODIS collection...")
                        
                        # Create summary data
                        summary_data = {
                            'Source': [modis_source],
                            'Total_Images': [modis_info['size']],
                            'Start_Date': [modis_info['date_range'][0] if modis_info['date_range'] else 'N/A'],
                            'End_Date': [modis_info['date_range'][1] if modis_info['date_range'] else 'N/A'],
                            'Bands': [', '.join(modis_info['bands']) if modis_info['bands'] else 'N/A'],
                            'Area_Lat_Min': [bounds[0]],
                            'Area_Lat_Max': [bounds[1]],
                            'Area_Lon_Min': [bounds[2]],
                            'Area_Lon_Max': [bounds[3]]
                        }
                        
                        df = pd.DataFrame(summary_data)
                        csv = df.to_csv(index=False)
                        
                        st.download_button(
                            "⬇️ Download MODIS Summary CSV",
                            csv,
                            "modis_summary.csv",
                            "text/csv",
                            key="dl_modis_csv"
                        )
                        
                    elif export_format == "JSON Summary":
                        import json
                        
                        json_data = {
                            'source': modis_source,
                            'total_images': modis_info['size'],
                            'date_range': modis_info['date_range'],
                            'bands': modis_info['bands'],
                            'bounds': {
                                'min_lat': bounds[0],
                                'max_lat': bounds[1],
                                'min_lon': bounds[2],
                                'max_lon': bounds[3]
                            }
                        }
                        
                        json_str = json.dumps(json_data, indent=2)
                        
                        st.download_button(
                            "⬇️ Download MODIS JSON",
                            json_str,
                            "modis_data.json",
                            "application/json",
                            key="dl_modis_json"
                        )
                        
                    else:  # GeoTIFF
                        st.info("🚀 Starting GeoTIFF export... This will take several minutes.")
                        
                        # Create export task
                        try:
                            import ee
                            
                            # Get first image from collection for export
                            first_image = modis_collection.first()
                            
                            # Define export region
                            min_lat, max_lat, min_lon, max_lon = bounds
                            export_region = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
                            
                            # Create export task
                            task = ee.batch.Export.image.toDrive(
                                image=first_image.select(['LST_Day_1km']),
                                description='MODIS_LST_Export',
                                folder='SolarSight_Exports',
                                fileNamePrefix=f'modis_lst_{start_date}_{end_date}',
                                region=export_region,
                                scale=1000,  # 1km resolution
                                crs='EPSG:4326',
                                maxPixels=1e9
                            )
                            
                            # Start task
                            task.start()
                            
                            st.success(f"""
✅ **Export task started!**

**Task ID:** {task.id}

**What happens next:**
1. GEE processes the imagery (5-30 minutes)
2. File is saved to your Google Drive folder: `SolarSight_Exports`
3. Download from Google Drive when ready

**Check status:**
- Go to: https://code.earthengine.google.com/tasks
- Look for task: `MODIS_LST_Export`
- Download from Google Drive when status = COMPLETED
                            """)
                            
                            st.info("""
💡 **Tip:** You can close this page. The export runs on Google's servers.
                            """)
                            
                        except Exception as e:
                            st.error(f"GeoTIFF export failed: {str(e)}")
                            st.warning("""
**Alternative approach:**
1. Use CSV/JSON export for metadata
2. Process imagery using GEE Code Editor or Python API
3. For large areas, consider using GEE's batch export features
                            """)
                
                except Exception as e:
                    st.error(f"Export failed: {str(e)}")
            
            st.info("""
💡 **Next Steps:**
- Use this data for large-area solar resource assessment
- Compare with Sentinel-2 results for validation
- Export for GIS analysis
            """)
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 2: CV Building Detection
    # ══════════════════════════════════════════════════════════════════════
    with tab2:
        st.subheader("Computer Vision Building Detection")
        st.caption("Detect buildings using NDVI and edge detection when OSM data is unavailable")
        
        st.markdown("""
**CV Detection Method:**
- Uses NDVI to identify non-vegetated areas
- Applies edge detection to find building boundaries
- Useful when OpenStreetMap data is sparse or missing

**Best for:**
- Rural areas with limited OSM coverage
- New developments not yet mapped
- Validation of OSM building footprints
        """)
        
        bounds = get_state("analysis_bounds")
        
        if bounds is None:
            st.warning("Define analysis area first")
            return
        
        # Parameters
        st.markdown("### Detection Parameters")
        c1, c2 = st.columns(2)
        min_area = c1.number_input("Min Building Area (m²)", value=25, step=5, key="cv_min")
        max_area = c2.number_input("Max Building Area (m²)", value=50000, step=1000, key="cv_max")
        
        ndvi_threshold = st.slider("NDVI Threshold", 0.0, 0.5, 0.2, 0.05, 
                                   help="Lower = more sensitive to built-up areas")
        
        if st.button("Run CV Detection", type="primary"):
            with st.spinner("Running computer vision detection..."):
                st.info("""
⚠️ **Note**: CV detection requires Sentinel-2 imagery with Red and NIR bands.
This is a computationally intensive process and may take several minutes.
                """)
                
                try:
                    from data_extraction.gee_auth import GEEAuthenticator
                    from data_extraction.sentinel2_extractor import Sentinel2Extractor
                    import ee
                    
                    # Authenticate
                    auth = GEEAuthenticator(
                        service_account_key=os.getenv("GEE_SERVICE_ACCOUNT_KEY"),
                        project_id=os.getenv("GEE_PROJECT_ID")
                    )
                    
                    if not auth.authenticate():
                        st.error("GEE authentication failed")
                        return
                    
                    # Fetch Sentinel-2 data
                    min_lat, max_lat, min_lon, max_lon = bounds
                    study_area = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
                    
                    st.info("📡 Fetching Sentinel-2 imagery...")
                    
                    extractor = Sentinel2Extractor(auth)
                    sentinel_data = extractor.fetch_sentinel2_data(
                        study_area=study_area,
                        start_date="2025-01-01",
                        end_date="2025-12-31"
                    )
                    
                    if not sentinel_data or sentinel_data.size().getInfo() == 0:
                        st.warning("No Sentinel-2 imagery available for this area/period")
                        return
                    
                    st.success(f"✅ Found {sentinel_data.size().getInfo()} Sentinel-2 images")
                    
                    # Calculate NDVI
                    st.info("🌿 Calculating NDVI (vegetation index)...")
                    
                    def add_ndvi(image):
                        ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
                        return image.addBands(ndvi)
                    
                    sentinel_with_ndvi = sentinel_data.map(add_ndvi)
                    
                    # Get median composite
                    composite = sentinel_with_ndvi.median()
                    ndvi_band = composite.select('NDVI')
                    
                    # Identify built-up areas (low NDVI)
                    st.info("🏗️ Identifying built-up areas...")
                    
                    built_up = ndvi_band.lt(ndvi_threshold)
                    
                    # Convert to vectors (building polygons)
                    st.info("📐 Extracting building polygons...")
                    
                    # Reduce to vectors
                    vectors = built_up.reduceToVectors(
                        geometry=study_area,
                        scale=10,
                        geometryType='polygon',
                        eightConnected=False,
                        maxPixels=1e9
                    )
                    
                    # Filter by area with error margin
                    def filter_by_area(feature):
                        area = feature.geometry().area(maxError=10)  # Add 10m error margin
                        return feature.set('area_m2', area)
                    
                    # Add area property to all features
                    vectors_with_area = vectors.map(filter_by_area)
                    
                    # Filter by area range
                    filtered_buildings = vectors_with_area.filter(
                        ee.Filter.And(
                            ee.Filter.gte('area_m2', min_area),
                            ee.Filter.lte('area_m2', max_area)
                        )
                    )
                    
                    building_count = filtered_buildings.size().getInfo()
                    
                    if building_count == 0:
                        st.warning("No buildings detected with current parameters. Try adjusting NDVI threshold or area limits.")
                        return
                    
                    st.success(f"✅ Detected {building_count} potential buildings!")
                    
                    # Export to GeoJSON
                    st.info("💾 Preparing export...")
                    
                    # Create export task
                    task = ee.batch.Export.table.toDrive(
                        collection=filtered_buildings,
                        description='CV_Buildings_Export',
                        folder='SolarSight_Exports',
                        fileNamePrefix=f'cv_buildings_{min_lat}_{min_lon}',
                        fileFormat='GeoJSON'
                    )
                    
                    task.start()
                    
                    st.success(f"""
✅ **CV Detection Complete!**

**Detected Buildings:** {building_count}

**Export Task Started:**
- Task ID: {task.id}
- Export to: Google Drive > SolarSight_Exports
- Format: GeoJSON

**Next Steps:**
1. Wait 5-10 minutes for export to complete
2. Check: https://code.earthengine.google.com/tasks
3. Download GeoJSON from Google Drive
4. Load in "Load Results" tab for analysis

**Note:** CV detection is approximate. Verify results before use.
                    """)
                    
                    # Store results
                    set_state("cv_building_count", building_count)
                    set_state("cv_task_id", task.id)
                    
                except Exception as e:
                    st.error(f"CV detection failed: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    
                    st.info("""
**Troubleshooting:**
- Ensure GEE authentication is working
- Try a smaller area
- Adjust NDVI threshold (higher = more selective)
- Check if Sentinel-2 data is available for your area
                    """)
                    return
        
        st.markdown("---")
        st.markdown("### CV Detection vs OSM")
        
        comparison_data = {
            'Feature': ['Data Source', 'Coverage', 'Accuracy', 'Speed', 'Best Use'],
            'OSM Detection': ['OpenStreetMap', 'Urban areas', 'High (if mapped)', 'Fast', 'Cities, towns'],
            'CV Detection': ['Satellite imagery', 'Everywhere', 'Moderate', 'Slow', 'Rural, unmapped areas']
        }
        
        st.dataframe(pd.DataFrame(comparison_data), use_container_width=True)
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 3: Shading Analysis
    # ══════════════════════════════════════════════════════════════════════
    with tab3:
        st.subheader("Shading Analysis")
        st.caption("Calculate shading effects from nearby buildings and trees")
        
        gdf = get_state("buildings_gdf")
        analysis_type = get_state("analysis_type", "building")
        
        # Shading only for building analysis
        if analysis_type == "field":
            st.info("""
🌾 **Shading Analysis for Field/Land**

Shading analysis is designed for individual buildings with rooftops.

For field/land analysis (solar farms):
- Shading is typically minimal in open areas
- Use ground coverage ratio to account for panel spacing
- Inter-row shading is handled by panel layout design

**Recommendation:** Focus on ground coverage ratio in Field Analysis parameters.
            """)
            return
        
        if gdf is None or len(gdf) == 0:
            st.warning("No buildings loaded. Run Building Analysis first.")
            return
        
        st.markdown("""
**Shading Analysis:**
- Calculates shadow effects from nearby tall buildings
- Estimates tree shading using NDVI
- Provides seasonal shading variations
- Adjusts solar potential based on shading factors
        """)
        
        # Select building
        building_ids = gdf['building_id'].tolist() if 'building_id' in gdf.columns else []
        
        if not building_ids:
            st.warning("Building IDs not found in data")
            return
        
        selected_id = st.selectbox("Select Building for Shading Analysis", building_ids, key="shade_bldg")
        
        # Shading parameters
        st.markdown("### Sun Position Parameters")
        c1, c2 = st.columns(2)
        sun_altitude = c1.slider("Sun Altitude (degrees)", 10, 90, 45, 5,
                                 help="Higher = sun overhead (summer)")
        sun_azimuth = c2.slider("Sun Azimuth (degrees)", 0, 360, 180, 15,
                                help="0=North, 90=East, 180=South, 270=West")
        
        search_radius = st.slider("Search Radius (meters)", 20, 200, 100, 10,
                                  help="Radius to search for shading buildings")
        
        if st.button("Calculate Shading", type="primary"):
            with st.spinner("Calculating shading effects..."):
                try:
                    from rooftop_analysis.shading_calculator import ShadingCalculator
                    
                    # Get target building
                    target = gdf[gdf['building_id'] == selected_id].iloc[0]
                    
                    # Calculate shading
                    calculator = ShadingCalculator()
                    shading_result = calculator.calculate_building_shading(
                        target_building=target,
                        nearby_buildings=gdf,
                        sun_altitude=sun_altitude,
                        sun_azimuth=sun_azimuth,
                        search_radius_m=search_radius
                    )
                    
                    # Store results
                    set_state("shading_result", shading_result)
                    set_state("shading_building_id", selected_id)
                    
                    st.success("✅ Shading analysis complete!")
                    
                except Exception as e:
                    st.error(f"Shading calculation failed: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
                    return
        
        # Display results
        shading_result = get_state("shading_result")
        shading_building_id = get_state("shading_building_id")
        
        if shading_result and shading_building_id == selected_id:
            st.markdown("---")
            st.subheader("Shading Analysis Results")
            
            # Key metrics
            c1, c2, c3 = st.columns(3)
            c1.metric("Shading Factor", f"{shading_result['shading_factor']:.2f}",
                     help="1.0 = no shading, 0.0 = fully shaded")
            c2.metric("Shaded Area", f"{shading_result['shaded_area_percentage']:.1f}%")
            c3.metric("Shading Buildings", shading_result['num_shading_buildings'])
            
            # Impact on energy
            if 'annual_energy_kwh' in gdf.columns:
                target_building = gdf[gdf['building_id'] == selected_id].iloc[0]
                original_energy = target_building.get('annual_energy_kwh', 0)
                adjusted_energy = original_energy * shading_result['shading_factor']
                energy_loss = original_energy - adjusted_energy
                
                st.markdown("### Energy Impact")
                col1, col2, col3 = st.columns(3)
                col1.metric("Original Energy", f"{original_energy:,.0f} kWh/yr")
                col2.metric("Adjusted Energy", f"{adjusted_energy:,.0f} kWh/yr")
                col3.metric("Energy Loss", f"{energy_loss:,.0f} kWh/yr", 
                           delta=f"-{energy_loss/original_energy*100:.1f}%")
            
            # Shading sources
            if shading_result['shading_sources']:
                st.markdown("### Shading Sources")
                
                sources_df = pd.DataFrame(shading_result['shading_sources'])
                st.dataframe(sources_df, use_container_width=True)
                
                # Visualization
                fig, ax = plt.subplots(figsize=(8, 5), facecolor='white')
                
                buildings = [s['building_id'] for s in shading_result['shading_sources']]
                shading_pcts = [s['shading_percentage'] for s in shading_result['shading_sources']]
                
                ax.barh(buildings, shading_pcts, color='#e74c3c', alpha=0.7)
                ax.set_xlabel('Shading Contribution (%)', fontsize=11, weight='bold')
                ax.set_ylabel('Building ID', fontsize=11, weight='bold')
                ax.set_title('Shading Sources', fontsize=14, weight='bold', pad=15)
                ax.tick_params(labelsize=10)
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
            
            # Recommendations
            st.markdown("### Recommendations")
            
            if shading_result['shading_factor'] > 0.9:
                st.success("✅ Minimal shading - excellent location for solar panels")
            elif shading_result['shading_factor'] > 0.7:
                st.info("ℹ️ Moderate shading - consider panel placement to avoid shaded areas")
            else:
                st.warning("⚠️ Significant shading - may need to adjust panel layout or consider alternative locations")
            
            # Seasonal variations
            st.markdown("### Seasonal Shading Variations")
            st.caption("Shading changes throughout the year due to sun angle variations")
            
            seasons = ['Winter', 'Spring', 'Summer', 'Fall']
            sun_altitudes = [30, 60, 75, 50]  # Typical altitudes for each season
            
            seasonal_factors = []
            for altitude in sun_altitudes:
                # Simplified calculation - higher sun = less shading
                factor = min(1.0, shading_result['shading_factor'] + (altitude - sun_altitude) * 0.003)
                seasonal_factors.append(factor)
            
            fig, ax = plt.subplots(figsize=(8, 4), facecolor='white')
            ax.plot(seasons, seasonal_factors, marker='o', linewidth=2, markersize=8, color='#f39c12')
            ax.set_ylabel('Shading Factor', fontsize=11, weight='bold')
            ax.set_title('Seasonal Shading Variations', fontsize=14, weight='bold', pad=15)
            ax.set_ylim(0, 1.1)
            ax.grid(True, alpha=0.3)
            ax.tick_params(labelsize=10)
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
            
            # Recommendations
            st.markdown("### Recommendations")
            
            if shading_result['shading_factor'] > 0.9:
                st.success("✅ Minimal shading - excellent location for solar panels. Proceed with standard panel installation.")
            elif shading_result['shading_factor'] >= 0.7:
                st.info("ℹ️ Good solar access with some shading. Consider panel placement to avoid shaded areas. May benefit from micro-inverters or optimizers.")
            else:
                st.warning("⚠️ **Significant shading detected** - Carefully plan panel layout to maximize sun exposure. Consider tree trimming or building modifications. Use micro-inverters to minimize shading impact.")
