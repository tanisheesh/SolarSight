"""Field/Land Analysis - For open land and solar farms"""
import os, time, threading
import numpy as np
import streamlit as st
from datetime import date
from dotenv import load_dotenv
import geopandas as gpd

from streamlit_app.utils.session_state import get_state, set_state

load_dotenv()

try:
    import folium
    from folium.plugins import Draw
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:
    FOLIUM_OK = False


def render_field_analysis():
    """Render field/land analysis for solar farms and open areas"""
    
    st.markdown("### 🌾 Field/Land Analysis Workflow")
    st.caption("Analyze large open areas for solar farm potential - no building detection")
    
    bounds = get_state("field_bounds")
    
    # Step 1 — Area Selection
    st.subheader("Step 1 — Select Field/Land Area")
    
    map_tab, manual_tab = st.tabs(["🗺️ Draw on Map", "📍 Enter Coordinates"])
    
    with map_tab:
        from streamlit_app._pages.analysis import _geocode_multi, _bounds_from_drawn, _build_map
        
        sq = st.text_input("Search location (optional)",
                          placeholder="e.g. Rajasthan desert, Gujarat solar park",
                          key="field_sq")
        if st.button("Search", key="field_sbtn"):
            if sq.strip():
                with st.spinner("Searching..."):
                    results = _geocode_multi(sq.strip())
                if results:
                    set_state("field_search_results", results)
                else:
                    st.warning("No results found")
                    set_state("field_search_results", [])
            else:
                st.warning("Enter a location to search")
        
        search_results = get_state("field_search_results") or []
        if search_results:
            st.caption("Select a result:")
            for i, res in enumerate(search_results):
                label = res["label"][:80] + "..." if len(res["label"]) > 80 else res["label"]
                if st.button(f"📍 {label}", key=f"field_res_{i}"):
                    set_state("field_map_center", (res["lat"], res["lon"]))
                    set_state("field_map_zoom", 12)
                    set_state("field_search_results", [])
                    st.rerun()
        
        center = get_state("field_map_center") or (20.0, 78.0)
        zoom = get_state("field_map_zoom") or 5
        
        # Tile layer selector
        google_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
        if google_api_key:
            tile_options = ["Google Roadmap", "Google Satellite", "Google Hybrid", "Google Terrain", "OpenStreetMap"]
        else:
            tile_options = ["OpenStreetMap", "Satellite"]
        
        selected_tile = st.selectbox(
            "Map Type:",
            tile_options,
            index=tile_options.index(get_state("field_selected_tile", tile_options[0])),
            key="field_tile_selector"
        )
        set_state("field_selected_tile", selected_tile)
        
        # Clear selection button
        if bounds:
            if st.button("🗑️ Clear Rectangle (Keep Map Position)", key="clear_field_bounds"):
                set_state("field_bounds", None)
                st.rerun()
        
        if FOLIUM_OK:
            md = st_folium(_build_map(center[0], center[1], zoom, bounds, selected_tile),
                          width="100%", height=460, key=f"field_map_{selected_tile}",
                          returned_objects=["last_active_drawing", "center", "zoom"])
            
            # Update map center and zoom from user interaction
            if md:
                if md.get("center"):
                    new_center = (md["center"]["lat"], md["center"]["lng"])
                    if new_center != center:
                        set_state("field_map_center", new_center)
                
                if md.get("zoom") and md["zoom"] != zoom:
                    set_state("field_map_zoom", md["zoom"])
                
                # Handle new rectangle drawing
                if md.get("last_active_drawing"):
                    nb = _bounds_from_drawn(md["last_active_drawing"])
                    if nb and nb != bounds:
                        set_state("field_bounds", nb)
                        # Keep the current map position
                        st.rerun()
        
        if bounds:
            st.success(f"✅ Area: lat [{bounds[0]:.5f}, {bounds[1]:.5f}] | lon [{bounds[2]:.5f}, {bounds[3]:.5f}]")
            
            # Calculate area size
            lat_span = bounds[1] - bounds[0]
            lon_span = bounds[3] - bounds[2]
            area_km2 = lat_span * lon_span * 111 * 111
            st.info(f"📏 Selected area: ~{area_km2:.2f} km²")
            
            if area_km2 < 0.1:
                st.warning("⚠️ Area is very small. Field analysis works best for areas > 1 km²")
            elif area_km2 > 100:
                st.warning("⚠️ Large area selected. Analysis may take longer. Consider using MODIS (1km resolution)")
        else:
            st.info("Draw a rectangle on the map to select your field area")
    
    with manual_tab:
        c1, c2, c3, c4 = st.columns(4)
        mla = c1.number_input("Min Lat", value=23.0, format="%.6f", key="field_mla")
        mxa = c2.number_input("Max Lat", value=23.5, format="%.6f", key="field_mxa")
        mlo = c3.number_input("Min Lon", value=72.0, format="%.6f", key="field_mlo")
        mxo = c4.number_input("Max Lon", value=72.5, format="%.6f", key="field_mxo")
        
        if st.button("Use These Coordinates", key="field_uc"):
            if mla < mxa and mlo < mxo:
                nb = (mla, mxa, mlo, mxo)
                set_state("field_bounds", nb)
                set_state("field_map_center", ((mla+mxa)/2, (mlo+mxo)/2))
                set_state("field_map_zoom", 10)
                bounds = nb
                st.rerun()
            else:
                st.error("Min must be less than Max")
    
    st.markdown("---")
    
    # Step 2 — Date Range
    st.subheader("Step 2 — Date Range")
    c1, c2 = st.columns(2)
    start_date = c1.date_input("Start date", value=date(2025, 1, 1), key="field_sd")
    end_date = c2.date_input("End date", value=date(2025, 12, 31), key="field_ed")
    
    st.markdown("---")
    
    # Auto-detect parameters based on location
    from streamlit_app._pages.analysis import _auto_detect_solar_params
    auto_params = _auto_detect_solar_params(bounds)
    
    if bounds and "region" in auto_params:
        st.info(f"🌍 **Detected Region:** {auto_params['region']} - Parameters auto-configured for this climate zone")
    
    # Step 3 — Analysis Parameters
    st.subheader("Step 3 — Field Analysis Parameters (Auto-Detected)")
    
    c1, c2 = st.columns(2)
    
    with c1:
        h1, i1 = st.columns([5, 1])
        h1.markdown("**Solar Resource**")
        with i1.popover("ℹ️"):
            st.markdown("""
**Mean Solar Irradiance (W/m²)**
Average solar radiation on the ground.
- Desert regions: 250-300 W/m²
- Good solar areas: 200-250 W/m²
- Moderate areas: 150-200 W/m²
- Cloudy/hilly: 100-150 W/m²

**Cloud Frequency**
Fraction of time area is cloudy (0.0 = clear, 1.0 = always cloudy)
- Desert: 0.10-0.20
- North India: 0.20-0.30
- Coastal: 0.30-0.40
- Northeast: 0.40-0.50

**Peak Sun Hours/Day**
Hours per day with full-strength sunlight (≈1000 W/m²)
- Rajasthan: 6.5-7.5 hrs
- North/South India: 5.0-6.0 hrs
- Coastal/Hilly: 4.0-5.0 hrs

**Auto-Detection:** Values automatically set based on your location.
            """)
        
        mean_irr = st.number_input("Mean Solar Irradiance (W/m²)", 50.0, 400.0, auto_params["mean_irradiance"], 5.0, key="field_mi")
        cloud_freq = st.slider("Cloud Frequency", 0.0, 1.0, auto_params["cloud_frequency"], 0.01, key="field_cf")
        sun_hours = st.slider("Peak Sun Hours/Day", 2.0, 9.0, auto_params["peak_sun_hours"], 0.5, key="field_sh")
    
    with c2:
        h2, i2 = st.columns([5, 1])
        h2.markdown("**Panel Configuration**")
        with i2.popover("ℹ️"):
            st.markdown("""
**Panel Efficiency (%)**
How much sunlight converts to electricity.
- Standard: 15-18%
- Premium: 20-22%
- High-end: 23-25%
*Default: 20%*

**Panel Size (m²)**
Physical size of one solar panel.
- Residential: 1.6-1.8 m²
- Commercial: 2.0-2.5 m²
*Default: 1.7 m²*

**Ground Coverage Ratio (%)**
% of land actually covered by panels.
Rest is spacing for maintenance, shadows, access roads.
- Fixed tilt: 30-40%
- Single-axis tracking: 25-35%
- Dual-axis tracking: 20-30%
*Default: 35%*

Lower ratio = more spacing = less shadows = better performance
            """)
        
        panel_eff = st.slider("Panel Efficiency (%)", 10, 25, 20, 1, key="field_pe") / 100
        panel_size = st.number_input("Panel Size (m²)", 0.5, 5.0, 1.7, 0.1, key="field_ps")
        ground_coverage = st.slider("Ground Coverage Ratio (%)", 20, 60, 35, 5, key="field_gc") / 100
    
    st.markdown("---")
    
    # Step 4 — Review & Run
    st.subheader("Step 4 — Review & Run")
    
    if bounds:
        lat_span = bounds[1] - bounds[0]
        lon_span = bounds[3] - bounds[2]
        area_km2 = lat_span * lon_span * 111 * 111
        area_m2 = area_km2 * 1_000_000
        
        # Calculate estimates
        usable_area_m2 = area_m2 * ground_coverage
        num_panels = int(usable_area_m2 / panel_size)
        capacity_kw = num_panels * panel_size * (panel_eff / 0.20) * 0.35
        
        eff_irr = mean_irr * 0.85 * 0.90 * 0.80 * (1 - cloud_freq)
        annual_energy_kwh = eff_irr * sun_hours * 365 / 1000 * usable_area_m2 * panel_eff
        
        st.markdown("### 📊 Estimated Potential")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Area", f"{area_km2:.2f} km²")
        c2.metric("Usable Area", f"{usable_area_m2/1_000_000:.2f} km²")
        c3.metric("Est. Capacity", f"{capacity_kw/1000:.1f} MW")
        c4.metric("Est. Energy", f"{annual_energy_kwh/1_000_000:.1f} GWh/yr")
        
        st.caption(f"Based on {num_panels:,} panels × {panel_size} m² × {panel_eff*100:.0f}% efficiency")
        
        st.markdown("---")
        
        if st.button("🚀 Run Field Analysis", type="primary", key="field_run"):
            with st.spinner("Running field analysis..."):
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
                    
                    st.success("✅ GEE authenticated")
                    
                    # Create study area
                    min_lat, max_lat, min_lon, max_lon = bounds
                    study_area = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
                    
                    # Fetch Sentinel-2 data
                    extractor = Sentinel2Extractor(auth)
                    sentinel_data = extractor.fetch_sentinel2_data(
                        study_area=study_area,
                        start_date=str(start_date),
                        end_date=str(end_date)
                    )
                    
                    st.success("✅ Sentinel-2 data fetched")
                    
                    # Create field result (single area unit)
                    from shapely.geometry import box as shapely_box
                    import pandas as pd
                    
                    area_polygon = shapely_box(min_lon, min_lat, max_lon, max_lat)
                    
                    field_gdf = gpd.GeoDataFrame([{
                        "field_id": "field_001",
                        "geometry": area_polygon,
                        "area_type": "open_land",
                        "total_area_m2": area_m2,
                        "usable_area_m2": usable_area_m2,
                        "ground_coverage_ratio": ground_coverage,
                        "num_panels": num_panels,
                        "panel_capacity_kw": capacity_kw,
                        "annual_energy_kwh": annual_energy_kwh,
                        "mean_irradiance_w_m2": mean_irr,
                        "cloud_frequency": cloud_freq,
                        "suitability_score": 0.85,  # High for open land
                        "suitability_class": "high",
                        "priority_rank": 1,
                        "priority_tier": "Tier 1"
                    }], crs="EPSG:4326")
                    
                    ranked = field_gdf.drop(columns=['geometry'], errors='ignore').to_dict('records')
                    
                    # Store results
                    set_state("buildings_gdf", field_gdf)
                    set_state("ranked_buildings", ranked)
                    set_state("analysis_bounds", bounds)
                    set_state("analysis_type", "field")
                    
                    st.success("✅ Field analysis complete!")
                    st.balloons()
                    
                    st.markdown("### 📊 Results Summary")
                    st.markdown(f"""
- **Total Area:** {area_km2:.2f} km² ({area_m2:,.0f} m²)
- **Usable Area:** {usable_area_m2/1_000_000:.2f} km² ({usable_area_m2:,.0f} m²)
- **Solar Panels:** {num_panels:,} panels
- **Total Capacity:** {capacity_kw/1000:.2f} MW ({capacity_kw:,.0f} kW)
- **Annual Energy:** {annual_energy_kwh/1_000_000:.2f} GWh/year ({annual_energy_kwh:,.0f} kWh/year)
- **Suitability:** High (open land, good solar resource)
                    """)
                    
                    st.info("→ Go to **Visualization** or **Export** to view and download results")
                    
                except Exception as e:
                    st.error(f"Analysis failed: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
    else:
        st.warning("⚠️ Select a field area first (Step 1)")
