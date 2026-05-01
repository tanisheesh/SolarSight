"""
Analysis page — two tabs:
  Tab 1: Fresh Analysis (run real pipeline)
  Tab 2: Load Results (upload existing GeoJSON)
"""
import os, time, threading
import numpy as np
import streamlit as st
from datetime import date
from io import StringIO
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


# ═══════════════════════════════════════════════════════════════════════════════
# SHARED HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _geocode(query):
    """
    Try multiple geocoding services in order until one returns a result.
    1. Google Maps Geocoding API (BEST - most accurate)
    2. Photon (OpenStreetMap-based, good for small towns)
    3. Nominatim (fallback)
    """
    import requests

    headers = {"User-Agent": "SolarSight/1.0"}

    # 1. Google Maps Geocoding API — BEST OPTION
    google_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if google_api_key:
        try:
            r = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": query, "key": google_api_key},
                timeout=6,
            )
            data = r.json()
            if data.get("status") == "OK" and data.get("results"):
                location = data["results"][0]["geometry"]["location"]
                return float(location["lat"]), float(location["lng"])
        except Exception as e:
            pass  # Fall through to other methods

    # 2. Photon — good for small towns, localities, neighborhoods
    try:
        r = requests.get(
            "https://photon.komoot.io/api/",
            params={"q": query, "limit": 1},
            headers=headers,
            timeout=6,
        )
        data = r.json()
        features = data.get("features", [])
        if features:
            lon, lat = features[0]["geometry"]["coordinates"]
            return float(lat), float(lon)
    except Exception:
        pass

    # 3. Nominatim — global search
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1, "addressdetails": 1},
            headers=headers,
            timeout=6,
        )
        res = r.json()
        if res:
            return float(res[0]["lat"]), float(res[0]["lon"])
    except Exception:
        pass

    # 4. Nominatim — with India country bias (for Indian localities)
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1,
                    "countrycodes": "in", "addressdetails": 1},
            headers=headers,
            timeout=6,
        )
        res = r.json()
        if res:
            return float(res[0]["lat"]), float(res[0]["lon"])
    except Exception:
        pass

    return None


def _geocode_multi(query, limit=5):
    """Return top N results from Google Maps or Photon for user to pick from."""
    import requests


def _auto_detect_solar_params(bounds):
    """Auto-detect solar parameters based on location (lat/lon)"""
    if not bounds:
        return {
            "solar_weight": 0.6,
            "mean_irradiance": 200.0,
            "cloud_frequency": 0.25,
            "peak_sun_hours": 5.5
        }
    
    min_lat, max_lat, min_lon, max_lon = bounds
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2
    
    # India-specific regional parameters
    # Based on latitude and known climate zones
    
    # Rajasthan/Gujarat (Desert regions) - High solar potential
    if 23 <= center_lat <= 28 and 69 <= center_lon <= 76:
        return {
            "solar_weight": 0.7,
            "mean_irradiance": 250.0,
            "cloud_frequency": 0.15,
            "peak_sun_hours": 6.5,
            "region": "Rajasthan/Gujarat (Desert)"
        }
    
    # North India (Delhi, Punjab, Haryana, UP)
    elif 28 <= center_lat <= 32 and 75 <= center_lon <= 82:
        return {
            "solar_weight": 0.65,
            "mean_irradiance": 220.0,
            "cloud_frequency": 0.25,
            "peak_sun_hours": 5.5,
            "region": "North India (Delhi/Punjab/UP)"
        }
    
    # South India (Tamil Nadu, Karnataka, Andhra Pradesh)
    elif 8 <= center_lat <= 18 and 75 <= center_lon <= 82:
        return {
            "solar_weight": 0.6,
            "mean_irradiance": 210.0,
            "cloud_frequency": 0.30,
            "peak_sun_hours": 5.5,
            "region": "South India (TN/Karnataka/AP)"
        }
    
    # Coastal regions (Mumbai, Goa, Kerala)
    elif 15 <= center_lat <= 20 and 72 <= center_lon <= 77:
        return {
            "solar_weight": 0.55,
            "mean_irradiance": 190.0,
            "cloud_frequency": 0.35,
            "peak_sun_hours": 5.0,
            "region": "West Coast (Mumbai/Goa)"
        }
    
    # Northeast India (High rainfall, cloudy)
    elif 23 <= center_lat <= 28 and 88 <= center_lon <= 97:
        return {
            "solar_weight": 0.5,
            "mean_irradiance": 160.0,
            "cloud_frequency": 0.45,
            "peak_sun_hours": 4.5,
            "region": "Northeast India"
        }
    
    # Himalayan regions (Himachal, Uttarakhand)
    elif 30 <= center_lat <= 35 and 75 <= center_lon <= 82:
        return {
            "solar_weight": 0.6,
            "mean_irradiance": 200.0,
            "cloud_frequency": 0.30,
            "peak_sun_hours": 5.5,
            "region": "Himalayan Region"
        }
    
    # Default for other regions
    else:
        return {
            "solar_weight": 0.6,
            "mean_irradiance": 200.0,
            "cloud_frequency": 0.25,
            "peak_sun_hours": 5.5,
            "region": "General India"
        }


def _geocode_multi(query, limit=5):
    """Return top N results from Google Maps or Photon for user to pick from."""
    import requests
    results = []

    # Google Maps Geocoding API first (BEST)
    google_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if google_api_key:
        try:
            r = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": query, "key": google_api_key},
                timeout=6,
            )
            data = r.json()
            if data.get("status") == "OK":
                for result in data.get("results", [])[:limit]:
                    location = result["geometry"]["location"]
                    results.append({
                        "label": result.get("formatted_address", ""),
                        "lat": float(location["lat"]),
                        "lon": float(location["lng"])
                    })
                if results:
                    return results
        except Exception:
            pass

    # Photon fallback
    try:
        r = requests.get(
            "https://photon.komoot.io/api/",
            params={"q": query, "limit": limit},
            headers={"User-Agent": "SolarSight/1.0"},
            timeout=6,
        )
        for feat in r.json().get("features", []):
            props = feat.get("properties", {})
            lon, lat = feat["geometry"]["coordinates"]
            parts = [props.get(k) for k in ["name", "city", "state", "country"] if props.get(k)]
            label = ", ".join(parts) if parts else f"{lat:.4f}, {lon:.4f}"
            results.append({"label": label, "lat": float(lat), "lon": float(lon)})
        if results:
            return results
    except Exception:
        pass

    # Nominatim fallback
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": limit, "addressdetails": 1},
            headers={"User-Agent": "SolarSight/1.0"},
            timeout=6,
        )
        for item in r.json():
            results.append({
                "label": item.get("display_name", ""),
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
            })
    except Exception:
        pass

    return results


def _bounds_from_drawn(feature):
    try:
        coords = feature["geometry"]["coordinates"][0]
        lons = [p[0] for p in coords]; lats = [p[1] for p in coords]
        return (min(lats), max(lats), min(lons), max(lons))
    except Exception:
        return None


def _build_map(clat, clon, zoom, bounds, selected_tile="Google Roadmap"):
    """Build map with specified tile layer as default"""
    # Check if Google Maps API key exists
    google_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    
    # Define tile layers
    tile_layers = {}
    
    if google_api_key:
        tile_layers = {
            "Google Roadmap": {
                "tiles": f"https://mt1.google.com/vt/lyrs=m&x={{x}}&y={{y}}&z={{z}}&key={google_api_key}",
                "attr": "Google"
            },
            "Google Satellite": {
                "tiles": f"https://mt1.google.com/vt/lyrs=s&x={{x}}&y={{y}}&z={{z}}&key={google_api_key}",
                "attr": "Google"
            },
            "Google Hybrid": {
                "tiles": f"https://mt1.google.com/vt/lyrs=y&x={{x}}&y={{y}}&z={{z}}&key={google_api_key}",
                "attr": "Google"
            },
            "Google Terrain": {
                "tiles": f"https://mt1.google.com/vt/lyrs=p&x={{x}}&y={{y}}&z={{z}}&key={google_api_key}",
                "attr": "Google"
            },
            "OpenStreetMap": {
                "tiles": "OpenStreetMap",
                "attr": "OpenStreetMap"
            }
        }
    else:
        tile_layers = {
            "OpenStreetMap": {
                "tiles": "OpenStreetMap",
                "attr": "OpenStreetMap"
            },
            "Satellite": {
                "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                "attr": "Esri"
            }
        }
    
    # Ensure selected tile exists
    if selected_tile not in tile_layers:
        selected_tile = list(tile_layers.keys())[0]
    
    # Create map with selected tile as base
    default_layer = tile_layers[selected_tile]
    m = folium.Map(
        location=[clat, clon], 
        zoom_start=zoom,
        tiles=default_layer["tiles"],
        attr=default_layer["attr"],
        control_scale=True
    )

    if bounds:
        mn, mx, mno, mxo = bounds
        folium.Rectangle(
            bounds=[[mn, mno], [mx, mxo]],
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


# ═══════════════════════════════════════════════════════════════════════════════
# FRESH ANALYSIS — PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════

def _run_pipeline(params, log_list):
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

    def log(msg): log_list.append(msg)

    # Phase 1 — GEE
    try:
        log("🔐 Authenticating with Google Earth Engine...")
        from data_extraction.gee_auth import GEEAuthenticator
        auth = GEEAuthenticator(service_account_key=os.getenv("GEE_SERVICE_ACCOUNT_KEY"),
                                project_id=os.getenv("GEE_PROJECT_ID"))
        if not auth.authenticate():
            log("❌ GEE authentication failed."); return None
        log("✅ GEE authenticated.")

        log("📡 Fetching Sentinel-2 data (10m resolution)...")
        import ee
        from data_extraction.sentinel2_extractor import Sentinel2Extractor
        extractor = Sentinel2Extractor(auth)
        study_area = ee.Geometry.Rectangle([min_lon, min_lat, max_lon, max_lat])
        extractor.fetch_sentinel2_data(study_area=study_area,
                                       start_date=str(start_date), end_date=str(end_date))
        log("✅ Sentinel-2 data fetched.")
    except Exception as e:
        log(f"❌ GEE/Sentinel-2 failed: {e}"); return None

    # Phase 2 — OSM Buildings
    try:
        log("🏢 Detecting buildings via OpenStreetMap...")

        lat_span = max_lat - min_lat
        lon_span = max_lon - min_lon
        area_km2 = lat_span * lon_span * 111 * 111
        if area_km2 > 5:
            log(f"⚠️ Large area ({area_km2:.1f} km²) — OSM query may be slow.")

        from building_detection.building_extractor import BuildingExtractor
        buildings_gdf = BuildingExtractor().extract_buildings(
            bounds=(min_lon, min_lat, max_lon, max_lat), use_osm=True, use_cv=False)
        n = len(buildings_gdf)

        if n == 0:
            log("⚠️ No OSM buildings found — treating entire selected area as open land.")
            log("   Calculating solar potential for the full area as a single unit.")

            # Create a single polygon covering the entire selected area
            import pandas as pd
            from shapely.geometry import box as shapely_box
            import geopandas as gpd

            area_polygon = shapely_box(min_lon, min_lat, max_lon, max_lat)
            area_m2 = area_km2 * 1_000_000  # convert km² to m²

            buildings_gdf = gpd.GeoDataFrame([{
                "building_id":   "area_000001",
                "geometry":      area_polygon,
                "building_type": "open_land",
                "classification": "open_land",
                "area_m2":       area_m2,
                "rooftop_area_m2": area_m2,
                "usable_area_m2":  area_m2 * usable_frac,
                "height":        0.0,
                "levels":        1,
                "source":        "area_fallback",
            }], crs="EPSG:4326")

            log(f"✅ Created 1 area unit ({area_m2:,.0f} m² = {area_km2:.2f} km²).")
        else:
            log(f"✅ {n} buildings detected.")

    except RuntimeError as e:
        log(f"❌ OSM fetch failed: {e}")
        log("   → Try again in 2–3 minutes, or draw a smaller rectangle.")
        return None
    except Exception as e:
        log(f"❌ Building detection failed: {e}"); return None

    # Phase 3 — Rooftop Analysis
    try:
        log("☀️ Calculating rooftop solar potential...")
        from rooftop_analysis.rooftop_analyzer import RooftopAnalyzer
        from rasterio.transform import from_bounds as rb
        analyzer = RooftopAnalyzer(panel_efficiency=panel_eff, panel_size_m2=panel_size)
        arr = np.full((100, 100), mean_irr, dtype=np.float32)
        transform = rb(min_lon-0.001, min_lat-0.001, max_lon+0.001, max_lat+0.001, 100, 100)
        solar_results = []
        for idx, building in buildings_gdf.iterrows():
            try:
                res = analyzer.analyze_building_solar_potential(
                    building=building, solar_irradiance_array=arr,
                    transform=transform, cloud_frequency=cloud_freq)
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
                n_p = int(usable / panel_size)
                pw = panel_size * (panel_eff / 0.20) * 350
                res = {"building_id": building.get("building_id", f"bldg_{idx:06d}"),
                       "rooftop_area_m2": area, "usable_area_m2": usable,
                       "annual_energy_kwh": float(eff_irr * sun_hours * 365 / 1000 * usable * panel_eff),
                       "num_panels": n_p, "panel_capacity_kw": float(n_p * pw / 1000),
                       "mean_irradiance_w_m2": mean_irr}
            solar_results.append(res)
        log(f"✅ Solar analysis done for {len(solar_results)} buildings.")
    except Exception as e:
        log(f"❌ Rooftop analysis failed: {e}"); return None

    # Phase 4 — Scoring & Ranking
    try:
        log("🎯 Scoring and ranking buildings...")
        from precision_analysis.precision_scorer import PrecisionScorer
        import pandas as pd
        scorer = PrecisionScorer(weights={"solar_irradiance": solar_weight,
                                          "cloud_frequency": cloud_weight,
                                          "rooftop_area": 0.0, "accessibility": 0.0,
                                          "structural_quality": 0.0})
        scored = []
        for i, (idx, building) in enumerate(buildings_gdf.iterrows()):
            sol = solar_results[i]
            suit = scorer.calculate_building_suitability(building=building, solar_analysis=sol)
            scored.append({**{k: sol[k] for k in ["building_id","rooftop_area_m2","usable_area_m2",
                                                    "annual_energy_kwh","num_panels","panel_capacity_kw",
                                                    "mean_irradiance_w_m2"] if k in sol},
                           "suitability_score": suit["suitability_score"],
                           "suitability_class": suit["suitability_class"]})

        df = pd.DataFrame(scored).sort_values("suitability_score", ascending=False)
        df["priority_rank"] = range(1, len(df) + 1)
        nt = len(df)
        df["priority_tier"] = df["priority_rank"].apply(
            lambda r: "Tier 1" if r <= nt*0.2 else ("Tier 2" if r <= nt*0.5 else "Tier 3"))

        sm = df.set_index("building_id").to_dict("index")
        for col in df.columns:
            if col != "building_id":
                buildings_gdf[col] = buildings_gdf["building_id"].map(
                    lambda bid, c=col: sm.get(bid, {}).get(c))

        ranked = df.to_dict("records")
        log(f"✅ Ranked {len(ranked)} buildings.")
        return {"buildings_gdf": buildings_gdf, "ranked_buildings": ranked, "bounds": bounds}
    except Exception as e:
        import traceback
        log(f"❌ Scoring failed: {e}"); log(traceback.format_exc()); return None


# ═══════════════════════════════════════════════════════════════════════════════
# LOAD RESULTS — GEOJSON HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _load_geojson(file_bytes):
    gdf = gpd.read_file(StringIO(file_bytes.decode("utf-8")))
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    return gdf


def _ensure_columns(gdf):
    if "building_id" not in gdf.columns:
        gdf["building_id"] = [f"bldg_{i:06d}" for i in range(len(gdf))]
    if "rooftop_area_m2" not in gdf.columns:
        gdf["rooftop_area_m2"] = gdf["area_m2"] if "area_m2" in gdf.columns \
            else gdf.to_crs("EPSG:3857").geometry.area
    if "usable_area_m2" not in gdf.columns:
        gdf["usable_area_m2"] = gdf["rooftop_area_m2"] * 0.7
    if "mean_irradiance_w_m2" not in gdf.columns:
        gdf["mean_irradiance_w_m2"] = 200.0
    if "annual_energy_kwh" not in gdf.columns:
        gdf["annual_energy_kwh"] = gdf["usable_area_m2"] * 0.20 * 200.0 * 0.85 * 0.90 * 0.80 * 8 * 365 / 1000
    if "num_panels" not in gdf.columns:
        gdf["num_panels"] = (gdf["usable_area_m2"] / 1.7).astype(int)
    if "panel_capacity_kw" not in gdf.columns:
        gdf["panel_capacity_kw"] = gdf["num_panels"] * 0.35
    if "suitability_score" not in gdf.columns:
        irr_norm = np.clip((gdf["mean_irradiance_w_m2"] - 100) / 400, 0, 1)
        gdf["suitability_score"] = irr_norm * 0.7 + 0.3 * 0.7
    if "suitability_class" not in gdf.columns:
        gdf["suitability_class"] = gdf["suitability_score"].apply(
            lambda s: "high" if s >= 0.7 else ("medium" if s >= 0.4 else "low"))
    gdf = gdf.sort_values("suitability_score", ascending=False).reset_index(drop=True)
    gdf["priority_rank"] = range(1, len(gdf) + 1)
    n = len(gdf)
    gdf["priority_tier"] = gdf["priority_rank"].apply(
        lambda r: "Tier 1" if r <= n*0.2 else ("Tier 2" if r <= n*0.5 else "Tier 3"))
    return gdf


def _preview_map(gdf, bounds):
    if not FOLIUM_OK: return
    mn, mx, mno, mxo = bounds
    m = folium.Map(location=[(mn+mx)/2, (mno+mxo)/2], zoom_start=16)

    # Satellite base
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery", name="Satellite", overlay=False, control=True,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
        attr="Esri Labels", name="Labels", overlay=True, control=True, opacity=0.8,
    ).add_to(m)
    folium.TileLayer(tiles="OpenStreetMap", name="OpenStreetMap",
                     overlay=False, control=True).add_to(m)
    folium.LayerControl(position="topright").add_to(m)
    cmap = {"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}
    for _, row in gdf.iterrows():
        try:
            sc = row.get("suitability_class","low") or "low"
            folium.GeoJson(row.geometry.__geo_interface__,
                style_function=lambda f, c=cmap.get(sc,"#95a5a6"): {
                    "fillColor": c, "color": "#2c3e50", "weight": 1, "fillOpacity": 0.7},
                tooltip=folium.Tooltip(
                    f"<b>{row.get('building_id','?')}</b><br>"
                    f"Score: {row.get('suitability_score',0):.2f} | {sc}<br>"
                    f"Energy: {row.get('annual_energy_kwh',0):.0f} kWh/yr")
            ).add_to(m)
        except Exception: continue
    legend = """<div style="position:fixed;bottom:30px;left:30px;z-index:1000;background:white;
        padding:10px;border-radius:8px;border:1px solid #ccc;font-size:13px;color:#000;">
        <b style="color:#000;">Suitability</b><br>
        <span style="color:#2ecc71">■</span> <span style="color:#000;">High (&gt;0.7)</span><br>
        <span style="color:#f39c12">■</span> <span style="color:#000;">Medium (0.4–0.7)</span><br>
        <span style="color:#e74c3c">■</span> <span style="color:#000;">Low (&lt;0.4)</span></div>"""
    m.get_root().html.add_child(folium.Element(legend))
    st_folium(m, width="100%", height=480, key="load_map")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN RENDER
# ═══════════════════════════════════════════════════════════════════════════════

def render_building_analysis():
    """Render building-level analysis workflow"""
    if not FOLIUM_OK:
        st.error("Install folium & streamlit-folium: `pip install folium streamlit-folium`")
    else:
        bounds = get_state("analysis_bounds")

        # Step 1 — Area
        st.subheader("Step 1 — Select Area")
        map_tab, manual_tab = st.tabs(["🗺️ Draw on Map", "📍 Enter Lat/Lon Manually"])

        with map_tab:
            sq = st.text_input("Search location",
                               placeholder="e.g. Potheri, Kattankulathur, SRM University",
                               key="sq")
            if st.button("Search", key="sbtn"):
                if sq.strip():
                    with st.spinner("Searching..."):
                        results = _geocode_multi(sq.strip())
                    if results:
                        set_state("search_results", results)
                    else:
                        st.warning("No results found. Try adding city/state name, e.g. 'Potheri Chennai'")
                        set_state("search_results", [])
                else:
                    st.warning("Enter a location to search.")

            # Show search results as clickable buttons
            search_results = get_state("search_results") or []
            if search_results:
                st.caption("Select a result to navigate the map:")
                for i, res in enumerate(search_results):
                    # Truncate long labels
                    label = res["label"][:80] + "..." if len(res["label"]) > 80 else res["label"]
                    if st.button(f"📍 {label}", key=f"res_{i}"):
                        set_state("map_center", (res["lat"], res["lon"]))
                        set_state("map_zoom", 15)
                        set_state("search_results", [])
                        st.rerun()

            center = get_state("map_center") or (20.0, 78.0)
            zoom   = get_state("map_zoom") or 5
            
            # Tile layer selector
            google_api_key = os.getenv("GOOGLE_MAPS_API_KEY")
            if google_api_key:
                tile_options = ["Google Roadmap", "Google Satellite", "Google Hybrid", "Google Terrain", "OpenStreetMap"]
            else:
                tile_options = ["OpenStreetMap", "Satellite"]
            
            selected_tile = st.selectbox(
                "Map Type:",
                tile_options,
                index=tile_options.index(get_state("selected_tile", tile_options[0])),
                key="tile_selector"
            )
            set_state("selected_tile", selected_tile)
            
            # Clear selection button
            if bounds:
                if st.button("🗑️ Clear Rectangle (Keep Map Position)", key="clear_bounds"):
                    set_state("analysis_bounds", None)
                    st.rerun()
            
            md = st_folium(_build_map(center[0], center[1], zoom, bounds, selected_tile),
                           width="100%", height=460, key=f"fresh_map_{selected_tile}",
                           returned_objects=["last_active_drawing", "center", "zoom"])
            
            # Update map center and zoom from user interaction
            if md:
                if md.get("center"):
                    new_center = (md["center"]["lat"], md["center"]["lng"])
                    if new_center != center:
                        set_state("map_center", new_center)
                
                if md.get("zoom") and md["zoom"] != zoom:
                    set_state("map_zoom", md["zoom"])
                
                # Handle new rectangle drawing
                if md.get("last_active_drawing"):
                    nb = _bounds_from_drawn(md["last_active_drawing"])
                    if nb and nb != bounds:
                        set_state("analysis_bounds", nb)
                        # Keep the current map position
                        st.rerun()
            
            if bounds:
                st.success(f"✅ lat [{bounds[0]:.5f}, {bounds[1]:.5f}] | lon [{bounds[2]:.5f}, {bounds[3]:.5f}]")
            else:
                st.info("Draw a rectangle on the map to select your area.")

        with manual_tab:
            c1,c2,c3,c4 = st.columns(4)
            mla = c1.number_input("Min Lat", value=12.8200, format="%.6f", key="mla")
            mxa = c2.number_input("Max Lat", value=12.8260, format="%.6f", key="mxa")
            mlo = c3.number_input("Min Lon", value=80.0400, format="%.6f", key="mlo")
            mxo = c4.number_input("Max Lon", value=80.0500, format="%.6f", key="mxo")
            if st.button("Use These Coordinates", key="uc"):
                if mla < mxa and mlo < mxo:
                    nb = (mla, mxa, mlo, mxo)
                    set_state("analysis_bounds", nb)
                    set_state("map_center", ((mla+mxa)/2, (mlo+mxo)/2))
                    set_state("map_zoom", 14); bounds = nb; st.rerun()
                else:
                    st.error("Min must be less than Max.")

        st.markdown("---")

        # Step 2 — Dates
        st.subheader("Step 2 — Date Range")
        c1,c2 = st.columns(2)
        start_date = c1.date_input("Start date", value=date(2025,1,1),  key="sd")
        end_date   = c2.date_input("End date",   value=date(2025,12,31), key="ed")
        st.markdown("---")

        # Auto-detect parameters based on location
        auto_params = _auto_detect_solar_params(bounds)
        
        if bounds and "region" in auto_params:
            st.info(f"🌍 **Detected Region:** {auto_params['region']} - Parameters auto-configured for this climate zone")

        # Step 3 — Weights
        h3c, i3c = st.columns([6,1])
        h3c.subheader("Step 3 — Analysis Weights (Auto-Detected)")
        with i3c.popover("ℹ️"):
            st.markdown("""
**Solar Irradiance Weight**
How much importance to give solar radiation in the suitability score.
Higher = sunnier areas get higher priority. *Range: 0.1–0.9*

**Cloud Frequency Weight**
Auto-set to `1 - Solar Weight`.
Higher = areas with less cloud cover get higher priority.

**Auto-Detection:** Values are automatically set based on your selected location's climate zone.
You can still adjust them manually if needed.

**Example:**
- Solar 0.7, Cloud 0.3 → sunny areas matter more (Desert regions)
- Solar 0.4, Cloud 0.6 → clear sky areas matter more (Cloudy regions)

*Both always sum to 1.0.*
            """)
        solar_weight = st.slider("Solar Irradiance Weight", 0.1, 0.9, auto_params["solar_weight"], 0.05, key="sw")
        cloud_weight = round(1.0 - solar_weight, 2)
        st.caption(f"Cloud Frequency Weight: **{cloud_weight}**")
        st.markdown("---")

        # Step 4 — Panel Params
        h4c, i4c = st.columns([6,1])
        h4c.subheader("Step 4 — Panel Parameters")
        with i4c.popover("ℹ️"):
            st.markdown("""
**Panel Efficiency (%)**
How much sunlight the panel converts to electricity.
- Standard: 15–18% | Premium: 20–22% | High-end: 23–25%
*Default: 20%*

**Panel Size (m²)**
Physical size of one solar panel.
- Residential: 1.6–1.8 m² | Commercial: 2.0–2.5 m²
*Default: 1.7 m²*

**Usable Rooftop Area (%)**
% of rooftop actually available for panels.
Rest is occupied by tanks, AC units, chimneys, walkways.
- Residential: 60–70% | Flat/commercial roof: 75–85%
*Default: 70%*
            """)
        c1,c2,c3 = st.columns(3)
        panel_eff   = c1.slider("Panel Efficiency (%)", 10, 25, 20, 1, key="pe") / 100
        panel_size  = c2.number_input("Panel Size (m²)", 0.5, 5.0, 1.7, 0.1, key="ps")
        usable_frac = c3.slider("Usable Rooftop Area (%)", 40, 90, 70, 5, key="uf") / 100
        st.markdown("---")

        # Step 5 — Solar Resource
        h5c, i5c = st.columns([6,1])
        h5c.subheader("Step 5 — Solar Resource Parameters (Auto-Detected)")
        with i5c.popover("ℹ️"):
            st.markdown("""
**Mean Solar Irradiance (W/m²)**
Average solar radiation on rooftops in the area.
- Low (cloudy/hilly): 100–150 | Moderate: 150–200
- Good (Peninsular India): 200–250 | Excellent (Rajasthan): 250–300

**Cloud Frequency (fraction)**
Fraction of time the area is covered by clouds.
0.0 = always clear | 1.0 = always cloudy
- Chennai/Mumbai: 0.30–0.40 | Delhi: 0.20–0.30 | Rajasthan: 0.10–0.20

**Peak Sun Hours per Day**
Hours per day with full-strength sunlight (≈1000 W/m²).
Different from total daylight hours.
- North India (winter): 4.0–5.0 | South India: 5.0–6.0 | Rajasthan: 6.5–7.5

**Auto-Detection:** Values are automatically set based on your selected location's climate zone.
You can still adjust them manually if needed.
            """)
        st.caption("Area-level estimates used for energy calculations (auto-configured for your region).")
        c1,c2 = st.columns(2)
        mean_irr   = c1.number_input("Mean Solar Irradiance (W/m²)", 50.0, 400.0, auto_params["mean_irradiance"], 5.0, key="mi")
        cloud_freq = c2.slider("Cloud Frequency (fraction)", 0.0, 1.0, auto_params["cloud_frequency"], 0.01, key="cf")
        sun_hours  = st.slider("Peak Sun Hours per Day", 2.0, 9.0, auto_params["peak_sun_hours"], 0.5, key="sh")
        st.markdown("---")

        # Step 6 — Run
        st.subheader("Step 6 — Review & Run")
        if bounds:
            c1,c2 = st.columns(2)
            c1.markdown(f"""
| | |
|---|---|
| **Area** | lat [{bounds[0]:.5f}, {bounds[1]:.5f}] |
| | lon [{bounds[2]:.5f}, {bounds[3]:.5f}] |
| **Date Range** | {start_date} → {end_date} |
| **Solar Weight** | {solar_weight} |
| **Cloud Weight** | {cloud_weight} |
            """)
            c2.markdown(f"""
| | |
|---|---|
| **Panel Efficiency** | {panel_eff*100:.0f}% |
| **Panel Size** | {panel_size} m² |
| **Usable Rooftop** | {usable_frac*100:.0f}% |
| **Mean Irradiance** | {mean_irr} W/m² |
| **Cloud Frequency** | {cloud_freq:.0%} |
| **Peak Sun Hours** | {sun_hours} hrs/day |
            """)
        else:
            st.warning("⚠️ Select an area first (Step 1).")

        if start_date >= end_date:
            st.error("Start date must be before end date.")
        elif st.button("🚀 Run Full Analysis", type="primary",
                       disabled=(bounds is None), key="run_btn"):
            params = {"bounds": bounds, "start_date": start_date, "end_date": end_date,
                      "solar_weight": solar_weight, "cloud_weight": cloud_weight,
                      "panel_efficiency": panel_eff, "panel_size_m2": panel_size,
                      "usable_area_fraction": usable_frac, "mean_irradiance": mean_irr,
                      "cloud_frequency": cloud_freq, "peak_sun_hours": sun_hours}
            log_list = []
            set_state("analysis_log", log_list)
            log_box = st.empty(); status_box = st.empty()
            status_box.info("⏳ Running pipeline... this may take 1–3 minutes.")
            set_state("analysis_running", True)

            def _upd():
                while get_state("analysis_running"):
                    log_box.code("\n".join(get_state("analysis_log") or [])); time.sleep(0.5)
            threading.Thread(target=_upd, daemon=True).start()

            result = _run_pipeline(params, log_list)
            set_state("analysis_running", False); time.sleep(0.6)
            log_box.code("\n".join(log_list))

            if result:
                set_state("buildings_gdf",    result["buildings_gdf"])
                set_state("ranked_buildings", result["ranked_buildings"])
                set_state("analysis_bounds",  result["bounds"])
                set_state("analysis_type", "building")
                status_box.success(f"✅ Done! {len(result['ranked_buildings'])} buildings ranked.")
                st.balloons()
                st.markdown("→ Go to **Visualization** or **Building Explorer**.")
            else:
                status_box.error("❌ Analysis failed. Check the log above.")
                st.info("""
**Common reasons for failure:**
- 🏞️ Open land / solar farm area — OSM has no building footprints here (expected)
- 🌐 OSM data sparse for this region — try a major city or town area
- ⏱️ Overpass API timeout — try again in a few minutes or draw a smaller rectangle
- 📅 Date range has no Sentinel-2 coverage — try a wider date range
                """)



# ═══════════════════════════════════════════════════════════════════════════════
# MAIN RENDER FUNCTION WITH TABS
# ═══════════════════════════════════════════════════════════════════════════════

def render():
    st.title("📡 Analysis")
    
    # Get preferred tab from session state (set by home page buttons)
    preferred_tab = get_state("analysis_tab", "building")
    
    # Map tab names to display names
    tab_options = {
        "building": "🏢 Building Analysis (Urban)",
        "field": "🌾 Field Analysis (Solar Farms)",
        "load": "📂 Load Existing Results"
    }
    
    # Ensure preferred_tab is valid
    if preferred_tab not in tab_options:
        preferred_tab = "building"
    
    # Get list of tab names in order
    tab_keys = list(tab_options.keys())
    tab_labels = list(tab_options.values())
    
    # Create radio button for tab selection with default from session state
    selected_label = st.radio(
        "Choose your analysis type:",
        tab_labels,
        index=tab_keys.index(preferred_tab),
        horizontal=True,
        key="analysis_tab_selector"
    )
    
    # Get the selected tab key
    selected_tab = tab_keys[tab_labels.index(selected_label)]
    
    # Update session state
    set_state("analysis_tab", selected_tab)
    
    st.markdown("---")

    # ══════════════════════════════════════════════════════════════════════
    # TAB 1 — BUILDING ANALYSIS
    # ══════════════════════════════════════════════════════════════════════
    if selected_tab == "building":
        st.info("""
**🏢 Building Analysis** - Best for urban areas with rooftops
- Detects individual buildings via OpenStreetMap
- Analyzes each building separately
- Ranks buildings by solar suitability
- Output: Building-by-building rankings, top 10 list, priority tiers
        """)
        
        render_building_analysis()
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 2 — FIELD ANALYSIS
    # ══════════════════════════════════════════════════════════════════════
    elif selected_tab == "field":
        st.info("""
**🌾 Field Analysis** - Best for open land and solar farms
- Analyzes entire area as one unit (no building detection)
- Creates suitability maps for large areas
- Identifies best zones for panel placement
- Output: Total capacity, suitability maps, zone recommendations
        """)
        
        from streamlit_app._pages.field_analysis_tab import render_field_analysis
        render_field_analysis()

    # ══════════════════════════════════════════════════════════════════════
    # TAB 3 — LOAD RESULTS
    # ══════════════════════════════════════════════════════════════════════
    elif selected_tab == "load":
        render_load_results()


def render_load_results():
    """Render load existing results tab"""
    st.caption("Upload a `buildings.geojson` generated by a previous analysis.")

    uploaded = st.file_uploader("Upload buildings.geojson",
                                type=["geojson","json"], key="geojson_uploader")
    if uploaded is None:
        st.info("Upload a GeoJSON file to get started.")
        with st.expander("What file should I upload?"):
            st.markdown("""
The file is generated automatically after Fresh Analysis or running `run_kattankulathur.py`.

**Location:**
```
outputs/<location_name>/buildings.geojson
```
**Contains:** building polygons, `building_id`, `rooftop_area_m2`, `suitability_score`,
`suitability_class`, `annual_energy_kwh`, `num_panels`, `panel_capacity_kw`,
`priority_rank`, `priority_tier`.

Missing columns are computed automatically.
            """)
    else:
        try:
            with st.spinner("Parsing GeoJSON..."):
                gdf    = _load_geojson(uploaded.read())
                gdf    = _ensure_columns(gdf)
                bounds = (gdf.total_bounds[1], gdf.total_bounds[3],
                          gdf.total_bounds[0], gdf.total_bounds[2])
                ranked = gdf.drop(columns=["geometry"], errors="ignore").to_dict("records")
            st.success(f"✅ Loaded {len(gdf)} buildings.")
        except Exception as e:
            st.error(f"Failed to parse file: {e}")
            return

        set_state("buildings_gdf",    gdf)
        set_state("ranked_buildings", ranked)
        set_state("analysis_bounds",  bounds)
        set_state("analysis_type", "building")

        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Buildings", len(gdf))
        c2.metric("Energy Potential", f"{gdf['annual_energy_kwh'].sum():,.0f} kWh/yr")
        c3.metric("Total Capacity",   f"{gdf['panel_capacity_kw'].sum():.1f} kW")
        hc = (gdf["suitability_class"]=="high").sum()
        c4.metric("High Suitability", f"{hc} ({hc/len(gdf)*100:.0f}%)")

        st.markdown("---")
        st.subheader("Building Map")
        st.caption("🟢 High  🟡 Medium  🔴 Low — hover a building for details")
        if FOLIUM_OK:
            _preview_map(gdf, bounds)
        else:
            st.warning("Install folium for map preview.")
        st.markdown("---")
        st.markdown("→ Go to **Building Explorer**, **Visualization**, or **Export**.")
