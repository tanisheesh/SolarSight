"""Visualization page — folium map with color-coded buildings + matplotlib charts."""
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

from streamlit_app.utils.session_state import get_state, set_state

try:
    import folium
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:
    FOLIUM_OK = False


def _color(suit_class):
    return {"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}.get(suit_class or "low", "#95a5a6")


def _build_map(gdf, bounds, highlight_id=None):
    min_lat, max_lat, min_lon, max_lon = bounds
    center = ((min_lat + max_lat) / 2, (min_lon + max_lon) / 2)
    m = folium.Map(location=center, zoom_start=16, tiles="OpenStreetMap")

    for _, row in gdf.iterrows():
        try:
            bid = row.get("building_id", "?")
            suit = row.get("suitability_class", "low") or "low"
            score = row.get("suitability_score", 0) or 0
            energy = row.get("annual_energy_kwh", 0) or 0
            panels = row.get("num_panels", 0) or 0
            rank = row.get("priority_rank", "?")

            is_highlight = (bid == highlight_id)
            fill_color = "#3498db" if is_highlight else _color(suit)
            weight = 3 if is_highlight else 1

            folium.GeoJson(
                row.geometry.__geo_interface__,
                style_function=lambda f, c=fill_color, w=weight: {
                    "fillColor": c, "color": "#2c3e50",
                    "weight": w, "fillOpacity": 0.75,
                },
                tooltip=folium.Tooltip(
                    f"<b>{bid}</b> (Rank #{rank})<br>"
                    f"Score: {score:.2f} | {suit.title()}<br>"
                    f"Energy: {energy:.0f} kWh/yr<br>"
                    f"Panels: {panels}"
                ),
            ).add_to(m)
        except Exception:
            continue

    legend_html = """
    <div style="position:fixed;bottom:30px;left:30px;z-index:1000;background:white;
                padding:10px;border-radius:8px;border:1px solid #ccc;font-size:13px;color:#000;">
        <b style="color:#000;">Suitability</b><br>
        <span style="color:#2ecc71">■</span> <span style="color:#000;">High (&gt;0.7)</span><br>
        <span style="color:#f39c12">■</span> <span style="color:#000;">Medium (0.4–0.7)</span><br>
        <span style="color:#e74c3c">■</span> <span style="color:#000;">Low (&lt;0.4)</span><br>
        <span style="color:#3498db">■</span> <span style="color:#000;">Selected</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    return m


def render():
    st.title("🗺️ Visualization")

    gdf = get_state("buildings_gdf")
    bounds = get_state("analysis_bounds")
    analysis_type = get_state("analysis_type", "building")  # Default to building for backward compatibility

    if gdf is None or bounds is None:
        st.warning("No data loaded. Run an Analysis first.")
        if st.button("Go to Analysis"):
            set_state("current_page", "Analysis")
            st.rerun()
        return

    if not FOLIUM_OK:
        st.error("Install folium: `pip install folium streamlit-folium`")
        return

    # Show analysis type indicator
    if analysis_type == "field":
        st.info("🌾 **Field/Land Analysis** - Showing area-wide suitability data")
    else:
        st.info("🏢 **Building Analysis** - Showing individual building data")

    # ── Summary metrics ───────────────────────────────────────────────────
    total_energy = gdf["annual_energy_kwh"].sum() if "annual_energy_kwh" in gdf.columns else 0
    total_cap = gdf["panel_capacity_kw"].sum() if "panel_capacity_kw" in gdf.columns else 0
    high_pct = (gdf["suitability_class"] == "high").mean() * 100 if "suitability_class" in gdf.columns else 0
    med_pct = (gdf["suitability_class"] == "medium").mean() * 100 if "suitability_class" in gdf.columns else 0

    c1, c2, c3, c4 = st.columns(4)
    
    if analysis_type == "field":
        c1.metric("Areas/Zones", len(gdf))
        c2.metric("Energy Potential", f"{total_energy:,.0f} kWh/yr")
        c3.metric("Total Capacity", f"{total_cap:.1f} kW")
        c4.metric("High Suitability", f"{high_pct:.0f}%")
    else:
        c1.metric("Buildings", len(gdf))
        c2.metric("Energy Potential", f"{total_energy:,.0f} kWh/yr")
        c3.metric("Total Capacity", f"{total_cap:.1f} kW")
        c4.metric("High Suitability", f"{high_pct:.0f}%")

    st.markdown("---")

    # ── Map + charts layout ───────────────────────────────────────────────
    map_col, chart_col = st.columns([3, 2])

    with map_col:
        if analysis_type == "field":
            st.subheader("Field/Land Suitability Map")
        else:
            st.subheader("Building Map")
        
        highlight = get_state("selected_building_id")
        m = _build_map(gdf, bounds, highlight_id=highlight)
        st_folium(m, width="100%", height=520, key="viz_map")

    with chart_col:
        st.subheader("Charts")

        tab1, tab2, tab3 = st.tabs(["Suitability", "Energy", "Area"])

        with tab1:
            if "suitability_class" in gdf.columns:
                counts = gdf["suitability_class"].value_counts()
                if len(counts) > 0:
                    fig, ax = plt.subplots(figsize=(5, 5), facecolor='white')
                    colors = [_color(c) for c in counts.index]
                    wedges, texts, autotexts = ax.pie(counts.values, labels=counts.index, colors=colors,
                           autopct="%1.1f%%", startangle=90, textprops={'fontsize': 12, 'weight': 'bold'})
                    # Make percentage text more visible
                    for autotext in autotexts:
                        autotext.set_color('white')
                        autotext.set_fontsize(11)
                    ax.set_title("Suitability Distribution", fontsize=14, weight='bold', pad=20)
                    st.pyplot(fig)
                    plt.close(fig)
                else:
                    st.info("No suitability data available")
            else:
                st.info("No suitability classification available")

        with tab2:
            if "annual_energy_kwh" in gdf.columns and "suitability_class" in gdf.columns:
                fig, ax = plt.subplots(figsize=(5, 4), facecolor='white')
                has_data = False
                for cls, color in [("high", "#2ecc71"), ("medium", "#f39c12"), ("low", "#e74c3c")]:
                    subset = gdf[gdf["suitability_class"] == cls]["annual_energy_kwh"]
                    if len(subset) > 0:
                        ax.hist(subset, bins=15, color=color, alpha=0.7, label=cls.title())
                        has_data = True
                if has_data:
                    ax.set_xlabel("Annual Energy (kWh/yr)", fontsize=11, weight='bold')
                    ax.set_ylabel("Count", fontsize=11, weight='bold')
                    ax.set_title("Energy Distribution", fontsize=14, weight='bold', pad=15)
                    ax.legend(fontsize=10)
                    ax.tick_params(labelsize=10)
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)
                else:
                    st.info("No energy data available")
            else:
                st.info("No energy data available")

        with tab3:
            # Check for area column - different for building vs field analysis
            area_col = None
            if "rooftop_area_m2" in gdf.columns:
                area_col = "rooftop_area_m2"
                area_label = "Rooftop Area (m²)"
            elif "total_area_m2" in gdf.columns:
                area_col = "total_area_m2"
                area_label = "Total Area (m²)"
            elif "usable_area_m2" in gdf.columns:
                area_col = "usable_area_m2"
                area_label = "Usable Area (m²)"
            
            if area_col:
                area_data = gdf[area_col].dropna()
                if len(area_data) > 0:
                    fig, ax = plt.subplots(figsize=(5, 4), facecolor='white')
                    ax.hist(area_data, bins=20, color="#3498db", edgecolor="black", alpha=0.7)
                    ax.set_xlabel(area_label, fontsize=11, weight='bold')
                    ax.set_ylabel("Count", fontsize=11, weight='bold')
                    ax.set_title("Area Distribution", fontsize=14, weight='bold', pad=15)
                    ax.tick_params(labelsize=10)
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)
                else:
                    st.info("No area data available")
            else:
                st.info("No area data available")

    st.markdown("---")

    # ── Top 10 table ──────────────────────────────────────────────────────
    if analysis_type == "field":
        st.subheader("Top 10 Areas/Zones by Suitability")
    else:
        st.subheader("Top 10 Buildings")
    
    if "priority_rank" in gdf.columns:
        top10 = gdf.sort_values("priority_rank").head(10)
        show_cols = [c for c in ["priority_rank", "building_id", "suitability_class",
                                  "suitability_score", "annual_energy_kwh",
                                  "num_panels", "rooftop_area_m2"] if c in top10.columns]
        st.dataframe(top10[show_cols].reset_index(drop=True), use_container_width=True)
