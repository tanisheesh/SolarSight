"""Building Explorer — search, filter, compare real buildings."""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd

from streamlit_app.utils.session_state import get_state, set_state


def _color_icon(suit_class):
    return {"high": "🟢", "medium": "🟡", "low": "🔴"}.get(suit_class or "low", "⚪")


def render():
    st.title("🏢 Building/Area Explorer")

    gdf = get_state("buildings_gdf")
    analysis_type = get_state("analysis_type", "building")

    if gdf is None:
        st.warning("No data. Run Analysis first.")
        if st.button("Go to Analysis"):
            set_state("current_page", "Analysis")
            st.rerun()
        return

    # Show analysis type indicator
    if analysis_type == "field":
        st.info("🌾 **Field/Land Analysis** - Exploring area/zone data")
    else:
        st.info("🏢 **Building Analysis** - Exploring individual buildings")

    left, right = st.columns([4, 6])

    # ── Left: filters + list ──────────────────────────────────────────────
    with left:
        if analysis_type == "field":
            st.subheader(f"Areas/Zones ({len(gdf)})")
        else:
            st.subheader(f"Buildings ({len(gdf)})")

        search = st.text_input("Search by ID", key="be_search")
        f_class = st.selectbox("Suitability class", ["All", "high", "medium", "low"], key="be_class")
        f_type = st.selectbox("Type", ["All", "residential", "commercial", "industrial"], key="be_type")
        sort_by = st.selectbox("Sort by", ["Priority Rank", "Suitability Score", "Annual Energy", "Rooftop Area"], key="be_sort")

        filtered = gdf.copy()

        if search and "building_id" in filtered.columns:
            filtered = filtered[filtered["building_id"].str.contains(search, case=False, na=False)]

        if f_class != "All" and "suitability_class" in filtered.columns:
            filtered = filtered[filtered["suitability_class"] == f_class]

        if f_type != "All" and "classification" in filtered.columns:
            filtered = filtered[filtered["classification"] == f_type]

        sort_map = {
            "Priority Rank": ("priority_rank", True),
            "Suitability Score": ("suitability_score", False),
            "Annual Energy": ("annual_energy_kwh", False),
            "Rooftop Area": ("rooftop_area_m2", False),
        }
        sort_col, asc = sort_map[sort_by]
        if sort_col in filtered.columns:
            filtered = filtered.sort_values(sort_col, ascending=asc)

        show_tiers = st.checkbox("Group by Priority Tier", key="be_tiers")
        if show_tiers and "priority_tier" in filtered.columns:
            for tier, icon in [("Tier 1", "🟢"), ("Tier 2", "🟡"), ("Tier 3", "🔴")]:
                n = (filtered["priority_tier"] == tier).sum()
                if n:
                    st.markdown(f"{icon} **{tier}** — {n} buildings")

        display_cols = [c for c in ["priority_rank", "building_id", "suitability_class",
                                     "suitability_score", "annual_energy_kwh"] if c in filtered.columns]
        display_df = filtered[display_cols].reset_index(drop=True)

        st.caption(f"{len(display_df)} buildings shown")
        sel = st.dataframe(display_df, on_select="rerun", selection_mode="single-row",
                           use_container_width=True, key="be_table")

        rows = sel.selection.get("rows", []) if hasattr(sel, "selection") else []
        if rows and rows[0] < len(filtered):
            bid = filtered.iloc[rows[0]].get("building_id")
            if bid:
                set_state("selected_building_id", bid)

    # ── Right: detail card ────────────────────────────────────────────────
    with right:
        selected_id = get_state("selected_building_id")

        if selected_id and "building_id" in gdf.columns:
            matches = gdf[gdf["building_id"] == selected_id]
            if len(matches):
                b = matches.iloc[0]

                suit = b.get("suitability_class") or "low"
                score = float(b.get("suitability_score") or 0)
                energy = float(b.get("annual_energy_kwh") or 0)
                panels = int(b.get("num_panels") or 0)
                capacity = float(b.get("panel_capacity_kw") or 0)
                area = float(b.get("rooftop_area_m2") or 0)
                usable = float(b.get("usable_area_m2") or area * 0.7)
                rank = b.get("priority_rank", "?")
                tier = b.get("priority_tier", "?")
                btype = b.get("classification", "unknown")

                st.subheader(f"{_color_icon(suit)} Building {selected_id}")

                c1, c2, c3 = st.columns(3)
                c1.metric("Suitability Score", f"{score:.2f}", delta=f"{score - 0.5:+.2f}")
                c2.metric("Annual Energy", f"{energy:,.0f} kWh")
                c3.metric("Solar Panels", panels)

                c1, c2, c3 = st.columns(3)
                c1.metric("Capacity", f"{capacity:.1f} kW")
                c2.metric("Rooftop Area", f"{area:.0f} m²")
                c3.metric("Usable Area", f"{usable:.0f} m²")

                st.markdown(f"""
| Field | Value |
|---|---|
| Suitability Class | {_color_icon(suit)} {suit.title()} |
| Priority Rank | #{rank} |
| Priority Tier | {tier} |
| Building Type | {btype.title()} |
                """)

                # Mini bar chart for this building vs average
                if "annual_energy_kwh" in gdf.columns:
                    avg_energy = gdf["annual_energy_kwh"].mean()
                    fig, ax = plt.subplots(figsize=(4, 2.5))
                    ax.bar(["This Building", "Average"], [energy, avg_energy],
                           color=["#2ecc71" if suit == "high" else "#f39c12", "#95a5a6"])
                    ax.set_ylabel("kWh/yr")
                    ax.set_title("Energy vs Average")
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)
            else:
                st.info("Selected building not found in current filter.")
        else:
            st.info("Select a building from the list to see its details.")

        # ── Compare tool ──────────────────────────────────────────────────
        st.markdown("---")
        with st.expander("📊 Compare Buildings"):
            all_ids = gdf["building_id"].tolist() if "building_id" in gdf.columns else []
            compare_ids = st.multiselect("Select up to 4 buildings", all_ids, max_selections=4)
            if compare_ids:
                cdf = gdf[gdf["building_id"].isin(compare_ids)]
                show = [c for c in ["building_id", "suitability_score", "annual_energy_kwh",
                                     "num_panels", "rooftop_area_m2", "panel_capacity_kw"]
                        if c in cdf.columns]
                st.dataframe(cdf[show], use_container_width=True)

                if "annual_energy_kwh" in cdf.columns:
                    fig, ax = plt.subplots(figsize=(6, 3))
                    colors = [_color_icon(c).replace("🟢", "#2ecc71").replace("🟡", "#f39c12")
                              .replace("🔴", "#e74c3c").replace("⚪", "#95a5a6")
                              for c in cdf.get("suitability_class", ["low"] * len(cdf))]
                    bar_colors = []
                    for c in cdf["suitability_class"] if "suitability_class" in cdf.columns else ["low"] * len(cdf):
                        bar_colors.append({"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"}.get(c, "#95a5a6"))
                    ax.bar(cdf["building_id"], cdf["annual_energy_kwh"], color=bar_colors)
                    ax.set_xlabel("Building ID")
                    ax.set_ylabel("Annual Energy (kWh/yr)")
                    ax.set_title("Energy Comparison")
                    plt.xticks(rotation=15)
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)
