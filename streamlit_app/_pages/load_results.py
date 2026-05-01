"""
Load Results page.
User uploads an existing buildings.geojson (output of run_kattankulathur.py or fresh analysis).
App parses it and populates session state — same as if fresh analysis had run.
"""
import json
import numpy as np
import streamlit as st
import geopandas as gpd
import pandas as pd
from io import StringIO

from streamlit_app.utils.session_state import get_state, set_state

try:
    import folium
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:
    FOLIUM_OK = False


def _load_geojson(file_bytes: bytes) -> gpd.GeoDataFrame:
    """Parse uploaded GeoJSON bytes into a GeoDataFrame."""
    geojson_str = file_bytes.decode("utf-8")
    gdf = gpd.read_file(StringIO(geojson_str))
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    return gdf


def _ensure_required_columns(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Make sure all columns needed by the rest of the app exist.
    If suitability_score is missing, compute a simple one.
    """
    # building_id
    if "building_id" not in gdf.columns:
        gdf["building_id"] = [f"bldg_{i:06d}" for i in range(len(gdf))]

    # rooftop area
    if "rooftop_area_m2" not in gdf.columns:
        if "area_m2" in gdf.columns:
            gdf["rooftop_area_m2"] = gdf["area_m2"]
        else:
            proj = gdf.to_crs("EPSG:3857")
            gdf["rooftop_area_m2"] = proj.geometry.area

    if "usable_area_m2" not in gdf.columns:
        gdf["usable_area_m2"] = gdf["rooftop_area_m2"] * 0.7

    # solar metrics — use defaults if not present
    if "mean_irradiance_w_m2" not in gdf.columns:
        gdf["mean_irradiance_w_m2"] = 200.0

    if "annual_energy_kwh" not in gdf.columns:
        gdf["annual_energy_kwh"] = (
            gdf["usable_area_m2"] * 0.20 * 200.0 * 0.85 * 0.90 * 0.80 * 8 * 365 / 1000
        )

    if "num_panels" not in gdf.columns:
        gdf["num_panels"] = (gdf["usable_area_m2"] / 1.7).astype(int)

    if "panel_capacity_kw" not in gdf.columns:
        gdf["panel_capacity_kw"] = gdf["num_panels"] * 0.35

    # suitability
    if "suitability_score" not in gdf.columns:
        irr_norm = np.clip((gdf["mean_irradiance_w_m2"] - 100) / 400, 0, 1)
        gdf["suitability_score"] = irr_norm * 0.7 + 0.3 * 0.7  # simple default

    if "suitability_class" not in gdf.columns:
        gdf["suitability_class"] = gdf["suitability_score"].apply(
            lambda s: "high" if s >= 0.7 else ("medium" if s >= 0.4 else "low")
        )

    # ranking
    gdf = gdf.sort_values("suitability_score", ascending=False).reset_index(drop=True)
    gdf["priority_rank"] = range(1, len(gdf) + 1)
    n = len(gdf)
    gdf["priority_tier"] = gdf["priority_rank"].apply(
        lambda r: "Tier 1" if r <= n * 0.2 else ("Tier 2" if r <= n * 0.5 else "Tier 3")
    )

    return gdf


def _extract_bounds(gdf: gpd.GeoDataFrame):
    """Get (min_lat, max_lat, min_lon, max_lon) from GeoDataFrame."""
    bounds = gdf.total_bounds  # (min_lon, min_lat, max_lon, max_lat)
    return (bounds[1], bounds[3], bounds[0], bounds[2])


def _preview_map(gdf: gpd.GeoDataFrame, bounds):
    """Show a folium map with color-coded buildings."""
    if not FOLIUM_OK:
        return

    min_lat, max_lat, min_lon, max_lon = bounds
    center = ((min_lat + max_lat) / 2, (min_lon + max_lon) / 2)

    m = folium.Map(location=center, zoom_start=16, tiles="OpenStreetMap")

    color_map = {"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}

    for _, row in gdf.iterrows():
        try:
            suit_class = row.get("suitability_class", "low") or "low"
            color = color_map.get(suit_class, "#95a5a6")
            score = row.get("suitability_score", 0) or 0
            energy = row.get("annual_energy_kwh", 0) or 0
            bid = row.get("building_id", "?")

            folium.GeoJson(
                row.geometry.__geo_interface__,
                style_function=lambda f, c=color: {
                    "fillColor": c, "color": "#2c3e50",
                    "weight": 1, "fillOpacity": 0.7,
                },
                tooltip=folium.Tooltip(
                    f"<b>{bid}</b><br>Score: {score:.2f}<br>"
                    f"Class: {suit_class}<br>Energy: {energy:.0f} kWh/yr"
                ),
            ).add_to(m)
        except Exception:
            continue

    # Legend
    legend_html = """
    <div style="position:fixed;bottom:30px;left:30px;z-index:1000;background:white;
                padding:10px;border-radius:8px;border:1px solid #ccc;font-size:13px;">
        <b>Suitability</b><br>
        <span style="color:#2ecc71">■</span> High (&gt;0.7)<br>
        <span style="color:#f39c12">■</span> Medium (0.4–0.7)<br>
        <span style="color:#e74c3c">■</span> Low (&lt;0.4)
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    st_folium(m, width="100%", height=500, key="load_preview_map")


def render():
    st.title("📂 Load Existing Results")
    st.caption("Upload a `buildings.geojson` file generated by a previous analysis.")

    uploaded = st.file_uploader(
        "Upload buildings.geojson",
        type=["geojson", "json"],
        key="geojson_uploader",
    )

    if uploaded is None:
        st.info("Upload a GeoJSON file to get started.")

        # Show example of what the file should look like
        with st.expander("What file should I upload?"):
            st.markdown("""
The file is generated automatically when you run the analysis script or Fresh Analysis.

**Location after Fresh Analysis:**
```
outputs/<location_name>/buildings.geojson
```

**What it contains:**
- Building polygons (geometry)
- `building_id`, `rooftop_area_m2`, `suitability_score`, `suitability_class`
- `annual_energy_kwh`, `num_panels`, `panel_capacity_kw`
- `priority_rank`, `priority_tier`

If your file has geometry but is missing some columns, the app will compute them automatically.
            """)
        return

    # ── Parse file ────────────────────────────────────────────────────────
    try:
        with st.spinner("Parsing GeoJSON..."):
            gdf = _load_geojson(uploaded.read())
            gdf = _ensure_required_columns(gdf)
            bounds = _extract_bounds(gdf)
            ranked = gdf.drop(columns=["geometry"], errors="ignore").to_dict("records")

        st.success(f"✅ Loaded {len(gdf)} buildings successfully.")

    except Exception as e:
        st.error(f"Failed to parse file: {e}")
        return

    # ── Store in session state ────────────────────────────────────────────
    set_state("buildings_gdf", gdf)
    set_state("ranked_buildings", ranked)
    set_state("analysis_bounds", bounds)

    # ── Summary metrics ───────────────────────────────────────────────────
    total_energy = gdf["annual_energy_kwh"].sum()
    total_capacity = gdf["panel_capacity_kw"].sum()
    high_count = (gdf["suitability_class"] == "high").sum()
    med_count = (gdf["suitability_class"] == "medium").sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Buildings", len(gdf))
    c2.metric("Energy Potential", f"{total_energy:,.0f} kWh/yr")
    c3.metric("Total Capacity", f"{total_capacity:.1f} kW")
    c4.metric("High Suitability", f"{high_count} ({high_count/len(gdf)*100:.0f}%)")

    st.markdown("---")

    # ── Map preview ───────────────────────────────────────────────────────
    st.subheader("Building Map")
    st.caption("🟢 High  🟡 Medium  🔴 Low suitability — click a building for details")

    if FOLIUM_OK:
        _preview_map(gdf, bounds)
    else:
        st.warning("Install folium for map preview: `pip install folium streamlit-folium`")

    st.markdown("---")
    st.markdown("→ Now go to **Building Explorer**, **Visualization**, or **Export** in the sidebar.")
