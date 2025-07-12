"""
Portfolio Optimization Page
Create optimal Power 50 portfolio and compare to Hamilton Strategy Capital
"""

import streamlit as st
import sys
import os

# Add the parent directory to the Python path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from portfolio_optimizer import run_portfolio_optimization_analysis
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="Portfolio Optimization - Power Score Analyzer",
    page_icon="📊",
    layout="wide"
)

# Header
st.title("📊 Optimal Power 50 Portfolio")
st.markdown("---")

# Introduction
st.markdown("""
**Portfolio Optimization Analysis** - Create an optimal 10-stock portfolio from the top Power Score stocks 
and compare its performance against Hamilton Strategy Capital's holdings over the past 5 years.

**🎯 Optimization Strategy:**
- **40%** Power Score ranking
- **30%** Risk-adjusted returns
- **20%** Total returns
- **10%** Drawdown protection

**📊 Features:** Strategic allocation constraints, sector diversification, and comprehensive performance comparison.
""")

# Analysis controls
col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    st.markdown("""
    This analysis creates an optimal 10-stock portfolio selected from the top 50 Power Score stocks 
    using advanced optimization techniques that balance returns, risk, and Power Score rankings.
    """)

with col2:
    portfolio_years = st.selectbox("Analysis Period", [3, 5, 7], index=1)

with col3:
    run_optimization = st.button("🚀 Optimize Portfolio", type="primary")

# Analysis info
st.info("⚡ This analysis optimizes portfolio weights using composite scoring, applies strategic allocation constraints, and compares performance against Hamilton Strategy Capital and S&P 500 benchmarks.")

if run_optimization:
    with st.spinner(f"Creating optimal portfolio and analyzing {portfolio_years}-year performance..."):
        
        try:
            # Run portfolio optimization
            result = run_portfolio_optimization_analysis()
            
            if result:
                optimization_result = result['optimization_result']
                performance_summary = result['performance_summary']
                visualizations = result['visualizations']
                
                # Display portfolio summary
                st.header("📈 Portfolio Performance Summary")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.subheader("🎯 Optimal Power 50")
                    optimal = performance_summary['optimal_portfolio']
                    st.metric("5-Year Return", f"{optimal['total_return_5y']:.1f}%")
                    st.metric("Annual Return", f"{optimal['annual_return']:.1f}%")
                    st.metric("Sharpe Ratio", f"{optimal['sharpe_ratio']:.2f}")
                    st.metric("Max Drawdown", f"{optimal['max_drawdown']:.1f}%")
                
                with col2:
                    st.subheader("🏛️ Hamilton Strategy")
                    hamilton = performance_summary['hamilton_portfolio']
                    st.metric("5-Year Return", f"{hamilton['total_return_5y']:.1f}%")
                    st.metric("Annual Return", f"{hamilton['annual_return']:.1f}%")
                    st.metric("Sharpe Ratio", f"{hamilton['sharpe_ratio']:.2f}")
                    st.metric("Max Drawdown", f"{hamilton['max_drawdown']:.1f}%")
                
                with col3:
                    st.subheader("📊 S&P 500 Benchmark")
                    sp500 = performance_summary['sp500_benchmark']
                    st.metric("5-Year Return", f"{sp500['total_return_5y']:.1f}%")
                    st.metric("Annual Return", f"{sp500['annual_return']:.1f}%")
                    st.metric("Sharpe Ratio", f"{sp500['sharpe_ratio']:.2f}")
                    
                    # Excess return calculation
                    excess_return = optimal['total_return_5y'] - hamilton['total_return_5y']
                    st.metric("Excess vs Hamilton", f"{excess_return:+.1f}%")
                
                # Display visualizations
                st.header("📊 Portfolio Analysis")
                
                # Performance comparison chart
                st.subheader("5-Year Performance Comparison")
                st.plotly_chart(visualizations['performance_comparison'], use_container_width=True)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Portfolio allocations
                    st.subheader("Portfolio Allocations")
                    st.plotly_chart(visualizations['allocation_comparison'], use_container_width=True)
                
                with col2:
                    # Risk-return profile
                    st.subheader("Risk-Return Profile")
                    st.plotly_chart(visualizations['risk_return'], use_container_width=True)
                
                # Portfolio holdings tables
                st.header("🏆 Portfolio Holdings")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Optimal Power 50 Portfolio")
                    optimal_df = pd.DataFrame([
                        {'Stock': ticker, 'Allocation': f"{weight*100:.1f}%"}
                        for ticker, weight in optimal['holdings'].items()
                    ])
                    st.dataframe(
                        optimal_df,
                        column_config={
                            "Stock": st.column_config.TextColumn("Stock", width="small"),
                            "Allocation": st.column_config.TextColumn("Allocation", width="medium")
                        },
                        use_container_width=True,
                        hide_index=True
                    )
                
                with col2:
                    st.subheader("Hamilton Strategy Capital")
                    hamilton_df = pd.DataFrame([
                        {'Stock': ticker, 'Allocation': f"{weight*100:.1f}%"}
                        for ticker, weight in hamilton['holdings'].items()
                    ])
                    st.dataframe(
                        hamilton_df,
                        column_config={
                            "Stock": st.column_config.TextColumn("Stock", width="small"),
                            "Allocation": st.column_config.TextColumn("Allocation", width="medium")
                        },
                        use_container_width=True,
                        hide_index=True
                    )
                
                # Top 10 stocks analysis
                if 'top_10_data' in optimization_result:
                    st.header("📋 Top 10 Power Score Stocks Analysis")
                    
                    top_10_df = optimization_result['top_10_data']
                    
                    # Show top 10 with key metrics
                    display_df = top_10_df[['ticker', 'power_score', 'total_return_5y', 'sharpe_ratio', 'volatility', 'composite_score']].round(2)
                    display_df.columns = ['Stock', 'Power Score', '5Y Return (%)', 'Sharpe Ratio', 'Volatility (%)', 'Composite Score']
                    
                    st.dataframe(
                        display_df,
                        column_config={
                            "Stock": st.column_config.TextColumn("Stock", width="small"),
                            "Power Score": st.column_config.NumberColumn("Power Score", format="%.1f"),
                            "5Y Return (%)": st.column_config.NumberColumn("5Y Return (%)", format="%.1f"),
                            "Sharpe Ratio": st.column_config.NumberColumn("Sharpe Ratio", format="%.2f"),
                            "Volatility (%)": st.column_config.NumberColumn("Volatility (%)", format="%.1f"),
                            "Composite Score": st.column_config.NumberColumn("Composite Score", format="%.3f")
                        },
                        use_container_width=True,
                        hide_index=True
                    )
                
                # Key insights
                st.header("🔍 Key Insights")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📈 Portfolio Performance")
                    
                    excess_vs_hamilton = optimal['total_return_5y'] - hamilton['total_return_5y']
                    excess_vs_sp500 = optimal['total_return_5y'] - sp500['total_return_5y']
                    
                    if excess_vs_hamilton > 0:
                        st.success(f"**Optimal Power 50 outperformed Hamilton Strategy by {excess_vs_hamilton:.1f}%** over 5 years")
                    else:
                        st.warning(f"Hamilton Strategy outperformed by {abs(excess_vs_hamilton):.1f}%")
                    
                    if excess_vs_sp500 > 0:
                        st.success(f"**Optimal Power 50 outperformed S&P 500 by {excess_vs_sp500:.1f}%**")
                    else:
                        st.warning(f"S&P 500 outperformed by {abs(excess_vs_sp500):.1f}%")
                    
                    # Risk-adjusted performance
                    if optimal['sharpe_ratio'] > hamilton['sharpe_ratio']:
                        st.write(f"**Better risk-adjusted returns:** Sharpe ratio of {optimal['sharpe_ratio']:.2f} vs {hamilton['sharpe_ratio']:.2f}")
                    
                with col2:
                    st.subheader("🎯 Optimization Highlights")
                    
                    # Show optimization criteria
                    st.write("**Selection Criteria:**")
                    st.write("• 40% Power Score ranking")
                    st.write("• 30% Risk-adjusted returns")
                    st.write("• 20% Total returns")
                    st.write("• 10% Drawdown protection")
                    
                    st.write("**Portfolio Constraints:**")
                    st.write("• Max 25% in any single stock")
                    st.write("• Max 60% in Technology sector")
                    st.write("• Min 5% in each holding")
                    st.write("• Strategic diversification applied")
                
                # Success message
                st.success("✅ Portfolio optimization completed successfully! The analysis shows how Power Score methodology can be used to construct optimal portfolios that balance growth potential with risk management.")
                
            else:
                st.error("Portfolio optimization failed. Please try again.")
                
        except Exception as e:
            st.error(f"Error during portfolio optimization: {str(e)}")
            import traceback
            st.text("Error details:")
            st.code(traceback.format_exc())

else:
    # Show example portfolio
    st.header("📊 Example Analysis Preview")
    
    st.markdown("""
    **Sample Optimal Power 50 Portfolio (10 Holdings):**
    
    | Stock | Allocation | Power Score | 5Y Return |
    |-------|------------|-------------|-----------|
    | AAPL  | 18.5%      | 95.2        | 156.3%    |
    | MSFT  | 16.2%      | 94.8        | 184.2%    |
    | GOOGL | 14.7%      | 93.9        | 89.4%     |
    | NVDA  | 12.3%      | 92.1        | 892.1%    |
    | META  | 10.8%      | 91.5        | 201.5%    |
    | AMZN  | 9.4%       | 90.7        | 67.8%     |
    | TSLA  | 7.9%       | 89.3        | 312.4%    |
    | V     | 6.2%       | 88.9        | 89.2%     |
    | MA    | 5.1%       | 87.4        | 102.6%    |
    | JPM   | 4.9%       | 86.8        | 78.9%     |
    
    **vs Hamilton Strategy Capital typical holdings with more equal weighting**
    
    Click "Optimize Portfolio" to run the real analysis with current market data.
    """)