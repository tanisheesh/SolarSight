"""Solar Sight — Main Streamlit App."""
from datetime import datetime
import streamlit as st

st.set_page_config(
    page_title="Solar Sight",
    page_icon="☀️",
    layout="wide",
)

from streamlit_app.utils.session_state import init_session_state, get_state, set_state


def render_sidebar():
    with st.sidebar:
        st.title("☀️ Solar Sight")
        st.markdown("---")

        pages = [
            "Home",
            "Analysis",
            "Visualization",
            "Building Explorer",
            "Export",
            "Analysis Tools",
            "Advanced Analysis",
            "Validation",
            "Comprehensive Output",
        ]
        current = get_state("current_page", "Home")
        if current not in pages:
            current = "Home"

        selected = st.radio("Navigation", pages, index=pages.index(current), key="_nav_radio")
        if selected != get_state("current_page"):
            set_state("current_page", selected)

        st.markdown("---")
        if st.button("🗑️ Clear All Data", key="_clear_all"):
            from streamlit_app.utils.session_state import clear_session_cache
            clear_session_cache()
            st.cache_data.clear()
            st.rerun()


def render_home():
    st.title("☀️ Solar Sight")
    st.markdown("AI-powered solar potential analysis using satellite data and machine learning")
    st.markdown("---")

    # Quick Start Cards
    st.subheader("🚀 Quick Start - Choose Your Analysis Type")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 20px; border-radius: 10px; color: white; height: 250px;'>
            <h3 style='color: white; margin-top: 0;'>🏢 Building Analysis</h3>
            <p style='font-size: 14px; line-height: 1.6;'>
                <b>Best for:</b> Urban areas, rooftop solar<br>
                <b>Resolution:</b> 10m (Sentinel-2)<br>
                <b>Output:</b> Building-by-building rankings<br><br>
                Analyze individual buildings, rank by suitability, 
                get installation priorities.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🏢 Start Building Analysis", key="start_building", use_container_width=True, type="primary"):
            set_state("current_page", "Analysis")
            set_state("analysis_tab", "building")
            st.rerun()
    
    with col2:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); 
                    padding: 20px; border-radius: 10px; color: white; height: 250px;'>
            <h3 style='color: white; margin-top: 0;'>🌾 Field Analysis</h3>
            <p style='font-size: 14px; line-height: 1.6;'>
                <b>Best for:</b> Open land, solar farms<br>
                <b>Resolution:</b> 10m-1km<br>
                <b>Output:</b> Area-wide suitability maps<br><br>
                Analyze large open areas, identify best zones, 
                calculate total capacity.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🌾 Start Field Analysis", key="start_field", use_container_width=True, type="primary"):
            set_state("current_page", "Analysis")
            set_state("analysis_tab", "field")
            st.rerun()
    
    with col3:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); 
                    padding: 20px; border-radius: 10px; color: white; height: 250px;'>
            <h3 style='color: white; margin-top: 0;'>📂 Load Results</h3>
            <p style='font-size: 14px; line-height: 1.6;'>
                <b>Best for:</b> Previous analysis<br>
                <b>Format:</b> GeoJSON, CSV<br>
                <b>Output:</b> Instant visualization<br><br>
                Already ran analysis? Upload your results 
                and explore instantly.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📂 Load Previous Results", key="load_results", use_container_width=True, type="primary"):
            set_state("current_page", "Analysis")
            set_state("analysis_tab", "load")
            st.rerun()

    st.markdown("---")

    # Current Status
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📊 Current Analysis Status")
        buildings = get_state("buildings_gdf")
        results = get_state("ranked_buildings")
        bounds = get_state("analysis_bounds")

        if buildings is not None:
            st.success(f"✅ {len(buildings)} buildings/areas loaded")
            if bounds:
                st.caption(
                    f"Area: lat [{bounds[0]:.4f}, {bounds[1]:.4f}], "
                    f"lon [{bounds[2]:.4f}, {bounds[3]:.4f}]"
                )
            
            if results:
                total_energy = sum(b.get("annual_energy_kwh", 0) for b in results)
                total_capacity = sum(b.get("panel_capacity_kw", 0) for b in results)
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Energy Potential", f"{total_energy:,.0f} kWh/yr")
                c2.metric("Total Capacity", f"{total_capacity:.1f} kW")
                c3.metric("Items Analyzed", len(buildings))
            
            st.info("→ Go to **Visualization** or **Building Explorer** to explore results")
        else:
            st.info("No data loaded yet. Choose an analysis type above to get started!")
    
    with col2:
        st.subheader("📚 Quick Links")
        st.markdown("""
        - [Visualization](#) - View maps
        - [Building Explorer](#) - Search buildings
        - [Export](#) - Download results
        - [Analysis Tools](#) - Advanced tools
        - [Validation](#) - Check accuracy
        """)

    # Page footer
    year = datetime.now().year
    st.markdown("---")
    st.markdown(
        f"<div style='text-align:center;color:#888;font-size:13px;padding:8px 0;'>"
        f"© {year} | Made with ❤️ by Tanish Poddar & Palak Maurya"
        f"</div>",
        unsafe_allow_html=True,
    )


def main():
    init_session_state()
    render_sidebar()

    page = get_state("current_page", "Home")

    if page == "Home":
        render_home()
    elif page == "Analysis":
        from streamlit_app._pages.analysis import render
        render()
    elif page == "Visualization":
        from streamlit_app._pages.visualization import render
        render()
    elif page == "Building Explorer":
        from streamlit_app._pages.building_explorer import render
        render()
    elif page == "Export":
        from streamlit_app._pages.export import render
        render()
    elif page == "Analysis Tools":
        from streamlit_app._pages.analysis_tools import render
        render()
    elif page == "Advanced Analysis":
        from streamlit_app._pages.advanced_analysis import render
        render()
    elif page == "Validation":
        from streamlit_app._pages.validation import render
        render()
    elif page == "Comprehensive Output":
        from streamlit_app._pages.comprehensive_output import render
        render()


if __name__ == "__main__":
    main()
