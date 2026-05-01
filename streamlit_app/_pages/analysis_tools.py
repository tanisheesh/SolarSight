"""Analysis Tools — threshold analysis, stats, economic calculator, planner."""
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from streamlit_app.utils.session_state import get_state, set_state


def render():
    st.title("🔧 Analysis Tools")

    gdf = get_state("buildings_gdf")
    bounds = get_state("analysis_bounds")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Threshold Analysis",
        "📈 Statistical Summary",
        "💰 Economic Calculator",
        "📅 Installation Planner",
    ])

    # ── Tab 1: Threshold Analysis ─────────────────────────────────────────
    with tab1:
        if gdf is None:
            st.info("Load data first.")
        else:
            st.subheader("Suitability Threshold Adjustment")
            
            st.info("💡 Adjust thresholds to see how classification changes. Click 'Apply' to update the actual data.")
            
            c1, c2 = st.columns([1, 2])
            with c1:
                high_t = st.slider("High threshold", 0.5, 0.95, 0.7, 0.05, key="high_threshold")
                med_t = st.slider("Medium threshold", 0.1, 0.6, 0.4, 0.05, key="med_threshold")
                
                st.markdown("---")
                
                if st.button("✅ Apply New Thresholds", type="primary", use_container_width=True):
                    if "suitability_score" in gdf.columns:
                        # Reclassify based on new thresholds
                        def classify(score):
                            if score >= high_t:
                                return "high"
                            elif score >= med_t:
                                return "medium"
                            else:
                                return "low"
                        
                        gdf["suitability_class"] = gdf["suitability_score"].apply(classify)
                        
                        # Update ranked buildings too
                        ranked = get_state("ranked_buildings")
                        if ranked:
                            for building in ranked:
                                score = building.get("suitability_score", 0)
                                building["suitability_class"] = classify(score)
                            set_state("ranked_buildings", ranked)
                        
                        # Save updated GDF
                        set_state("buildings_gdf", gdf)
                        
                        st.success("✅ Thresholds applied! Data reclassified.")
                        st.rerun()

            with c2:
                if "suitability_score" in gdf.columns:
                    scores = gdf["suitability_score"].dropna()
                    high_count = (scores >= high_t).sum()
                    med_count = ((scores >= med_t) & (scores < high_t)).sum()
                    low_count = (scores < med_t).sum()
                    
                    high_pct = (scores >= high_t).mean() * 100
                    med_pct = ((scores >= med_t) & (scores < high_t)).mean() * 100
                    low_pct = 100 - high_pct - med_pct

                    fig, ax = plt.subplots(figsize=(6, 6), facecolor='white')
                    
                    wedges, texts, autotexts = ax.pie(
                        [high_pct, med_pct, low_pct],
                        labels=["High", "Medium", "Low"],
                        colors=["#2ecc71", "#f39c12", "#e74c3c"],
                        autopct="%1.1f%%", 
                        startangle=90,
                        explode=(0.05, 0, 0),
                        shadow=True,
                        textprops={'fontsize': 11, 'weight': 'bold'}
                    )
                    
                    ax.set_title("Suitability Distribution (Preview)", fontsize=14, weight='bold', pad=20)
                    
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)

                    st.markdown("---")
                    st.markdown("### Building Counts")
                    c1b, c2b, c3b = st.columns(3)
                    c1b.metric("High", f"{high_count}", f"{high_pct:.1f}%")
                    c2b.metric("Medium", f"{med_count}", f"{med_pct:.1f}%")
                    c3b.metric("Low", f"{low_count}", f"{low_pct:.1f}%")
                    
                    # Show threshold values
                    st.markdown("---")
                    st.markdown("### Current Thresholds")
                    st.markdown(f"- **High:** Score ≥ {high_t:.2f}")
                    st.markdown(f"- **Medium:** {med_t:.2f} ≤ Score < {high_t:.2f}")
                    st.markdown(f"- **Low:** Score < {med_t:.2f}")

    # ── Tab 2: Statistical Summary ────────────────────────────────────────
    with tab2:
        if gdf is None:
            st.info("Load data first.")
        else:
            st.subheader("Building Statistics")

            numeric_cols = ["suitability_score", "annual_energy_kwh", "rooftop_area_m2",
                            "num_panels", "panel_capacity_kw", "mean_irradiance_w_m2"]
            available = [c for c in numeric_cols if c in gdf.columns]

            if available:
                stats = gdf[available].describe().T[["mean", "std", "min", "50%", "max"]]
                stats.columns = ["Mean", "Std Dev", "Min", "Median", "Max"]
                st.dataframe(stats.round(2), use_container_width=True)

            st.markdown("---")
            st.subheader("Distribution Charts")
            col_to_plot = st.selectbox("Select metric", available)
            if col_to_plot:
                fig, ax = plt.subplots(figsize=(7, 3))
                ax.hist(gdf[col_to_plot].dropna(), bins=25, color="#3498db", edgecolor="black", alpha=0.7)
                ax.set_xlabel(col_to_plot)
                ax.set_ylabel("Count")
                ax.set_title(f"Distribution of {col_to_plot}")
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

            if "suitability_class" in gdf.columns and "annual_energy_kwh" in gdf.columns:
                st.markdown("---")
                st.subheader("Energy by Suitability Class")
                fig, ax = plt.subplots(figsize=(6, 3))
                for cls, color in [("high", "#2ecc71"), ("medium", "#f39c12"), ("low", "#e74c3c")]:
                    subset = gdf[gdf["suitability_class"] == cls]["annual_energy_kwh"]
                    if len(subset):
                        ax.hist(subset, bins=15, color=color, alpha=0.7, label=cls)
                ax.set_xlabel("Annual Energy (kWh/yr)")
                ax.set_ylabel("Count")
                ax.legend()
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

    # ── Tab 3: Economic Calculator ────────────────────────────────────────
    with tab3:
        st.subheader("Per-Rooftop Economic Calculator")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**System Parameters**")
            panel_cost = st.number_input("Panel cost (₹/kW)", value=50000, step=5000)
            install_pct = st.slider("Installation cost (% of panel cost)", 10, 40, 20)
            elec_rate = st.number_input("Electricity rate (₹/kWh)", value=8.0, step=0.5)
            degradation = st.slider("Annual degradation (%)", 0.0, 2.0, 0.5, 0.1)
            lifetime = st.slider("System lifetime (years)", 10, 30, 25)
        with c2:
            st.markdown("**Rooftop Parameters**")
            area = st.number_input("Rooftop area (m²)", value=100, step=10)
            efficiency = st.slider("Panel efficiency (%)", 15, 25, 20)
            sun_hours = st.slider("Peak sun hours/day", 3.0, 7.0, 5.5, 0.5)

        usable = area * 0.7
        n_panels = int(usable / 1.7)
        cap_kw = n_panels * 0.35
        annual_kwh = cap_kw * sun_hours * 365 * (efficiency / 20)
        total_cost = cap_kw * panel_cost * (1 + install_pct / 100)
        annual_savings = annual_kwh * elec_rate
        payback = total_cost / annual_savings if annual_savings > 0 else float("inf")
        total_savings = sum(annual_savings * ((1 - degradation / 100) ** y) for y in range(lifetime))
        roi = (total_savings - total_cost) / total_cost * 100 if total_cost > 0 else 0

        st.markdown("---")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Capacity", f"{cap_kw:.1f} kW")
        c2.metric("Annual Energy", f"{annual_kwh:.0f} kWh")
        c3.metric("Payback", f"{payback:.1f} yrs" if payback != float("inf") else "N/A")
        c4.metric("ROI", f"{roi:.0f}%")
        c1, c2 = st.columns(2)
        c1.metric("Total Cost", f"₹{total_cost:,.0f}")
        c2.metric(f"{lifetime}-yr Savings", f"₹{total_savings:,.0f}")

    # ── Tab 4: Installation Planner ───────────────────────────────────────
    with tab4:
        st.subheader("Budget & Timeline Planner")
        c1, c2 = st.columns(2)
        with c1:
            budget = st.number_input("Total budget (₹)", value=1000000, step=100000)
            cost_per_kw = st.number_input("Cost per kW installed (₹)", value=60000, step=5000)
            monthly_kw = st.slider("Monthly installation capacity (kW)", 10, 500, 50)
        with c2:
            max_kw = budget / cost_per_kw if cost_per_kw > 0 else 0
            months = max_kw / monthly_kw if monthly_kw > 0 else 0
            c1b, c2b, c3b = st.columns(3)
            c1b.metric("Max Capacity", f"{max_kw:.0f} kW")
            c2b.metric("Timeline", f"{months:.0f} months")
            c3b.metric("Est. Annual Energy", f"{max_kw * 5.5 * 365:.0f} kWh")

        if gdf is not None and "panel_capacity_kw" in gdf.columns and "suitability_score" in gdf.columns:
            st.markdown("---")
            st.subheader("Buildings Within Budget")
            sorted_gdf = gdf.sort_values("suitability_score", ascending=False)
            cum_cost = (sorted_gdf["panel_capacity_kw"] * cost_per_kw).cumsum()
            affordable = sorted_gdf[cum_cost <= budget]
            st.metric("Buildings covered", len(affordable))
            if len(affordable):
                st.metric("Total capacity", f"{affordable['panel_capacity_kw'].sum():.1f} kW")
                show = [c for c in ["building_id", "suitability_score", "panel_capacity_kw",
                                     "annual_energy_kwh"] if c in affordable.columns]
                st.dataframe(affordable[show].head(15).reset_index(drop=True), use_container_width=True)
