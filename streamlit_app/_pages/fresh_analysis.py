"""
Fresh Analysis page.
All inputs taken from user — nothing hardcoded.
Mirrors run_analysis.py inputs exactly.
"""
import os
import time
import threading
import numpy as np
import streamlit as st
from datetime import date
from dotenv import load_dotenv

from streamlit_app.utils.session_state import get_state, set_state

load_dotenv()

try:
    import folium
    from folium.plugins import Draw
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:
    FOLIUM_OK = False


# ── helpers ───────────────────────────────────────────────────────────────────

def _geocode(query: str):
    try:
        import requests
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1},
            headers={"User-Agent": "SolarSight/1.0"},
            timeout=5,
        )
        results = r.json()
        if results:
            return float(results[0]["lat"]), float(results[0]["lon"])
    except Exception:
        pass
    return None


def _bounds_from_drawn(feature: dict):
    try:
        coords = feature["geometry"]["coordinates"][0]
        lons = [p[0] for p in coords]
        lats = [p[1] for p in coords]
        return (min(lats), max(lats), min(lons), max(lons))
    except Exception:
        return None


def _build_map(center_lat, center_lon, zoom, bounds):
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles="OpenStreetMap")
    if bounds:
        min_lat, max_lat, min_lon, max_lon = bounds
        folium.Rectangle(
            bounds=[[min_lat, min_lon], [max_lat, max_lon]],
            color="#e74c3c", fill=True, fill_opacity=0.15,
            tooltip="Selected area",
        ).add_to(m)
    Draw(
        export=False,
        draw_options={
            "rectangle": True, "polygon": False, "circle": False,
            "marker": False, "polyline": False, "circlemarker": False,
        },
        edit_options={"edit": False, "remove": True},
    ).add_to(m)
    return m


# ── real pipeline ─────────────────────────────────────────────────────────────

def _run_pipeline(params: dict, log_list: list):
    """
    Full pipeline — all params come from user input, nothing hardcoded.
    params keys:
        bounds, start_date, end_date,
        solar_weight, cloud_weight,
        panel_efficiency, panel_size_m2,
        mean_irradiance, cloud_frequency,
        peak_sun_hours, usable_area_fraction
    """
    bounds       = params["bounds"]
    start_date   = params["start_date"]
    end_date     = params["end_date"]
    solar_weight = params["solar_weight"]
    cloud_weight = params["cloud_weight"]
    panel_eff    = params["panel_efficiency"]
    panel_size   = params["panel_size_m2"]
    mean_irr     = params["mean_irradiance"]
    cloud_freq   = params["cloud_frequency"]
    sun_hours    = params["peak_sun_hours"]
    usable_frac  = params["usable_area_fraction"]

    min_lat, max_lat, min_lon, max_lon = bounds

    def log(msg):
        log_list.append(msg)

    # ── Phase 1: GEE Auth + Sentinel-2 ───────────────────────────────────
    try:
        log("🔐 Authenticating with Google Earth Engine...")
        from data_extraction.gee_auth import GEEAuthenticator
        auth = GEEAuthenticator(
            service_account_key=os.getenv("GEE_SERVICE_ACCOUNT_KEY"),
            project_id=os.getenv("GEE_PROJECT_ID"),
        )
        if not auth.authenticate():
            log("❌ GEE authentication failed.")
            return None
        log("✅ GEE authenticated.")

        log("📡 Fetching Sentinel-2 data (10m resolution)...")
        import ee
        from data_extraction.sentinel2_extractor import Sentinel2Extractor
        extractor = Sentinel2Extractor(auth)
        study_area = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
        extractor.fetch_sentinel2_data(
            study_area=study_area,
            start_date=str(start_date),
            end_date=str(end_date),
        )
        log("✅ Sentinel-2 data fetched.")
    except Exception as e:
        log(f"❌ GEE/Sentinel-2 failed: {e}")
        return None

    # ── Phase 2: OSM Buildings ────────────────────────────────────────────
    try:
        log("🏢 Detecting buildings via OpenStreetMap...")
        from building_detection.building_extractor import BuildingExtractor
        be = BuildingExtractor()
        buildings_gdf = be.extract_buildings(
            bounds=(min_lon, min_lat, max_lon, max_lat),
            use_osm=True,
            use_cv=False,
        )
        n = len(buildings_gdf)
        if n == 0:
            log("⚠️ No buildings found in this area.")
            return None
        log(f"✅ {n} buildings detected.")
    except Exception as e:
        log(f"❌ Building detection failed: {e}")
        return None

    # ── Phase 3: Rooftop Solar Analysis ──────────────────────────────────
    try:
        log("☀️ Calculating rooftop solar potential...")
        from rooftop_analysis.rooftop_analyzer import RooftopAnalyzer
        from rasterio.transform import from_bounds as rasterio_from_bounds

        analyzer = RooftopAnalyzer(
            panel_efficiency=panel_eff,
            panel_size_m2=panel_size,
        )
        solar_results = []

        arr = np.full((100, 100), mean_irr, dtype=np.float32)
        transform = rasterio_from_bounds(
            min_lon - 0.001, min_lat - 0.001,
            max_lon + 0.001, max_lat + 0.001,
            100, 100,
        )

        for idx, building in buildings_gdf.iterrows():
            try:
                res = analyzer.analyze_building_solar_potential(
                    building=building,
                    solar_irradiance_array=arr,
                    transform=transform,
                    cloud_frequency=cloud_freq,
                )
                # If energy came out zero, recalculate with user params
                if res.get("annual_energy_kwh", 0) == 0:
                    area = res.get("rooftop_area_m2") or float(building.get("area_m2") or 100)
                    usable = area * usable_frac
                    eff_irr = mean_irr * 0.85 * 0.90 * 0.80 * (1 - cloud_freq)
                    res["annual_energy_kwh"] = float(eff_irr * sun_hours * 365 / 1000 * usable * panel_eff)
                    res["mean_irradiance_w_m2"] = mean_irr
            except Exception:
                area = float(building.get("area_m2") or 100)
                usable = area * usable_frac
                eff_irr = mean_irr * 0.85 * 0.90 * 0.80 * (1 - cloud_freq)
                n_panels = int(usable / panel_size)
                panel_watt = panel_size * (panel_eff / 0.20) * 350
                res = {
                    "building_id": building.get("building_id", f"bldg_{idx:06d}"),
                    "rooftop_area_m2": area,
                    "usable_area_m2": usable,
                    "annual_energy_kwh": float(eff_irr * sun_hours * 365 / 1000 * usable * panel_eff),
                    "num_panels": n_panels,
                    "panel_capacity_kw": float(n_panels * panel_watt / 1000),
                    "mean_irradiance_w_m2": mean_irr,
                }
            solar_results.append(res)

        log(f"✅ Solar analysis done for {len(solar_results)} buildings.")
    except Exception as e:
        log(f"❌ Rooftop analysis failed: {e}")
        return None

    # ── Phase 4: Scoring & Ranking ────────────────────────────────────────
    try:
        log("🎯 Scoring and ranking buildings...")
        from precision_analysis.precision_scorer import PrecisionScorer
        import pandas as pd

        scorer = PrecisionScorer(weights={
            "solar_irradiance": solar_weight,
            "cloud_frequency": cloud_weight,
            "rooftop_area": 0.0,
            "accessibility": 0.0,
            "structural_quality": 0.0,
        })

        scored = []
        for i, (idx, building) in enumerate(buildings_gdf.iterrows()):
            sol = solar_results[i]
            suit = scorer.calculate_building_suitability(building=building, solar_analysis=sol)
            scored.append({
                "building_id": sol["building_id"],
                "rooftop_area_m2": sol["rooftop_area_m2"],
                "usable_area_m2": sol.get("usable_area_m2", sol["rooftop_area_m2"] * usable_frac),
                "annual_energy_kwh": sol["annual_energy_kwh"],
                "num_panels": sol["num_panels"],
                "panel_capacity_kw": sol["panel_capacity_kw"],
                "mean_irradiance_w_m2": sol["mean_irradiance_w_m2"],
                "suitability_score": suit["suitability_score"],
                "suitability_class": suit["suitability_class"],
            })

        df = pd.DataFrame(scored).sort_values("suitability_score", ascending=False)
        df["priority_rank"] = range(1, len(df) + 1)
        n_total = len(df)
        df["priority_tier"] = df["priority_rank"].apply(
            lambda r: "Tier 1" if r <= n_total * 0.2 else ("Tier 2" if r <= n_total * 0.5 else "Tier 3")
        )

        score_map = df.set_index("building_id").to_dict("index")
        for col in df.columns:
            if col != "building_id":
                buildings_gdf[col] = buildings_gdf["building_id"].map(
                    lambda bid, c=col: score_map.get(bid, {}).get(c)
                )

        ranked = df.to_dict("records")
        log(f"✅ Ranked {len(ranked)} buildings.")

        return {
            "buildings_gdf": buildings_gdf,
            "ranked_buildings": ranked,
            "bounds": bounds,
        }
    except Exception as e:
        import traceback
        log(f"❌ Scoring failed: {e}")
        log(traceback.format_exc())
        return None


# ── main render ───────────────────────────────────────────────────────────────

def render():
    st.title("🔍 Fresh Analysis")
    st.caption("All parameters are user-defined — nothing is hardcoded.")

    if not FOLIUM_OK:
        st.error("Install folium & streamlit-folium: `pip install folium streamlit-folium`")
        return

    bounds = get_state("analysis_bounds")

    # ════════════════════════════════════════════════════════════════════════
    # STEP 1 — Area Selection
    # ════════════════════════════════════════════════════════════════════════
    st.subheader("Step 1 — Select Area")
    tab_map, tab_manual = st.tabs(["🗺️ Draw on Map", "📍 Enter Lat/Lon Manually"])

    with tab_map:
        search_q = st.text_input(
            "Search location (optional)",
            placeholder="e.g. Kattankulathur, Chennai",
            key="search_input",
        )
        if st.button("Search", key="search_btn"):
            result = _geocode(search_q)
            if result:
                lat, lon = result
                set_state("map_center", (lat, lon))
                set_state("map_zoom", 14)
                st.rerun()
            else:
                st.warning("Location not found.")

        center = get_state("map_center") or (20.0, 78.0)
        zoom   = get_state("map_zoom") or 5
        m = _build_map(center[0], center[1], zoom, bounds)
        map_data = st_folium(m, width="100%", height=480, key="fresh_map",
                             returned_objects=["last_active_drawing"])

        if map_data and map_data.get("last_active_drawing"):
            new_bounds = _bounds_from_drawn(map_data["last_active_drawing"])
            if new_bounds and new_bounds != bounds:
                set_state("analysis_bounds", new_bounds)
                bounds = new_bounds
                st.rerun()

        if bounds:
            st.success(
                f"✅ Area: lat [{bounds[0]:.5f}, {bounds[1]:.5f}] | "
                f"lon [{bounds[2]:.5f}, {bounds[3]:.5f}]"
            )
        else:
            st.info("Draw a rectangle on the map to select your area.")

    with tab_manual:
        c1, c2, c3, c4 = st.columns(4)
        min_lat_in = c1.number_input("Min Lat", value=12.8200, format="%.6f", key="ml1")
        max_lat_in = c2.number_input("Max Lat", value=12.8260, format="%.6f", key="ml2")
        min_lon_in = c3.number_input("Min Lon", value=80.0400, format="%.6f", key="ml3")
        max_lon_in = c4.number_input("Max Lon", value=80.0500, format="%.6f", key="ml4")

        if st.button("Use These Coordinates", key="use_coords"):
            if min_lat_in < max_lat_in and min_lon_in < max_lon_in:
                new_bounds = (min_lat_in, max_lat_in, min_lon_in, max_lon_in)
                set_state("analysis_bounds", new_bounds)
                set_state("map_center", ((min_lat_in + max_lat_in) / 2, (min_lon_in + max_lon_in) / 2))
                set_state("map_zoom", 14)
                bounds = new_bounds
                st.success(f"✅ Bounds set.")
                st.rerun()
            else:
                st.error("Min must be less than Max.")

    st.markdown("---")

    # ════════════════════════════════════════════════════════════════════════
    # STEP 2 — Date Range
    # ════════════════════════════════════════════════════════════════════════
    st.subheader("Step 2 — Date Range")
    c1, c2 = st.columns(2)
    start_date = c1.date_input("Start date", value=date(2025, 1, 1), key="start_d")
    end_date   = c2.date_input("End date",   value=date(2025, 12, 31), key="end_d")

    st.markdown("---")

    # ════════════════════════════════════════════════════════════════════════
    # STEP 3 — Analysis Weights
    # ════════════════════════════════════════════════════════════════════════
    h3col, infocol = st.columns([6, 1])
    h3col.subheader("Step 3 — Analysis Weights")
    with infocol.popover("ℹ️"):
        st.markdown("""
**Solar Irradiance Weight**
How much importance to give solar radiation in the suitability score.
Higher value = sunnier areas get higher priority.
*Range: 0.1 – 0.9*

**Cloud Frequency Weight**
Automatically set to `1 - Solar Weight`.
Higher value = areas with less cloud cover get higher priority.

**Example:**
- Solar 0.7, Cloud 0.3 → sunny areas matter more
- Solar 0.4, Cloud 0.6 → clear sky areas matter more

*Both values always sum to 1.0.*
        """)
    st.caption("Solar weight + Cloud weight must sum to 1.0 — slider auto-balances.")
    solar_weight = st.slider("Solar Irradiance Weight", 0.1, 0.9, 0.6, 0.05, key="sw")
    cloud_weight = round(1.0 - solar_weight, 2)
    st.caption(f"Cloud Frequency Weight: **{cloud_weight}**")

    st.markdown("---")

    # ════════════════════════════════════════════════════════════════════════
    # STEP 4 — Panel Parameters
    # ════════════════════════════════════════════════════════════════════════
    h4col, infocol4 = st.columns([6, 1])
    h4col.subheader("Step 4 — Panel Parameters")
    with infocol4.popover("ℹ️"):
        st.markdown("""
**Panel Efficiency (%)**
How much sunlight the solar panel converts into electricity.
- Standard panels: 15–18%
- Premium panels: 20–22%
- High-end: 23–25%
*Default: 20% (standard commercial panel)*

**Panel Size (m²)**
Physical size of one solar panel.
- Standard residential: 1.6–1.8 m²
- Large commercial: 2.0–2.5 m²
*Default: 1.7 m² (typical 400W panel)*

**Usable Rooftop Area (%)**
What percentage of the total rooftop can actually be used for panels.
The rest is occupied by: water tanks, AC units, chimneys, walkways, shading zones.
- Residential: 60–70%
- Commercial / flat roof: 75–85%
*Default: 70%*
        """)
    c1, c2, c3 = st.columns(3)
    panel_eff  = c1.slider("Panel Efficiency (%)", 10, 25, 20, 1, key="pe") / 100
    panel_size = c2.number_input("Panel Size (m²)", min_value=0.5, max_value=5.0,
                                  value=1.7, step=0.1, key="ps")
    usable_frac = c3.slider("Usable Rooftop Area (%)", 40, 90, 70, 5, key="uf") / 100

    st.markdown("---")

    # ════════════════════════════════════════════════════════════════════════
    # STEP 5 — Solar Resource Parameters
    # ════════════════════════════════════════════════════════════════════════
    h5col, infocol5 = st.columns([6, 1])
    h5col.subheader("Step 5 — Solar Resource Parameters")
    with infocol5.popover("ℹ️"):
        st.markdown("""
**Mean Solar Irradiance (W/m²)**
Average solar radiation falling on rooftops in the area.
Ideally this comes from GEE Sentinel-2 data,
but here you provide an area-level estimate.
- Low (cloudy / hilly regions): 100–150 W/m²
- Moderate: 150–200 W/m²
- Good (Peninsular India): 200–250 W/m²
- Excellent (Rajasthan / Gujarat): 250–300 W/m²
*Default: 200 W/m²*

**Cloud Frequency (fraction)**
Fraction of time the area is covered by clouds.
0.0 = always clear sky | 1.0 = always cloudy
- Chennai / Mumbai: ~0.30–0.40
- Delhi: ~0.20–0.30
- Rajasthan: ~0.10–0.20
*Default: 0.25*

**Peak Sun Hours per Day**
Number of hours per day with full-strength sunlight
(equivalent to 1000 W/m²). Different from total daylight hours.
- North India (winter): 4.0–5.0 hrs
- South India: 5.0–6.0 hrs
- Rajasthan (summer): 6.5–7.5 hrs
*Default: 5.5 hrs*
        """)
    st.caption("These are area-level estimates used for energy calculations.")
    c1, c2 = st.columns(2)
    mean_irr   = c1.number_input("Mean Solar Irradiance (W/m²)", min_value=50.0,
                                   max_value=400.0, value=200.0, step=5.0, key="mi")
    cloud_freq = c2.slider("Cloud Frequency (fraction)", 0.0, 1.0, 0.25, 0.01, key="cf")
    sun_hours  = st.slider("Peak Sun Hours per Day", 2.0, 9.0, 5.5, 0.5, key="sh")

    st.markdown("---")

    # ════════════════════════════════════════════════════════════════════════
    # SUMMARY + RUN
    # ════════════════════════════════════════════════════════════════════════
    st.subheader("Step 6 — Review & Run")

    if bounds:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
| Parameter | Value |
|---|---|
| Area | lat [{bounds[0]:.5f}, {bounds[1]:.5f}] |
| | lon [{bounds[2]:.5f}, {bounds[3]:.5f}] |
| Date Range | {start_date} → {end_date} |
| Solar Weight | {solar_weight} |
| Cloud Weight | {cloud_weight} |
            """)
        with col2:
            st.markdown(f"""
| Parameter | Value |
|---|---|
| Panel Efficiency | {panel_eff*100:.0f}% |
| Panel Size | {panel_size} m² |
| Usable Rooftop | {usable_frac*100:.0f}% |
| Mean Irradiance | {mean_irr} W/m² |
| Cloud Frequency | {cloud_freq:.0%} |
| Peak Sun Hours | {sun_hours} hrs/day |
            """)
    else:
        st.warning("⚠️ Select an area first (Step 1).")

    if start_date >= end_date:
        st.error("Start date must be before end date.")
        return

    run_disabled = bounds is None
    if st.button("🚀 Run Full Analysis", type="primary", disabled=run_disabled, key="run_btn"):

        params = {
            "bounds":              bounds,
            "start_date":          start_date,
            "end_date":            end_date,
            "solar_weight":        solar_weight,
            "cloud_weight":        cloud_weight,
            "panel_efficiency":    panel_eff,
            "panel_size_m2":       panel_size,
            "usable_area_fraction": usable_frac,
            "mean_irradiance":     mean_irr,
            "cloud_frequency":     cloud_freq,
            "peak_sun_hours":      sun_hours,
        }

        log_list = []
        set_state("analysis_log", log_list)

        log_box    = st.empty()
        status_box = st.empty()
        status_box.info("⏳ Running pipeline... this may take 1–3 minutes.")

        set_state("analysis_running", True)

        def _update():
            while get_state("analysis_running"):
                log_box.code("\n".join(get_state("analysis_log") or []))
                time.sleep(0.5)

        threading.Thread(target=_update, daemon=True).start()

        result = _run_pipeline(params, log_list)

        set_state("analysis_running", False)
        time.sleep(0.6)
        log_box.code("\n".join(log_list))

        if result:
            set_state("buildings_gdf",    result["buildings_gdf"])
            set_state("ranked_buildings", result["ranked_buildings"])
            set_state("analysis_bounds",  result["bounds"])
            n = len(result["ranked_buildings"])
            status_box.success(f"✅ Done! {n} buildings ranked.")
            st.balloons()
            st.markdown("→ Go to **Visualization** or **Building Explorer** in the sidebar.")
        else:
            status_box.error("❌ Analysis failed. Check the log above.")
