"""Validation page — compare results with reference data."""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from streamlit_app.utils.session_state import get_state, set_state


def render():
    st.title("✅ Validation & Accuracy")
    st.caption("Validate analysis results against reference data")
    
    gdf = get_state("buildings_gdf")
    
    if gdf is None:
        st.warning("No analysis data available. Run Fresh Analysis first.")
        if st.button("Go to Fresh Analysis"):
            set_state("current_page", "Analysis")
            st.rerun()
        return
    
    tab1, tab2, tab3 = st.tabs([
        "📊 Statistical Validation",
        "🗺️ Spatial Validation",
        "📈 Accuracy Metrics"
    ])
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 1: Statistical Validation
    # ══════════════════════════════════════════════════════════════════════
    with tab1:
        st.subheader("Statistical Validation")
        
        st.markdown("""
Upload reference solar irradiance data to validate the analysis results.
Reference data should be a CSV file with columns: `latitude`, `longitude`, `irradiance_w_m2`
        """)
        
        uploaded = st.file_uploader("Upload Reference Data (CSV)", type=["csv"], key="ref_data")
        
        if uploaded:
            try:
                ref_df = pd.read_csv(uploaded)
                
                # Validate columns
                required_cols = ['latitude', 'longitude', 'irradiance_w_m2']
                if not all(col in ref_df.columns for col in required_cols):
                    st.error(f"CSV must contain columns: {', '.join(required_cols)}")
                    return
                
                st.success(f"✅ Loaded {len(ref_df)} reference points")
                
                # Show preview
                with st.expander("Preview Reference Data"):
                    st.dataframe(ref_df.head(10), use_container_width=True)
                
                # Run validation
                if st.button("Run Validation", type="primary"):
                    with st.spinner("Calculating validation metrics..."):
                        try:
                            from validation.metrics import StatisticalValidator
                            
                            # Extract computed values from buildings
                            if 'mean_irradiance_w_m2' not in gdf.columns:
                                st.error("Analysis data missing irradiance values")
                                return
                            
                            computed = gdf['mean_irradiance_w_m2'].values
                            reference = ref_df['irradiance_w_m2'].values
                            
                            # Ensure same length (match by location if needed)
                            min_len = min(len(computed), len(reference))
                            computed = computed[:min_len]
                            reference = reference[:min_len]
                            
                            # Calculate metrics
                            validator = StatisticalValidator(confidence_level=0.95)
                            metrics = validator.calculate_validation_metrics(computed, reference)
                            
                            # Store results
                            set_state("validation_metrics", metrics)
                            
                            st.success("✅ Validation complete!")
                            
                        except Exception as e:
                            st.error(f"Validation failed: {str(e)}")
                            import traceback
                            st.code(traceback.format_exc())
                            return
                
                # Display results
                metrics = get_state("validation_metrics")
                
                if metrics:
                    st.markdown("---")
                    st.subheader("Validation Results")
                    
                    # Key metrics
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Correlation", f"{metrics.correlation:.3f}",
                             delta=f"p={metrics.correlation_pvalue:.4f}")
                    c2.metric("RMSE", f"{metrics.rmse:.2f} W/m²")
                    c3.metric("MAE", f"{metrics.mae:.2f} W/m²")
                    c4.metric("R²", f"{metrics.r_squared:.3f}")
                    
                    # Detailed metrics
                    st.markdown("### Detailed Metrics")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**Error Metrics**")
                        st.markdown(f"- RMSE: {metrics.rmse:.2f} W/m² (95% CI: [{metrics.rmse_ci[0]:.2f}, {metrics.rmse_ci[1]:.2f}])")
                        st.markdown(f"- MAE: {metrics.mae:.2f} W/m² (95% CI: [{metrics.mae_ci[0]:.2f}, {metrics.mae_ci[1]:.2f}])")
                        st.markdown(f"- Bias: {metrics.bias:.2f} W/m² (95% CI: [{metrics.bias_ci[0]:.2f}, {metrics.bias_ci[1]:.2f}])")
                        st.markdown(f"- Normalized RMSE: {metrics.normalized_rmse:.2%}")
                        st.markdown(f"- Normalized Bias: {metrics.normalized_bias:.2%}")
                    
                    with col2:
                        st.markdown("**Correlation Metrics**")
                        st.markdown(f"- Pearson r: {metrics.correlation:.3f} (95% CI: [{metrics.correlation_ci[0]:.3f}, {metrics.correlation_ci[1]:.3f}])")
                        st.markdown(f"- p-value: {metrics.correlation_pvalue:.6f}")
                        st.markdown(f"- R²: {metrics.r_squared:.3f}")
                        st.markdown(f"- Slope: {metrics.slope:.3f}")
                        st.markdown(f"- Intercept: {metrics.intercept:.2f}")
                    
                    st.markdown(f"**Data Quality**: {metrics.n_samples} valid samples ({metrics.valid_data_fraction:.1%} of total)")
                    
                    # Scatter plot
                    st.markdown("### Computed vs Reference")
                    fig, ax = plt.subplots(figsize=(8, 6))
                    
                    ax.scatter(reference, computed, alpha=0.5, s=30, color='#3498db')
                    
                    # Add 1:1 line
                    min_val = min(reference.min(), computed.min())
                    max_val = max(reference.max(), computed.max())
                    ax.plot([min_val, max_val], [min_val, max_val], 'r--', label='1:1 line', linewidth=2)
                    
                    # Add regression line
                    x_line = np.array([min_val, max_val])
                    y_line = metrics.slope * x_line + metrics.intercept
                    ax.plot(x_line, y_line, 'g-', label=f'Fit (R²={metrics.r_squared:.3f})', linewidth=2)
                    
                    ax.set_xlabel('Reference Irradiance (W/m²)')
                    ax.set_ylabel('Computed Irradiance (W/m²)')
                    ax.set_title('Validation: Computed vs Reference')
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)
                    
            except Exception as e:
                st.error(f"Failed to load reference data: {str(e)}")
        else:
            st.info("Upload reference data to begin validation")
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 2: Spatial Validation
    # ══════════════════════════════════════════════════════════════════════
    with tab2:
        st.subheader("Spatial Validation")
        st.caption("Analyze spatial patterns in errors and accuracy")
        
        metrics = get_state("validation_metrics")
        
        if not metrics:
            st.info("Run statistical validation first")
        else:
            st.markdown("### Spatial Error Distribution")
            
            # Placeholder for spatial validation
            st.info("💡 Spatial validation requires georeferenced reference data")
            
            st.markdown("""
**Spatial validation features:**
- Error maps showing spatial distribution of differences
- Spatial autocorrelation analysis (Moran's I)
- Regional accuracy assessment
- Hot-spot analysis for systematic errors
            """)
    
    # ══════════════════════════════════════════════════════════════════════
    # TAB 3: Accuracy Metrics
    # ══════════════════════════════════════════════════════════════════════
    with tab3:
        st.subheader("Accuracy Metrics Summary")
        
        metrics = get_state("validation_metrics")
        
        if not metrics:
            st.info("Run statistical validation first")
        else:
            # Accuracy classification
            st.markdown("### Accuracy Assessment")
            
            # Classify accuracy based on metrics
            if metrics.correlation >= 0.9 and metrics.normalized_rmse <= 0.15:
                accuracy_class = "Excellent"
                accuracy_color = "🟢"
            elif metrics.correlation >= 0.7 and metrics.normalized_rmse <= 0.25:
                accuracy_class = "Good"
                accuracy_color = "🟡"
            elif metrics.correlation >= 0.5 and metrics.normalized_rmse <= 0.35:
                accuracy_class = "Fair"
                accuracy_color = "🟠"
            else:
                accuracy_class = "Poor"
                accuracy_color = "🔴"
            
            st.markdown(f"## {accuracy_color} Overall Accuracy: {accuracy_class}")
            
            # Detailed breakdown
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Correlation Assessment")
                if metrics.correlation >= 0.9:
                    st.success("✅ Excellent correlation (r ≥ 0.9)")
                elif metrics.correlation >= 0.7:
                    st.info("✅ Good correlation (r ≥ 0.7)")
                elif metrics.correlation >= 0.5:
                    st.warning("⚠️ Fair correlation (r ≥ 0.5)")
                else:
                    st.error("❌ Poor correlation (r < 0.5)")
                
                if metrics.correlation_pvalue < 0.05:
                    st.success("✅ Statistically significant (p < 0.05)")
                else:
                    st.warning("⚠️ Not statistically significant")
            
            with col2:
                st.markdown("### Error Assessment")
                if metrics.normalized_rmse <= 0.15:
                    st.success("✅ Low error (NRMSE ≤ 15%)")
                elif metrics.normalized_rmse <= 0.25:
                    st.info("✅ Moderate error (NRMSE ≤ 25%)")
                elif metrics.normalized_rmse <= 0.35:
                    st.warning("⚠️ High error (NRMSE ≤ 35%)")
                else:
                    st.error("❌ Very high error (NRMSE > 35%)")
                
                if abs(metrics.normalized_bias) <= 0.10:
                    st.success("✅ Low bias (|NBias| ≤ 10%)")
                else:
                    st.warning(f"⚠️ Significant bias ({metrics.normalized_bias:+.1%})")
            
            # Recommendations
            st.markdown("---")
            st.markdown("### Recommendations")
            
            if accuracy_class in ["Excellent", "Good"]:
                st.success("""
✅ **Analysis quality is acceptable for decision-making**
- Results can be used for solar installation planning
- Confidence intervals indicate reliable estimates
                """)
            elif accuracy_class == "Fair":
                st.warning("""
⚠️ **Analysis quality is moderate**
- Results should be used with caution
- Consider collecting more reference data
- Check for systematic errors in specific regions
                """)
            else:
                st.error("""
❌ **Analysis quality needs improvement**
- Results may not be reliable for decision-making
- Review input data quality and processing parameters
- Consider alternative data sources or methods
                """)
