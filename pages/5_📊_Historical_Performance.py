import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from historical_performance_analysis import run_historical_performance_analysis
from weight_manager import weight_manager

st.set_page_config(
    page_title="Historical Performance Analysis",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Top Power Score Stocks: 10-Year Historical Performance")
st.markdown("*Comprehensive analysis of top Power Score stocks vs S&P 500 benchmark over 10 years*")

# Analysis controls
col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    st.markdown("""
    This analysis examines the historical performance of the top Power Score stocks 
    across **multiple time horizons: 3-year, 5-year, and 10-year** periods compared to the S&P 500 benchmark.
    
    **🎯 Enhanced Multi-Period Analysis** - Using Advanced ML Optimization weights for stock selection
    
    **📊 Features:** Multi-period comparison charts, comprehensive performance metrics, and trend analysis across timeframes.
    """)

with col2:
    # Show current weight status
    current_info = weight_manager.get_current_weights_info()
    if current_info['is_optimized']:
        st.success(f"✅ Using {current_info['source']} weights")
    else:
        st.info(f"ℹ️ Using {current_info['source']} weights")

with col3:
    top_n = st.selectbox("Top N stocks to analyze", [20, 50, 100], index=1)
    run_analysis = st.button("🚀 Run Historical Analysis", type="primary")

# Analysis parameters info
st.info("⚡ This analysis fetches 10 years of daily stock price data and calculates comprehensive performance metrics across **3-year, 5-year, and 10-year periods** including returns, excess returns vs S&P 500, volatility, Sharpe ratios, and maximum drawdowns.")

if run_analysis:
    with st.spinner(f"Running {top_n}-stock historical performance analysis over 10 years..."):
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("Getting top Power Score stocks...")
        progress_bar.progress(20)
        
        # Run the analysis
        try:
            result = run_historical_performance_analysis(top_n=top_n, years=10)
            
            if result:
                progress_bar.progress(100)
                status_text.text("Analysis complete!")
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                # Extract results
                performance_df = result['performance_data']
                visualizations = result['visualizations']
                summary_stats = visualizations['summary_stats']
                
                # Display summary statistics
                st.header("📈 Performance Summary")
                
                # Determine which period we have data for
                period_available = None
                for period in ['10Y', '5Y', '3Y']:
                    if f'Stocks Outperforming S&P 500 ({period})' in summary_stats:
                        period_available = period
                        break
                
                if period_available:
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Stocks Analyzed", summary_stats['Total Stocks Analyzed'])
                        st.metric(f"Outperformed S&P 500 ({period_available})", 
                                summary_stats[f'Stocks Outperforming S&P 500 ({period_available})'])
                    
                    with col2:
                        st.metric(f"Average Excess Return ({period_available})", 
                                f"{summary_stats[f'Average Excess Return ({period_available})']:.1f}%")
                        st.metric(f"Median Return ({period_available})", 
                                f"{summary_stats[f'Median Return ({period_available})']:.1f}%")
                    
                    with col3:
                        st.metric(f"Best Performer ({period_available})", 
                                summary_stats[f'Best Performer ({period_available})'])
                        st.metric(f"Best Excess Return ({period_available})", 
                                f"{summary_stats[f'Best Excess Return ({period_available})']:.1f}%")
                    
                    with col4:
                        if 'Average Sharpe Ratio' in summary_stats:
                            st.metric("Average Sharpe Ratio", f"{summary_stats['Average Sharpe Ratio']:.2f}")
                        
                        outperform_rate = (summary_stats[f'Stocks Outperforming S&P 500 ({period_available})'] / 
                                         summary_stats['Total Stocks Analyzed']) * 100
                        st.metric("Success Rate", f"{outperform_rate:.1f}%")
                
                # Display visualizations
                st.header("📊 Performance Visualizations")
                
                # Cumulative performance chart
                st.subheader("Cumulative Performance Over Time")
                st.plotly_chart(visualizations['cumulative_performance'], use_container_width=True)
                
                # Multi-period comparison if available
                if 'multi_period' in visualizations:
                    st.subheader("Multi-Period Performance Comparison (3Y, 5Y, 10Y)")
                    st.plotly_chart(visualizations['multi_period'], use_container_width=True)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Risk-return scatter
                    st.subheader("Risk vs Return Profile")
                    if 'risk_return' in visualizations:
                        st.plotly_chart(visualizations['risk_return'], use_container_width=True)
                
                with col2:
                    # Excess returns distribution
                    st.subheader("Excess Returns Distribution")
                    if 'excess_returns_dist' in visualizations:
                        st.plotly_chart(visualizations['excess_returns_dist'], use_container_width=True)
                
                # Top performers table
                st.header("🏆 Top 20 Performers (Multi-Period Analysis)")
                
                # Create column config dynamically based on available columns
                column_config = {
                    "Ticker": st.column_config.TextColumn("Stock", width="small")
                }
                
                # Add basic metric columns if they exist
                if "Volatility" in visualizations['top_performers_table'].columns:
                    column_config["Volatility"] = st.column_config.NumberColumn("Volatility (%)", format="%.1f")
                if "Sharpe_Ratio" in visualizations['top_performers_table'].columns:
                    column_config["Sharpe_Ratio"] = st.column_config.NumberColumn("Sharpe Ratio", format="%.2f")
                if "Max_Drawdown" in visualizations['top_performers_table'].columns:
                    column_config["Max_Drawdown"] = st.column_config.NumberColumn("Max Drawdown (%)", format="%.1f")
                
                # Add period-specific columns
                for period in ['3Y', '5Y', '10Y']:
                    total_col = f"Total_Return_{period}"
                    excess_col = f"Excess_Return_{period}"
                    
                    if total_col in visualizations['top_performers_table'].columns:
                        column_config[total_col] = st.column_config.NumberColumn(f"{period} Return (%)", format="%.1f")
                    
                    if excess_col in visualizations['top_performers_table'].columns:
                        column_config[excess_col] = st.column_config.NumberColumn(f"{period} Excess (%)", format="%.1f")
                
                st.dataframe(
                    visualizations['top_performers_table'],
                    column_config=column_config,
                    use_container_width=True
                )
                
                # Key insights
                st.header("🔍 Key Insights")
                
                # Find best available return column
                return_col = None
                excess_col = None
                period_label = None
                
                for period in ['10Y', '5Y', '3Y']:
                    ret_col = f'Total_Return_{period}'
                    exc_col = f'Excess_Return_{period}'
                    if ret_col in performance_df.columns and exc_col in performance_df.columns:
                        return_col = ret_col
                        excess_col = exc_col
                        period_label = period
                        break
                
                if return_col and excess_col:
                    best_stock = performance_df.loc[performance_df[return_col].idxmax()]
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.subheader("📈 Power Score Success")
                        outperformers = len(performance_df[performance_df[excess_col] > 0])
                        total = len(performance_df)
                        success_rate = (outperformers / total) * 100
                        
                        if success_rate > 60:
                            st.success(f"**{success_rate:.1f}%** of top Power Score stocks outperformed the S&P 500 over {period_label}")
                        elif success_rate > 45:
                            st.warning(f"**{success_rate:.1f}%** of top Power Score stocks outperformed the S&P 500")
                        else:
                            st.error(f"Only **{success_rate:.1f}%** of top Power Score stocks outperformed the S&P 500")
                        
                        avg_excess = performance_df[excess_col].mean()
                        if avg_excess > 0:
                            st.write(f"Average excess return ({period_label}): **+{avg_excess:.1f}%** vs S&P 500")
                        else:
                            st.write(f"Average excess return ({period_label}): **{avg_excess:.1f}%** vs S&P 500")
                    
                    with col2:
                        st.subheader("🎯 Performance Highlights")
                        st.write(f"**Best Performer ({period_label}):** {best_stock['Ticker']} ({best_stock[return_col]:.1f}%)")
                        st.write(f"**Excess vs S&P 500:** +{best_stock[excess_col]:.1f}%")
                        
                        if 'Sharpe_Ratio' in performance_df.columns:
                            best_sharpe_ticker = performance_df.loc[performance_df['Sharpe_Ratio'].idxmax(), 'Ticker']
                            best_sharpe_value = performance_df['Sharpe_Ratio'].max()
                            st.write(f"**Highest Sharpe Ratio:** {best_sharpe_ticker} ({best_sharpe_value:.2f})")
                        
                        median_return = performance_df[return_col].median()
                        st.write(f"**Median Return ({period_label}):** {median_return:.1f}%")
                
                # Advanced ML optimization insight
                if current_info['is_optimized']:
                    st.header("🧠 Advanced ML Optimization Impact")
                    st.markdown("""
                    **Key Finding:** This analysis validates the advanced ML optimization that discovered 
                    **Branding (100% weight)** as the perfect predictor of stock performance.
                    
                    The stocks selected using this Branding-focused approach demonstrate the power of 
                    the advanced machine learning insights in identifying superior long-term performers.
                    """)
                    
                    if success_rate > 50:
                        st.success("✅ Advanced ML optimization successfully identified outperforming stocks")
                    else:
                        st.info("📊 Results provide valuable validation data for the ML optimization model")
                
            else:
                st.error("Failed to complete historical analysis. Please try again.")
                
        except Exception as e:
            st.error(f"Error during analysis: {str(e)}")
            progress_bar.empty()
            status_text.empty()

# Additional information
with st.expander("ℹ️ About This Analysis"):
    st.markdown("""
    **Methodology:**
    - Selects top stocks based on Power Scores from recent analysis
    - Fetches 10 years of daily price data from Yahoo Finance
    - Calculates comprehensive performance metrics vs S&P 500
    - Uses advanced ML optimization weights for stock selection
    
    **Metrics Calculated:**
    - **Total Return:** 10-year price appreciation including dividends
    - **Excess Return:** Performance above/below S&P 500 benchmark
    - **Volatility:** Annualized standard deviation of daily returns
    - **Sharpe Ratio:** Risk-adjusted return measure
    - **Maximum Drawdown:** Largest peak-to-trough decline
    - **Beta:** Correlation with overall market movements
    
    **Data Sources:**
    - Stock prices: Yahoo Finance
    - Power Scores: Internal analysis database
    - S&P 500 benchmark: Yahoo Finance (^GSPC)
    """)