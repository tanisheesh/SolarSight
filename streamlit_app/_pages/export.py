"""Export page — download maps, GeoJSON, CSV, KML, Excel."""
import io
import json
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from streamlit_app.utils.session_state import get_state, set_state


def _suitability_map_bytes(gdf, bounds, dpi=150):
    min_lat, max_lat, min_lon, max_lon = bounds
    fig, ax = plt.subplots(figsize=(12, 10))
    color_map = {"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}
    gdf["_color"] = gdf["suitability_class"].map(color_map).fillna("#95a5a6")
    gdf.plot(ax=ax, color=gdf["_color"], edgecolor="black", linewidth=0.5, alpha=0.8)
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Solar Installation Suitability", fontsize=14, fontweight="bold")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3); ax.ticklabel_format(useOffset=False, style="plain")
    patches = [mpatches.Patch(color=c, label=l) for l, c in
               [("High", "#2ecc71"), ("Medium", "#f39c12"), ("Low", "#e74c3c")]]
    ax.legend(handles=patches, loc="upper right")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _energy_map_bytes(gdf, bounds, dpi=150):
    min_lat, max_lat, min_lon, max_lon = bounds
    fig, ax = plt.subplots(figsize=(12, 10))
    gdf.plot(ax=ax, column="annual_energy_kwh", cmap="YlOrRd", edgecolor="black",
             linewidth=0.5, legend=True,
             legend_kwds={"label": "Annual Energy (kWh/yr)", "orientation": "vertical"})
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Annual Energy Potential", fontsize=14, fontweight="bold")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3); ax.ticklabel_format(useOffset=False, style="plain")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _top10_map_bytes(gdf, bounds, dpi=150):
    min_lat, max_lat, min_lon, max_lon = bounds
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Handle both building and field analysis
    if "building_id" in gdf.columns:
        top10_ids = gdf.sort_values("priority_rank").head(10)["building_id"].tolist() if "priority_rank" in gdf.columns else []
        gdf["_is_top"] = gdf["building_id"].isin(top10_ids)
    else:
        # Field analysis - use index
        top10_indices = gdf.sort_values("priority_rank").head(10).index.tolist() if "priority_rank" in gdf.columns else []
        gdf["_is_top"] = gdf.index.isin(top10_indices)
    
    gdf[~gdf["_is_top"]].plot(ax=ax, color="lightgray", edgecolor="black", linewidth=0.5, alpha=0.5)
    gdf[gdf["_is_top"]].plot(ax=ax, color="#e74c3c", edgecolor="black", linewidth=1, alpha=0.9)
    for _, row in gdf[gdf["_is_top"]].iterrows():
        try:
            c = row.geometry.centroid
            rank = row.get("priority_rank", "?")
            ax.annotate(str(rank), xy=(c.x, c.y), ha="center", fontsize=7,
                        fontweight="bold", color="white",
                        bbox=dict(boxstyle="circle", facecolor="#e74c3c", edgecolor="black"))
        except Exception:
            pass
    ax.set_xlim(min_lon - 0.0005, max_lon + 0.0005)
    ax.set_ylim(min_lat - 0.0005, max_lat + 0.0005)
    ax.set_title("Top 10 Buildings for Solar Installation", fontsize=14, fontweight="bold")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(True, alpha=0.3); ax.ticklabel_format(useOffset=False, style="plain")
    patches = [mpatches.Patch(color="#e74c3c", label="Top 10"),
               mpatches.Patch(color="lightgray", label="Others")]
    ax.legend(handles=patches, loc="upper right")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _kml(gdf, top_n=50):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
             f'<name>Solar Priority Top {top_n}</name>']
    for _, row in gdf.head(top_n).iterrows():
        try:
            c = row.geometry.centroid
            bid = row.get("building_id", "?")
            score = row.get("suitability_score", 0) or 0
            energy = row.get("annual_energy_kwh", 0) or 0
            lines += [
                "<Placemark>",
                f"<name>{bid}</name>",
                f"<description>Score: {score:.2f} | Energy: {energy:.0f} kWh/yr</description>",
                f"<Point><coordinates>{c.x},{c.y},0</coordinates></Point>",
                "</Placemark>",
            ]
        except Exception:
            continue
    lines += ["</Document></kml>"]
    return "\n".join(lines)


def render():
    st.title("📥 Export & Download")

    gdf = get_state("buildings_gdf")
    bounds = get_state("analysis_bounds")

    if gdf is None:
        st.warning("No data to export. Run Fresh Analysis or Load Results first.")
        return

    # Status
    c1, c2, c3 = st.columns(3)
    c1.metric("Buildings", len(gdf))
    c2.metric("Energy Potential", f"{gdf['annual_energy_kwh'].sum():,.0f} kWh/yr" if "annual_energy_kwh" in gdf.columns else "—")
    c3.metric("Capacity", f"{gdf['panel_capacity_kw'].sum():.1f} kW" if "panel_capacity_kw" in gdf.columns else "—")

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["🗺️ Maps", "🏢 Building Reports", "📊 Data Files"])

    # ── Tab 1: Maps ───────────────────────────────────────────────────────
    with tab1:
        if bounds is None:
            st.warning("No bounds available for map generation.")
        else:
            dpi = st.select_slider("Resolution (DPI)", [72, 150, 300], value=150)
            maps_to_export = st.multiselect(
                "Maps to generate",
                ["Suitability Map", "Energy Potential Map", "Top 10 Buildings Map"],
                default=["Suitability Map"],
            )
            if st.button("Generate Maps", type="primary"):
                for map_name in maps_to_export:
                    try:
                        if map_name == "Suitability Map":
                            data = _suitability_map_bytes(gdf.copy(), bounds, dpi)
                            fname = "suitability_map.png"
                        elif map_name == "Energy Potential Map":
                            data = _energy_map_bytes(gdf.copy(), bounds, dpi)
                            fname = "energy_potential_map.png"
                        else:
                            data = _top10_map_bytes(gdf.copy(), bounds, dpi)
                            fname = "top10_buildings_map.png"

                        st.download_button(f"⬇️ Download {map_name}", data=data,
                                           file_name=fname, mime="image/png",
                                           key=f"dl_map_{map_name}")
                    except Exception as e:
                        st.error(f"Failed to generate {map_name}: {e}")

    # ── Tab 2: Building Reports ───────────────────────────────────────────
    with tab2:
        fmt = st.selectbox("Format", ["CSV", "GeoJSON", "KML", "Excel"])
        
        # Fix slider when only 1 building
        if len(gdf) > 1:
            max_val = max(10, len(gdf))
            default_val = min(50, len(gdf))
            top_n = st.slider("Top N buildings (by rank)", 1, max_val, default_val)
        else:
            top_n = 1
            st.info("Only 1 building/area available")
        
        include_all = st.checkbox("Include all buildings")
        subset = gdf if include_all else gdf.sort_values("priority_rank").head(top_n) if "priority_rank" in gdf.columns else gdf.head(top_n)

        if st.button("Export Building Report", type="primary"):
            try:
                if fmt == "CSV":
                    data = subset.drop(columns=["geometry"], errors="ignore").to_csv(index=False)
                    st.download_button("⬇️ Download CSV", data, "building_report.csv", "text/csv", key="dl_csv")
                elif fmt == "GeoJSON":
                    data = subset.to_json()
                    st.download_button("⬇️ Download GeoJSON", data, "buildings.geojson", "application/geo+json", key="dl_geojson")
                elif fmt == "KML":
                    data = _kml(subset, top_n=len(subset))
                    st.download_button("⬇️ Download KML", data, "buildings.kml",
                                       "application/vnd.google-earth.kml+xml", key="dl_kml")
                elif fmt == "Excel":
                    buf = io.BytesIO()
                    subset.drop(columns=["geometry"], errors="ignore").to_excel(buf, index=False, engine="openpyxl")
                    buf.seek(0)
                    st.download_button("⬇️ Download Excel", buf.getvalue(), "building_report.xlsx",
                                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                       key="dl_xlsx")
            except Exception as e:
                st.error(f"Export failed: {e}")

        st.markdown("---")
        st.subheader("Installation Priority List")
        
        # Fix slider when only 1 building
        if len(gdf) > 1:
            min_val = min(5, len(gdf))
            max_val = min(100, len(gdf))
            default_val = min(20, len(gdf))
            pn = st.slider("Priority list size", min_val, max_val, default_val, key="pn_slider")
        else:
            pn = 1
            st.info("Only 1 building/area available")
        
        if st.button("Export Priority List (CSV)"):
            top = gdf.sort_values("priority_rank").head(pn) if "priority_rank" in gdf.columns else gdf.head(pn)
            csv = top.drop(columns=["geometry"], errors="ignore").to_csv(index=False)
            st.download_button("⬇️ Download Priority List", csv,
                               f"priority_list_top{pn}.csv", "text/csv", key="dl_priority")

    # ── Tab 3: Data Files ─────────────────────────────────────────────────
    with tab3:
        st.subheader("Raw Data")
        if st.button("Export All Buildings (CSV)"):
            csv = gdf.drop(columns=["geometry"], errors="ignore").to_csv(index=False)
            st.download_button("⬇️ Download All Buildings CSV", csv,
                               "all_buildings.csv", "text/csv", key="dl_all_csv")

        if st.button("Export Full GeoJSON"):
            data = gdf.to_json()
            st.download_button("⬇️ Download Full GeoJSON", data,
                               "buildings_full.geojson", "application/geo+json", key="dl_full_geojson")

        if bounds:
            if st.button("Export Bounds (JSON)"):
                bounds_data = json.dumps({
                    "min_lat": bounds[0], "max_lat": bounds[1],
                    "min_lon": bounds[2], "max_lon": bounds[3],
                }, indent=2)
                st.download_button("⬇️ Download Bounds JSON", bounds_data,
                                   "analysis_bounds.json", "application/json", key="dl_bounds")
