import streamlit as st
import pandas as pd
import numpy as np
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from optimize_weights import run_weight_optimization_analysis
from weight_manager import weight_manager

st.set_page_config(
    page_title="Weight Optimization",
    page_icon="⚖️",
    layout="wide"
)

st.title("⚖️ Power Score Weight Optimization")
st.markdown("*Data-driven optimization of Hamilton's 7 Powers Framework weights*")

# Controls
col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("""
    This analysis uses machine learning and statistical methods to optimize the weights 
    in Hamilton's 7 Powers Framework based on actual stock performance data stored in our database.
    """)

with col2:
    # Show current weight status
    current_info = weight_manager.get_current_weights_info()
    if current_info['is_optimized']:
        st.success(f"✅ {current_info['source']}")
    else:
        st.info(f"ℹ️ {current_info['source']}")
    
    run_optimization = st.button("🚀 Optimize Weights", type="primary")

if run_optimization:
    with st.spinner("Analyzing stored data and optimizing weights..."):
        
        try:
            result = run_weight_optimization_analysis()
            
            if result[1]:  # Error message
                st.error(f"❌ {result[1]}")
                st.info("Run more stock analyses to build a larger dataset for optimization.")
            else:
                analysis_data = result[0]
                df = analysis_data['data']
                results = analysis_data['results']
                visualizations = analysis_data['visualizations']
                recommendations = analysis_data['recommendations']
                
                st.success(f"✅ Weight optimization completed using {len(df)} stock analyses!")
                
                # Key Findings
                st.markdown("## 🎯 Optimization Results")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "Current Correlation", 
                        f"{recommendations['current_correlation']:.3f}"
                    )
                
                with col2:
                    st.metric(
                        "Optimized Correlation", 
                        f"{recommendations['best_correlation']:.3f}",
                        delta=f"{recommendations['improvement']:+.3f}"
                    )
                
                with col3:
                    st.metric(
                        "Improvement", 
                        f"{recommendations['improvement_percentage']:+.1f}%"
                    )
                
                with col4:
                    st.metric(
                        "Best Method", 
                        recommendations['method_name'].split()[0]
                    )
                
                # Performance interpretation
                improvement = recommendations['improvement']
                if improvement > 0.1:
                    st.success(f"🟢 **Significant improvement found**: The optimized weights show {improvement:.3f} better correlation with returns.")
                elif improvement > 0.05:
                    st.info(f"🟡 **Moderate improvement**: The optimized weights show {improvement:.3f} better correlation with returns.")
                elif improvement > 0:
                    st.info(f"🟡 **Slight improvement**: The optimized weights show {improvement:.3f} better correlation with returns.")
                else:
                    st.warning("🟠 **No improvement found**: Current weights appear optimal for this dataset.")
                
                # Weight comparison
                st.markdown("## ⚖️ Weight Comparison")
                
                # Current vs Optimized weights table
                current_weights = results['current']['weights']
                optimal_weights = recommendations['recommended_weights']
                
                weight_comparison = []
                power_names = {
                    'scale': 'Scale Economies',
                    'network': 'Network Economies',
                    'counter': 'Counter-Positioning',
                    'switching': 'Switching Costs',
                    'brand': 'Branding',
                    'corner': 'Cornered Resource',
                    'process': 'Process Power'
                }
                
                for key in current_weights.keys():
                    current_val = current_weights[key]
                    optimal_val = optimal_weights[key]
                    change = optimal_val - current_val
                    
                    weight_comparison.append({
                        'Power Dimension': power_names[key],
                        'Current Weight': f"{current_val:.1%}",
                        'Optimized Weight': f"{optimal_val:.1%}",
                        'Change': f"{change:+.1%}",
                        'Direction': '🔺' if change > 0.02 else '🔻' if change < -0.02 else '➡️'
                    })
                
                weight_df = pd.DataFrame(weight_comparison)
                st.dataframe(weight_df, use_container_width=True, hide_index=True)
                
                # Key insights
                st.markdown("## 💡 Key Insights")
                
                # Find biggest changes
                changes = {k: optimal_weights[k] - current_weights[k] for k in current_weights.keys()}
                biggest_increase = max(changes, key=changes.get)
                biggest_decrease = min(changes, key=changes.get)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### 📈 Increased Weights")
                    for key, change in sorted(changes.items(), key=lambda x: x[1], reverse=True)[:3]:
                        if change > 0.01:
                            st.write(f"**{power_names[key]}**: +{change:.1%}")
                    
                with col2:
                    st.markdown("### 📉 Decreased Weights")
                    for key, change in sorted(changes.items(), key=lambda x: x[1])[:3]:
                        if change < -0.01:
                            st.write(f"**{power_names[key]}**: {change:.1%}")
                
                # Individual correlations (if available)
                if 'correlation_based' in results and 'individual_correlations' in results['correlation_based']:
                    st.markdown("### 🔍 Individual Power Correlations")
                    
                    correlations = results['correlation_based']['individual_correlations']
                    corr_data = []
                    
                    for power, corr in correlations.items():
                        readable_name = power.replace('_', ' ').title()
                        corr_data.append({
                            'Power Dimension': readable_name,
                            'Correlation with Returns': f"{corr:.3f}",
                            'Strength': 'Strong' if abs(corr) > 0.3 else 'Moderate' if abs(corr) > 0.15 else 'Weak'
                        })
                    
                    corr_df = pd.DataFrame(corr_data)
                    st.dataframe(corr_df, use_container_width=True, hide_index=True)
                
                # Visualizations
                st.markdown("## 📊 Optimization Visualizations")
                
                # Weight comparison chart
                st.subheader("Weight Distribution Comparison")
                st.plotly_chart(visualizations['weight_comparison'], use_container_width=True)
                
                # Correlation performance
                st.subheader("Correlation Performance by Method")
                st.plotly_chart(visualizations['correlation_comparison'], use_container_width=True)
                
                # Score comparison
                st.subheader("Original vs Optimized Power Scores")
                st.plotly_chart(visualizations['score_comparison'], use_container_width=True)
                
                # Implementation section
                st.markdown("## 🛠️ Implementation")
                
                st.markdown("### Recommended Optimized Weights")
                
                # Code block with new weights
                weight_code = "# Optimized Power Score Weights\nweights = {\n"
                for key, value in optimal_weights.items():
                    weight_code += f"    '{key}': {value:.3f},\n"
                weight_code += "}"
                
                st.code(weight_code, language="python")
                
                # Implementation options
                st.markdown("### Implementation Options")
                
                option = st.radio(
                    "Choose implementation approach:",
                    [
                        "Keep current weights (no change)",
                        "Apply optimized weights to new analyses",
                        "Create hybrid weights (blend current + optimized)"
                    ]
                )
                
                if option == "Apply optimized weights to new analyses":
                    st.info("💡 The optimized weights will be used for all future power score calculations.")
                    
                    # Show current status
                    current_info = weight_manager.get_current_weights_info()
                    if current_info['is_optimized']:
                        st.warning("⚠️ Optimized weights are already active!")
                        
                        if st.button("🔄 Reset to Original Weights"):
                            if weight_manager.reset_to_defaults():
                                st.success("✅ Reset to original Hamilton framework weights!")
                                st.rerun()
                            else:
                                st.error("❌ Failed to reset weights")
                    else:
                        if st.button("✅ Apply Optimized Weights"):
                            try:
                                success = weight_manager.apply_optimized_weights(optimal_weights)
                                if success:
                                    st.success("🎉 Optimized weights have been applied! All future analyses will use the new weights.")
                                    st.balloons()
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to save optimized weights")
                            except Exception as e:
                                st.error(f"❌ Failed to apply weights: {e}")
                
                elif option == "Create hybrid weights (blend current + optimized)":
                    blend_ratio = st.slider("Optimization blend ratio", 0.0, 1.0, 0.5, 0.1)
                    
                    hybrid_weights = {}
                    for key in current_weights.keys():
                        hybrid_weights[key] = (1 - blend_ratio) * current_weights[key] + blend_ratio * optimal_weights[key]
                    
                    st.markdown("**Hybrid Weights:**")
                    hybrid_code = "# Hybrid Power Score Weights\nweights = {\n"
                    for key, value in hybrid_weights.items():
                        hybrid_code += f"    '{key}': {value:.3f},\n"
                    hybrid_code += "}"
                    
                    st.code(hybrid_code, language="python")
                
                # Statistical details
                with st.expander("📊 Statistical Details"):
                    st.markdown("### Optimization Methods Tested")
                    
                    for method_key, method_data in results.items():
                        st.markdown(f"**{method_data['method']}**")
                        st.write(f"- Correlation: {method_data['correlation']:.3f}")
                        
                        if 'metrics' in method_data:
                            metrics = method_data['metrics']
                            if 'train_r2' in metrics:
                                st.write(f"- Training R²: {metrics['train_r2']:.3f}")
                                st.write(f"- Test R²: {metrics['test_r2']:.3f}")
                            elif 'cross_val_score' in metrics:
                                st.write(f"- Cross-validation Score: {metrics['cross_val_score']:.3f}")
                
        except Exception as e:
            st.error(f"❌ Optimization failed: {str(e)}")
            st.info("This might be due to insufficient data or missing dependencies. Try running more stock analyses first.")

else:
    # Default state
    st.markdown("""
    ## Welcome to Weight Optimization
    
    This advanced feature analyzes your stored stock analysis data to optimize the weights 
    in Hamilton's 7 Powers Framework for better predictive performance.
    
    ### How it works:
    
    **📊 Data Analysis:**
    - Extracts all stored power score analyses from the database
    - Calculates individual correlations between each power dimension and stock returns
    - Identifies which powers are most predictive of performance
    
    **🤖 Machine Learning Optimization:**
    - **Correlation-Based Weighting**: Uses individual correlations as optimal weights
    - **Linear Regression**: Finds optimal linear combination of powers
    - **Ridge Regression**: Applies regularization for more stable weights
    
    **📈 Performance Comparison:**
    - Compares optimized weights against original Hamilton framework
    - Measures improvement in correlation with stock returns
    - Provides statistical significance testing
    
    ### Requirements:
    
    - **Minimum 20 stock analyses** in database for reliable optimization
    - **Return data** must be available for analyzed stocks
    - **Complete power scores** for all 7 dimensions
    
    ### Expected Benefits:
    
    **🎯 Better Predictions:**
    - Improved correlation between Power Scores and actual returns
    - More accurate identification of high-performing stocks
    
    **📊 Data-Driven Insights:**
    - Understand which powers matter most in your market/timeframe
    - Adapt the framework to current market conditions
    
    **⚖️ Balanced Approach:**
    - Option to blend optimized weights with original framework
    - Maintain theoretical foundation while improving empirical performance
    
    **Click "Optimize Weights" to begin the analysis using your stored data.**
    
    *Note: Optimization requires sufficient historical analysis data to produce reliable results.*
    """)

# Footer
st.markdown("---")
st.markdown("*Optimization based on machine learning analysis of stored power score data*")