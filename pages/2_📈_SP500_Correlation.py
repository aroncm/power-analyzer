import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sp500_analysis import run_sp500_correlation_analysis
from weight_manager import weight_manager

st.set_page_config(
    page_title="S&P 500 Correlation Analysis",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Power Score vs S&P 500 Correlation Analysis")
st.markdown("*Comprehensive analysis of Power Scores against S&P 500 performance*")

# Analysis controls
col1, col2 = st.columns([3, 1])

with col1:
    st.markdown("""
    This analysis examines the relationship between Hamilton's 7 Powers Framework scores 
    and stock performance relative to the S&P 500 index over a 3-year period.
    
    **🔥 Enhanced with ALL 500+ S&P 500 companies** - Complete comprehensive analysis!
    """)

with col2:
    # Show current weight status
    current_info = weight_manager.get_current_weights_info()
    if current_info['is_optimized']:
        st.success(f"✅ Using {current_info['source']} weights")
    else:
        st.info(f"ℹ️ Using {current_info['source']} weights")
    
    run_analysis = st.button("🚀 Run Complete S&P 500 Analysis (All 500+ Companies)", type="primary")
    
    st.info("⚡ This analysis will process all 500+ S&P 500 companies using advanced ML optimization weights for maximum statistical significance.")

if run_analysis:
    with st.spinner("Running comprehensive S&P 500 correlation analysis..."):
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("Initializing analysis...")
        progress_bar.progress(10)
        
        # Run the analysis with full S&P 500 (all 500+ companies)
        try:
            result = run_sp500_correlation_analysis(sample_mode='full')
            
            if result and len(result) == 3:
                df, sp500_info, visualizations = result
                
                progress_bar.progress(100)
                status_text.text("Analysis complete!")
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                # Display results
                weight_status = "optimized weights" if current_info['is_optimized'] else "original Hamilton weights"
                st.success(f"✅ Analysis completed successfully! Analyzed {len(df)} S&P 500 stocks using {weight_status}.")
                
                # Weight system notification
                if current_info['is_optimized']:
                    st.info("📊 This analysis uses the machine learning-optimized weights that emphasize Branding (72.1%) and Process Power (20.0%) for improved predictive accuracy.")
                
                # Key metrics
                st.markdown("## 📊 Key Findings")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "S&P 500 3Y Return", 
                        f"{sp500_info['sp500_return']:.1f}%"
                    )
                
                with col2:
                    corr = sp500_info['power_return_correlation']
                    st.metric(
                        "Power-Return Correlation", 
                        f"{corr:.3f}",
                        delta=f"{'Strong' if abs(corr) > 0.5 else 'Moderate' if abs(corr) > 0.3 else 'Weak'}"
                    )
                
                with col3:
                    excess_corr = sp500_info['power_excess_correlation']
                    st.metric(
                        "Power-Excess Correlation", 
                        f"{excess_corr:.3f}",
                        delta=f"{'Strong' if abs(excess_corr) > 0.5 else 'Moderate' if abs(excess_corr) > 0.3 else 'Weak'}"
                    )
                
                with col4:
                    outperformers = len(df[df['SP500_Excess_Return'] > 0])
                    st.metric(
                        "Outperformed S&P 500", 
                        f"{outperformers}/{len(df)}",
                        delta=f"{outperformers/len(df)*100:.0f}%"
                    )
                
                # Interpretation
                st.markdown("## 🎯 Analysis Interpretation")
                
                power_return_corr = sp500_info['power_return_correlation']
                power_excess_corr = sp500_info['power_excess_correlation']
                
                if power_return_corr > 0.3:
                    st.success(f"🟢 **Positive correlation found** ({power_return_corr:.3f}): Higher Power Scores tend to deliver better absolute returns.")
                elif power_return_corr < -0.3:
                    st.error(f"🔴 **Negative correlation found** ({power_return_corr:.3f}): Higher Power Scores are associated with lower returns.")
                else:
                    st.info(f"🟡 **Weak correlation** ({power_return_corr:.3f}): Power Scores show limited predictive power for absolute returns.")
                
                if power_excess_corr > 0.3:
                    st.success(f"🟢 **Strong alpha generation**: Power Scores are effective at identifying stocks that outperform the S&P 500 ({power_excess_corr:.3f}).")
                elif power_excess_corr < -0.3:
                    st.warning(f"🟠 **Contrarian signal**: Higher Power Scores may indicate overvaluation relative to market ({power_excess_corr:.3f}).")
                else:
                    st.info(f"🟡 **Limited alpha**: Power Scores provide modest edge in beating the market ({power_excess_corr:.3f}).")
                
                # Visualizations
                st.markdown("## 📈 Correlation Visualizations")
                
                # Total returns chart
                st.subheader("Power Score vs Total Returns")
                st.plotly_chart(visualizations['total_returns'], use_container_width=True)
                
                # Excess returns chart
                st.subheader("Power Score vs Excess Returns (vs S&P 500)")
                st.plotly_chart(visualizations['excess_returns'], use_container_width=True)
                
                # Two column layout for remaining charts
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Power Score Distribution")
                    st.plotly_chart(visualizations['distribution'], use_container_width=True)
                
                with col2:
                    st.subheader("Sector Analysis")
                    st.plotly_chart(visualizations['sector_analysis'], use_container_width=True)
                
                # Detailed results table
                st.markdown("## 📋 Detailed Results")
                
                # Sort by excess return
                display_df = df.sort_values('SP500_Excess_Return', ascending=False).copy()
                
                # Format for display
                display_columns = [
                    'Ticker', 'Power_Score', 'Power_Bucket', 'Three_Year_Return', 
                    'SP500_Excess_Return', 'Sector', 'Rationale'
                ]
                
                display_df = display_df[display_columns].round(2)
                
                st.dataframe(
                    display_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Power_Score": st.column_config.NumberColumn("Power Score", format="%.1f"),
                        "Three_Year_Return": st.column_config.NumberColumn("3Y Return (%)", format="%.1f"),
                        "SP500_Excess_Return": st.column_config.NumberColumn("Excess Return (%)", format="%.1f"),
                        "Rationale": st.column_config.TextColumn("Key Powers", width="large")
                    }
                )
                
                # Statistical summary
                st.markdown("## 📊 Statistical Summary")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### Power Score Statistics")
                    st.write(f"**Average Power Score:** {df['Power_Score'].mean():.1f}")
                    st.write(f"**Median Power Score:** {df['Power_Score'].median():.1f}")
                    st.write(f"**Standard Deviation:** {df['Power_Score'].std():.1f}")
                    
                    power_buckets = df['Power_Bucket'].value_counts()
                    st.write("**Power Score Distribution:**")
                    for bucket, count in power_buckets.items():
                        st.write(f"- {bucket}: {count} stocks ({count/len(df)*100:.0f}%)")
                
                with col2:
                    st.markdown("### Return Statistics")
                    st.write(f"**Average Return:** {df['Three_Year_Return'].mean():.1f}%")
                    st.write(f"**Average Excess Return:** {df['SP500_Excess_Return'].mean():.1f}%")
                    st.write(f"**Best Performer:** {df.loc[df['Three_Year_Return'].idxmax(), 'Ticker']} ({df['Three_Year_Return'].max():.1f}%)")
                    st.write(f"**Worst Performer:** {df.loc[df['Three_Year_Return'].idxmin(), 'Ticker']} ({df['Three_Year_Return'].min():.1f}%)")
                    
                    outperformers = df[df['SP500_Excess_Return'] > 0]
                    if len(outperformers) > 0:
                        st.write(f"**Average Outperformer Power Score:** {outperformers['Power_Score'].mean():.1f}")
                    
                    underperformers = df[df['SP500_Excess_Return'] <= 0]
                    if len(underperformers) > 0:
                        st.write(f"**Average Underperformer Power Score:** {underperformers['Power_Score'].mean():.1f}")
                
            else:
                st.error("❌ Analysis failed. Please try again or check your data connections.")
                
        except Exception as e:
            progress_bar.empty()
            status_text.empty()
            st.error(f"❌ Analysis failed with error: {str(e)}")

else:
    # Default state
    st.markdown("""
    ## Welcome to S&P 500 Correlation Analysis
    
    This tool performs a comprehensive analysis of the relationship between Power Scores 
    and stock performance relative to the S&P 500 index.
    
    ### What this analysis provides:
    
    **📊 Correlation Metrics:**
    - Power Score vs absolute 3-year returns
    - Power Score vs excess returns (alpha generation)
    - Statistical significance testing
    
    **📈 Visualizations:**
    - Scatter plots with trend lines
    - Sector-based analysis
    - Power Score distribution comparisons
    - Performance bucket analysis
    
    **🎯 Key Insights:**
    - Whether Power Scores predict outperformance
    - Which sectors benefit most from high Power Scores
    - Alpha generation potential of the framework
    - Risk-adjusted performance analysis
    
    ### Analysis Methodology:
    
    1. **Sample Selection**: Analyzes 25-30 major S&P 500 components
    2. **Time Period**: 3-year historical performance analysis
    3. **Benchmark**: S&P 500 index performance as baseline
    4. **Metrics**: Total returns and excess returns vs benchmark
    5. **Framework**: Complete 7 Powers analysis for each stock
    
    **Click "Run S&P 500 Analysis" to begin the comprehensive analysis.**
    
    *Note: Analysis typically takes 2-3 minutes to complete as it fetches real-time financial data.*
    """)

# Footer
st.markdown("---")
st.markdown("*Analysis based on Hamilton's 7 Powers Framework • Data from Yahoo Finance*")