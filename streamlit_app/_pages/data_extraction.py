"""Interactive data extraction interface."""
import time
import streamlit as st
from datetime import date, timedelta

from streamlit_app.utils.session_state import get_state, set_state

try:
    import folium
    from folium.plugins import Draw
    from streamlit_folium import st_folium
    FOLIUM_AVAILABLE = True
except ImportError:
    FOLIUM_AVAILABLE = False


def _build_map(center_lat: float, center_lon: float, zoom: int, analysis_bounds):
    """Build a folium map with optional bounds rectangle and draw controls."""
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom)

    if analysis_bounds:
        min_lat, max_lat, min_lon, max_lon = analysis_bounds
        folium.Rectangle(
            bounds=[[min_lat, min_lon], [max_lat, max_lon]],
            color="#ff7800",
            fill=True,
            fill_opacity=0.2,
            tooltip="Selected area",
        ).add_to(m)

    Draw(
        export=False,
        draw_options={
            "rectangle": True,
            "polygon": True,
            "circle": False,
            "marker": False,
            "polyline": False,
            "circlemarker": False,
        },
        edit_options={"edit": False},
    ).add_to(m)

    return m


def _bounds_from_drawn_feature(feature: dict):
    """Extract (min_lat, max_lat, min_lon, max_lon) from a GeoJSON feature."""
    try:
        geom = feature.get("geometry", {})
        geom_type = geom.get("type", "")
        coords = geom.get("coordinates", [])

        if geom_type == "Polygon":
            flat = coords[0]
        elif geom_type == "Rectangle":
            flat = coords[0]
        else:
            flat = [pt for ring in coords for pt in ring] if coords else []

        lons = [pt[0] for pt in flat]
        lats = [pt[1] for pt in flat]
        return (min(lats), max(lats), min(lons), max(lons))
    except Exception:
        return None


def render():
    """Render the data extraction page."""
    st.title("Data Extraction")

    if not FOLIUM_AVAILABLE:
        st.error(
            "The `folium` and `streamlit-folium` packages are required for the interactive map. "
            "Install them with:\n\n```\npip install folium streamlit-folium\n```"
        )
        return

    from location_tools.geocoding import Geocoder
    from location_tools.area_selector import AreaSelector

    # Default map center (India)
    DEFAULT_LAT, DEFAULT_LON = 20.0, 78.0

    analysis_bounds = get_state("analysis_bounds")

    # Derive map center from current bounds or default
    if analysis_bounds:
        min_lat, max_lat, min_lon, max_lon = analysis_bounds
        map_center_lat = (min_lat + max_lat) / 2
        map_center_lon = (min_lon + max_lon) / 2
        map_zoom = 10
    else:
        map_center_lat, map_center_lon = DEFAULT_LAT, DEFAULT_LON
        map_zoom = 5

    left_col, right_col = st.columns([1, 2])

    # ── Left column: controls ──────────────────────────────────────────────
    with left_col:
        st.subheader("Controls")

        # 1. Address search
        st.markdown("**Location Search**")
        search_query = st.text_input("Search location", placeholder="e.g. Jaipur, Rajasthan")
        area_size_km = st.slider("Area size (km)", min_value=1, max_value=100, value=10)

        if st.button("Search", key="search_btn"):
            if search_query.strip():
                with st.spinner("Searching..."):
                    result = Geocoder().geocode_address(search_query)
                if result:
                    lat, lon = result["latitude"], result["longitude"]
                    bounds = AreaSelector().create_bounding_box(lat, lon, area_size_km, area_size_km)
                    # bounds returned as (min_lon, min_lat, max_lon, max_lat)
                    set_state("analysis_bounds", (bounds[1], bounds[3], bounds[0], bounds[2]))
                    st.success(f"Found: {result['address']}")
                    st.rerun()
                else:
                    st.warning("Location not found. Try a different search term.")
            else:
                st.warning("Please enter a location to search.")

        st.markdown("---")

        # 2. Date range
        st.markdown("**Date Range**")
        default_end = date.today()
        default_start = default_end - timedelta(days=365)
        start_date = st.date_input("Start date", value=default_start, key="start_date")
        end_date = st.date_input("End date", value=default_end, key="end_date")

        st.markdown("---")

        # 3. Data source selection
        st.markdown("**Data Sources**")
        selected_sources = st.multiselect(
            "Data Sources",
            options=["MODIS", "Sentinel-2"],
            default=["MODIS"],
        )

        st.markdown("---")

        # 4. Extract button
        can_extract = bool(analysis_bounds and selected_sources)
        if not analysis_bounds:
            st.caption("Select an area on the map or search a location to enable extraction.")
        if not selected_sources:
            st.caption("Select at least one data source.")

        if st.button("Extract Data", disabled=not can_extract, type="primary", key="extract_btn"):
            import numpy as np

            steps = [
                ("Authenticating...", 10),
                ("Fetching MODIS data...", 40),
                ("Fetching Sentinel-2 data...", 70),
                ("Exporting data...", 90),
                ("Complete", 100),
            ]

            with st.spinner("Connecting to Google Earth Engine..."):
                progress = st.progress(0)
                for msg, pct in steps:
                    time.sleep(0.5)
                    progress.progress(pct)
                    st.caption(msg)

            min_lat, max_lat, min_lon, max_lon = analysis_bounds
            mock_results = {
                "bounds": analysis_bounds,
                "date_range": (str(start_date), str(end_date)),
                "data_sources": selected_sources,
                "modis_data": np.random.rand(50, 50) * 300 + 200,
                "cloud_frequency": np.random.rand(50, 50) * 0.5,
                "spatial_grid": {
                    "lat_min": min_lat,
                    "lat_max": max_lat,
                    "lon_min": min_lon,
                    "lon_max": max_lon,
                    "shape": (50, 50),
                },
            }
            set_state("extraction_results", mock_results)
            st.success("Data extraction complete!")

    # ── Right column: interactive map ──────────────────────────────────────
    with right_col:
        st.subheader("Interactive Map")
        st.caption("Click on the map to select a location, or draw a rectangle/polygon to define an area.")

        m = _build_map(map_center_lat, map_center_lon, map_zoom, analysis_bounds)
        map_data = st_folium(m, width="100%", height=500, key="main_map")

        # Handle map click
        if map_data and map_data.get("last_clicked"):
            click = map_data["last_clicked"]
            lat, lon = click["lat"], click["lng"]
            new_bounds = AreaSelector().create_bounding_box(lat, lon, area_size_km, area_size_km)
            # convert (min_lon, min_lat, max_lon, max_lat) → (min_lat, max_lat, min_lon, max_lon)
            converted = (new_bounds[1], new_bounds[3], new_bounds[0], new_bounds[2])
            if converted != get_state("analysis_bounds"):
                set_state("analysis_bounds", converted)
                st.rerun()

        # Handle drawn shapes
        if map_data and map_data.get("last_active_drawing"):
            drawn_bounds = _bounds_from_drawn_feature(map_data["last_active_drawing"])
            if drawn_bounds and drawn_bounds != get_state("analysis_bounds"):
                set_state("analysis_bounds", drawn_bounds)
                st.rerun()

        # Show current bounds
        current_bounds = get_state("analysis_bounds")
        if current_bounds:
            min_lat, max_lat, min_lon, max_lon = current_bounds
            st.markdown(
                f"**Selected area:** lat [{min_lat:.4f}, {max_lat:.4f}], "
                f"lon [{min_lon:.4f}, {max_lon:.4f}]"
            )
        else:
            st.caption("No area selected yet.")
