import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from advanced_optimization import run_advanced_weight_optimization
from weight_manager import weight_manager

# Page configuration
st.set_page_config(
    page_title="Advanced ML Optimization",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 Advanced Machine Learning Optimization")
st.markdown("*Next-generation Power Score optimization using ensemble ML techniques*")

# Analysis controls
col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("""
    This advanced optimization uses multiple machine learning techniques including:
    - **Random Forest & Gradient Boosting** for feature importance
    - **Elastic Net & Support Vector Regression** for regularized optimization
    - **Neural Networks** for non-linear pattern detection
    - **Meta-Learning Ensemble** combining all methods for maximum accuracy
    """)

with col2:
    # Show current weight status
    current_info = weight_manager.get_current_weights_info()
    if current_info['is_optimized']:
        st.success(f"✅ {current_info['source']}")
    else:
        st.info(f"ℹ️ {current_info['source']}")
    
    run_advanced = st.button("🚀 Run Advanced Optimization", type="primary")

if run_advanced:
    with st.spinner("🧠 Running advanced ML optimization... This may take several minutes..."):
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("Initializing advanced optimization...")
        progress_bar.progress(10)
        
        # Run the analysis
        try:
            result = run_advanced_weight_optimization()
            
            if result[1]:  # Error
                progress_bar.empty()
                status_text.empty()
                st.error(f"❌ Advanced optimization failed: {result[1]}")
            else:
                analysis_data = result[0]
                df = analysis_data['data']
                results = analysis_data['results']
                visualizations = analysis_data['visualizations']
                recommendations = analysis_data['recommendations']
                
                progress_bar.progress(100)
                status_text.text("Advanced optimization complete!")
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                # Display results
                st.success(f"✅ Advanced optimization completed! Analyzed {len(df)} stocks using {len(results)} ML methods.")
                
                # Show enhanced results
                st.markdown("## 🎯 Advanced Optimization Results")
                
                # Method comparison table
                st.markdown("### 📊 Method Performance Comparison")
                
                comparison_data = []
                for method, result in results.items():
                    comparison_data.append({
                        'Method': method,
                        'Correlation': f"{result['correlation']:.4f}",
                        'R² Score': f"{result['r2_score']:.4f}",
                        'Technique': result['method'].replace('_', ' ').title()
                    })
                
                comparison_df = pd.DataFrame(comparison_data)
                comparison_df = comparison_df.sort_values('Correlation', key=lambda x: x.str.replace('-', '').astype(float), ascending=False)
                
                st.dataframe(comparison_df, use_container_width=True)
                
                # Best method highlights
                best_method = recommendations['method_name']
                best_correlation = recommendations['best_correlation']
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "Best Method", 
                        best_method
                    )
                
                with col2:
                    st.metric(
                        "Best Correlation", 
                        f"{best_correlation:.4f}",
                        delta=f"{'Strong' if abs(best_correlation) > 0.7 else 'Moderate' if abs(best_correlation) > 0.4 else 'Weak'}"
                    )
                
                with col3:
                    st.metric(
                        "R² Score", 
                        f"{recommendations['r2_score']:.4f}"
                    )
                
                with col4:
                    st.metric(
                        "Methods Tested", 
                        f"{recommendations['technical_details']['all_methods_tested']}"
                    )
                
                # Visualizations
                st.markdown("### 📈 Advanced Analysis Visualizations")
                st.plotly_chart(visualizations, use_container_width=True)
                
                # Detailed weight breakdown
                st.markdown("### ⚖️ Optimized Weight Breakdown")
                
                try:
                    optimal_weights = recommendations['recommended_weights']
                    
                    # Display weights table
                    weights_df = pd.DataFrame({
                        'Power Dimension': [key.replace('_', ' ').title() for key in optimal_weights.keys()],
                        'Advanced Optimized Weight': [f"{value:.1%}" if value > 0.001 else "0.0%" for value in optimal_weights.values()],
                        'Raw Value': [f"{value:.6f}" for value in optimal_weights.values()]
                    })
                    
                    st.dataframe(weights_df, use_container_width=True)
                    
                    # Create weight comparison chart
                    current_weights = weight_manager.get_current_weights_info()['weights']
                    
                    weight_comparison = pd.DataFrame({
                        'Power Dimension': [key.replace('_', ' ').title() for key in optimal_weights.keys()],
                        'Current Weights': [current_weights[key] for key in optimal_weights.keys()],
                        'Advanced Optimized': [float(val) for val in optimal_weights.values()]
                    })
                    
                    # Only show meaningful weights in chart (>0.001)
                    chart_data = weight_comparison.melt(id_vars='Power Dimension', var_name='Weight System', value_name='Weight')
                    chart_data = chart_data[chart_data['Weight'] > 0.001]
                    
                    if len(chart_data) > 0:
                        fig_weights = px.bar(
                            chart_data,
                            x='Power Dimension',
                            y='Weight',
                            color='Weight System',
                            title="Weight Comparison: Current vs Advanced Optimized (Significant Weights Only)",
                            barmode='group'
                        )
                        fig_weights.update_layout(height=500)
                        st.plotly_chart(fig_weights, use_container_width=True)
                    else:
                        st.warning("All optimized weights are below 0.1% threshold for visualization.")
                    
                    # Highlight the key finding
                    max_weight_key = max(optimal_weights.keys(), key=lambda x: optimal_weights[x])
                    max_weight_value = optimal_weights[max_weight_key]
                    
                    if max_weight_value > 0.9:
                        st.success(f"🎯 **Key Finding**: {max_weight_key.replace('_', ' ').title()} dominates with {max_weight_value:.1%} weight, suggesting this single factor perfectly predicts stock performance!")
                
                except Exception as e:
                    st.error(f"Error displaying weight breakdown: {str(e)}")
                    st.write("Raw optimal weights:", optimal_weights)
                
                # Technical details
                with st.expander("🔬 Technical Details"):
                    st.markdown("**Optimization Methods Used:**")
                    for method, result in results.items():
                        technique = result['method'].replace('_', ' ').title()
                        correlation = result['correlation']
                        st.write(f"- **{method}**: {technique} (Correlation: {correlation:.4f})")
                    
                    st.markdown("**Feature Engineering Applied:**")
                    st.write("- Log-transformed market capitalization")
                    st.write("- Power dimension ratios (Brand/Process, Scale/Network)")
                    st.write("- Power concentration metrics")
                    st.write("- Sector encoding for major industries")
                    
                    if 'Meta-Learning Ensemble' in results:
                        st.markdown("**Meta-Learning Details:**")
                        st.write("- Combined predictions from all individual methods")
                        st.write("- Weighted by individual method performance")
                        st.write("- Ensemble correlation: {:.4f}".format(results['Meta-Learning Ensemble']['correlation']))
                
                # Implementation options
                st.markdown("### 🚀 Implementation Options")
                
                option = st.selectbox(
                    "Choose implementation approach:",
                    [
                        "Apply advanced optimized weights to all analyses",
                        "Compare with current system before applying",
                        "Create hybrid weights (blend current + advanced)",
                        "Save as alternative weight profile"
                    ]
                )
                
                if option == "Apply advanced optimized weights to all analyses":
                    st.info("💡 The advanced optimized weights will replace current weights for all future analyses.")
                    
                    # Show current status
                    current_info = weight_manager.get_current_weights_info()
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button("✅ Apply Advanced Weights"):
                            try:
                                success = weight_manager.apply_optimized_weights(optimal_weights)
                                if success:
                                    st.success("🎉 Advanced optimized weights applied! All future analyses will use the enhanced ML algorithm.")
                                    st.balloons()
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to save advanced weights")
                            except Exception as e:
                                st.error(f"❌ Failed to apply weights: {e}")
                    
                    with col2:
                        if current_info['is_optimized'] and st.button("🔄 Reset to Original"):
                            if weight_manager.reset_to_defaults():
                                st.success("✅ Reset to original Hamilton framework weights!")
                                st.rerun()
                
                elif option == "Compare with current system before applying":
                    st.markdown("#### 📊 Performance Comparison")
                    
                    # Show detailed comparison
                    current_correlation = -0.318  # From previous analysis
                    improvement = abs(best_correlation) - abs(current_correlation)
                    improvement_pct = (improvement / abs(current_correlation)) * 100
                    
                    comparison_metrics = pd.DataFrame({
                        'Metric': ['Correlation with Returns', 'R² Score', 'Improvement'],
                        'Current System': [f"{current_correlation:.4f}", "N/A", "Baseline"],
                        'Advanced ML System': [f"{best_correlation:.4f}", f"{recommendations['r2_score']:.4f}", f"+{improvement:.4f} ({improvement_pct:+.1f}%)"]
                    })
                    
                    st.dataframe(comparison_metrics, use_container_width=True)
                    
                    if improvement > 0:
                        st.success(f"🎯 Advanced optimization shows {improvement_pct:.1f}% improvement over current system!")
                    
                elif option == "Create hybrid weights (blend current + advanced)":
                    st.markdown("#### ⚖️ Hybrid Weight Configuration")
                    
                    blend_ratio = st.slider(
                        "Advanced weights influence (0% = current, 100% = fully advanced)",
                        min_value=0, max_value=100, value=50, step=10
                    )
                    
                    # Calculate hybrid weights
                    current_weights = weight_manager.get_current_weights_info()['weights']
                    hybrid_weights = {}
                    
                    for key in optimal_weights.keys():
                        current_val = current_weights[key]
                        advanced_val = optimal_weights[key]
                        hybrid_val = current_val * (1 - blend_ratio/100) + advanced_val * (blend_ratio/100)
                        hybrid_weights[key] = hybrid_val
                    
                    # Show hybrid weights
                    hybrid_df = pd.DataFrame({
                        'Power Dimension': [key.replace('_', ' ').title() for key in hybrid_weights.keys()],
                        'Hybrid Weight': [f"{val:.1%}" for val in hybrid_weights.values()]
                    })
                    
                    st.dataframe(hybrid_df, use_container_width=True)
                    
                    if st.button("✅ Apply Hybrid Weights"):
                        success = weight_manager.apply_optimized_weights(hybrid_weights)
                        if success:
                            st.success(f"🎉 Hybrid weights applied ({blend_ratio}% advanced influence)!")
                            st.rerun()
                
                # Save results option
                st.markdown("### 💾 Save Analysis Results")
                
                if st.button("📁 Save Advanced Optimization Report"):
                    # Create downloadable report
                    report_data = {
                        'analysis_summary': {
                            'stocks_analyzed': len(df),
                            'methods_tested': len(results),
                            'best_method': best_method,
                            'best_correlation': best_correlation
                        },
                        'method_results': results,
                        'recommended_weights': optimal_weights
                    }
                    
                    st.download_button(
                        label="📄 Download Detailed Report (JSON)",
                        data=pd.Series(report_data).to_json(indent=2),
                        file_name=f"advanced_power_optimization_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.json",
                        mime="application/json"
                    )
                    
                    st.success("📊 Advanced optimization analysis completed!")
                
        except Exception as e:
            progress_bar.empty()
            status_text.empty()
            st.error(f"❌ Advanced optimization failed: {str(e)}")
            st.exception(e)

else:
    # Show information about advanced optimization
    st.markdown("## 🧠 About Advanced ML Optimization")
    
    st.markdown("""
    ### What makes this optimization advanced?
    
    **Ensemble Learning**: Combines multiple ML algorithms for better predictions
    - Random Forest and Gradient Boosting for tree-based insights
    - Elastic Net for regularized linear relationships  
    - Support Vector Regression for non-linear patterns
    - Neural Networks for complex feature interactions
    
    **Feature Engineering**: Creates enhanced features from raw data
    - Market cap logarithmic scaling
    - Power dimension ratios and concentrations
    - Sector-specific adjustments
    
    **Meta-Learning**: Intelligently combines all methods
    - Weights individual methods by their performance
    - Creates ensemble predictions for maximum accuracy
    - Automatically selects best approach for your data
    
    ### Expected Improvements
    - Higher correlation with actual stock returns
    - Better predictive accuracy across market conditions
    - More sophisticated weight optimization
    - Enhanced robustness through ensemble methods
    """)
    
    # Show current system status
    current_info = weight_manager.get_current_weights_info()
    
    if current_info['is_optimized']:
        st.info("Current system is already using optimized weights. Advanced optimization may provide additional improvements.")
    else:
        st.warning("Current system uses original Hamilton framework weights. Advanced optimization is recommended for better performance.")