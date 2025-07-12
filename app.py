import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from power_score import PowerScoreCalculator
import yfinance as yf
from datetime import datetime, timedelta
import warnings
from database import db_manager
from weight_manager import weight_manager
warnings.filterwarnings('ignore')

# Initialize database on app start
try:
    db_manager.create_tables()
except Exception as e:
    st.error(f"Database initialization failed: {e}")

# Page configuration
st.set_page_config(
    page_title="Power-Score Analyzer",
    page_icon="📈",
    layout="wide"
)

# Initialize the calculator with weight manager
def get_calculator():
    return weight_manager.get_calculator()

calculator = get_calculator()

# Display current weight status in sidebar
current_weights_info = weight_manager.get_current_weights_info()
if current_weights_info['is_optimized']:
    st.sidebar.success(f"✅ Using {current_weights_info['source']} weights")
    with st.sidebar.expander("View Current Weights"):
        for key, value in current_weights_info['weights'].items():
            st.write(f"**{key.title()}**: {value:.1%}")
else:
    st.sidebar.info(f"ℹ️ Using {current_weights_info['source']} weights")

# Cache data fetching
@st.cache_data(ttl=3600)
def fetch_stock_data(tickers_list):
    """Fetch stock data for given tickers with caching"""
    data = {}
    failed_tickers = []
    
    for ticker in tickers_list:
        try:
            stock = yf.Ticker(ticker)
            
            # Get stock info
            info = stock.info
            if not info or 'symbol' not in info:
                failed_tickers.append(ticker)
                continue
                
            # Get historical data for 3 years
            end_date = datetime.now()
            start_date = end_date - timedelta(days=3*365)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                failed_tickers.append(ticker)
                continue
                
            # Get financials
            try:
                financials = stock.financials
                balance_sheet = stock.balance_sheet
            except:
                financials = pd.DataFrame()
                balance_sheet = pd.DataFrame()
            
            data[ticker] = {
                'info': info,
                'history': hist,
                'financials': financials,
                'balance_sheet': balance_sheet
            }
            
        except Exception as e:
            failed_tickers.append(ticker)
            continue
    
    return data, failed_tickers

def calculate_normalized_returns(stock_data):
    """Calculate normalized returns for the past 3 years"""
    returns_data = {}
    
    for ticker, data in stock_data.items():
        hist = data['history']
        if not hist.empty:
            # Calculate cumulative returns normalized to 100
            prices = hist['Close']
            normalized = (prices / prices.iloc[0]) * 100
            returns_data[ticker] = normalized
    
    return pd.DataFrame(returns_data)

def get_3year_total_return(stock_data):
    """Calculate 3-year total return for each ticker"""
    returns = {}
    
    for ticker, data in stock_data.items():
        hist = data['history']
        if not hist.empty and len(hist) > 0:
            start_price = hist['Close'].iloc[0]
            end_price = hist['Close'].iloc[-1]
            total_return = ((end_price - start_price) / start_price) * 100
            returns[ticker] = total_return
        else:
            returns[ticker] = 0
    
    return returns

def get_power_score_bucket(score):
    """Categorize power scores into buckets"""
    if score > 70:
        return "High"
    elif score >= 40:
        return "Medium"
    else:
        return "Low"

def get_bucket_color(bucket):
    """Get color for power score bucket"""
    colors = {
        "High": "#00ff00",
        "Medium": "#ffaa00", 
        "Low": "#ff0000"
    }
    return colors.get(bucket, "#888888")

# Sidebar
st.sidebar.title("📈 Power-Score Analyzer")
st.sidebar.markdown("---")

# Ticker input
st.sidebar.subheader("Stock Tickers")
ticker_input = st.sidebar.text_input(
    "Enter comma-separated tickers:",
    value="AAPL, MSFT, AMZN",
    help="Enter stock ticker symbols separated by commas (e.g., AAPL, MSFT, GOOGL)"
)

analyze_button = st.sidebar.button("🔍 Analyze", type="primary")

# Database Statistics Section
st.sidebar.markdown("---")
st.sidebar.subheader("📊 Database Stats")

try:
    stats = db_manager.get_analysis_stats()
    st.sidebar.metric("Total Analyses", stats['total_analyses'])
    st.sidebar.metric("Unique Stocks", stats['unique_tickers'])
    if stats['avg_power_score'] > 0:
        st.sidebar.metric("Avg Power Score", f"{stats['avg_power_score']:.1f}")
    st.sidebar.metric("Recent Queries (7d)", stats['recent_queries'])
except Exception:
    st.sidebar.write("Database stats unavailable")

# Historical Analysis Section
st.sidebar.markdown("---")
st.sidebar.subheader("📈 Historical Analysis")
historical_ticker = st.sidebar.text_input(
    "View history for ticker:",
    placeholder="e.g., AAPL",
    help="Enter a ticker to view historical power scores"
)

if historical_ticker:
    try:
        historical_data = db_manager.get_historical_analysis(historical_ticker.upper(), days=90)
        if historical_data:
            st.sidebar.write(f"Found {len(historical_data)} analyses for {historical_ticker.upper()}")
            
            # Show most recent analysis
            latest = historical_data[0]
            st.sidebar.write(f"**Latest Score:** {latest.power_score:.1f}")
            st.sidebar.write(f"**Date:** {latest.analysis_date.strftime('%Y-%m-%d')}")
        else:
            st.sidebar.write(f"No historical data for {historical_ticker.upper()}")
    except Exception:
        st.sidebar.write("Historical data unavailable")

# Main content
st.title("📈 Power-Score Analyzer")
st.markdown("*Hamilton's 7 Powers Framework Analysis for Stock Performance*")

if analyze_button and ticker_input:
    # Parse tickers
    tickers = [ticker.strip().upper() for ticker in ticker_input.split(",") if ticker.strip()]
    
    if not tickers:
        st.error("Please enter at least one valid ticker symbol.")
        st.stop()
    
    # Show progress
    with st.spinner(f"Analyzing {len(tickers)} stock(s)..."):
        # Fetch data
        stock_data, failed_tickers = fetch_stock_data(tickers)
        
        if failed_tickers:
            st.warning(f"⚠️ Failed to fetch data for: {', '.join(failed_tickers)}")
        
        if not stock_data:
            st.error("No valid stock data could be retrieved. Please check your ticker symbols.")
            st.stop()
        
        # Calculate power scores
        results = []
        for ticker, data in stock_data.items():
            try:
                scores = calculator.calculate_power_score(ticker, data)
                results.append(scores)
            except Exception as e:
                st.warning(f"Failed to calculate power score for {ticker}: {str(e)}")
                continue
        
        if not results:
            st.error("Could not calculate power scores for any stocks.")
            st.stop()
        
        # Create results dataframe
        results_df = pd.DataFrame(results)
        
        # Calculate 3-year returns
        three_year_returns = get_3year_total_return(stock_data)
        results_df['3Y_Total_Return'] = results_df['Ticker'].map(three_year_returns)
        
        # Add additional data for database
        for ticker, data in stock_data.items():
            ticker_mask = results_df['Ticker'] == ticker
            if ticker_mask.any():
                info = data['info']
                results_df.loc[ticker_mask, 'Sector'] = info.get('sector', '')
                results_df.loc[ticker_mask, 'Industry'] = info.get('industry', '')
                results_df.loc[ticker_mask, 'Market_Cap'] = info.get('marketCap', 0)
        
        # Add power score buckets
        results_df['Power_Bucket'] = results_df['Power_Score'].apply(get_power_score_bucket)
        
        # Save results to database
        try:
            db_manager.save_analysis_results(results_df)
            db_manager.log_user_query(tickers, list(stock_data.keys()), failed_tickers)
        except Exception as e:
            st.warning(f"⚠️ Failed to save results to database: {e}")

        # Cache stock data for future use
        for ticker, data in stock_data.items():
            try:
                db_manager.cache_stock_data(ticker, data['info'])
            except Exception:
                pass  # Cache failure shouldn't break the app
        
        # Summary metrics
        st.markdown("## 📊 Summary Metrics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            avg_power_score = results_df['Power_Score'].mean()
            st.metric("Average Power Score", f"{avg_power_score:.1f}")
        
        with col2:
            highest_ticker = results_df.loc[results_df['Power_Score'].idxmax(), 'Ticker']
            highest_score = results_df['Power_Score'].max()
            st.metric("Highest Scorer", f"{highest_ticker}", f"{highest_score:.1f}")
        
        with col3:
            high_power_count = len(results_df[results_df['Power_Bucket'] == 'High'])
            st.metric("High Power Stocks", f"{high_power_count}")
        
        with col4:
            avg_return = results_df['3Y_Total_Return'].mean()
            st.metric("Avg 3Y Return", f"{avg_return:.1f}%")
        
        # Results table
        st.markdown("## 📋 Power Score Analysis")
        
        # Format the dataframe for display
        display_df = results_df.copy()
        display_df = display_df.round(2)
        
        # Reorder columns for better display
        column_order = ['Ticker', 'Power_Score', 'Scale_Economies', 'Network_Economies', 
                       'Counter_Positioning', 'Switching_Costs', 'Branding', 'Cornered_Resource', 
                       'Process_Power', 'Power_Bucket', '3Y_Total_Return', 'Rationale']
        
        display_df = display_df[column_order]
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Power_Score": st.column_config.NumberColumn("Power Score", format="%.1f"),
                "3Y_Total_Return": st.column_config.NumberColumn("3Y Return (%)", format="%.1f"),
                "Scale_Economies": st.column_config.NumberColumn("Scale", format="%.1f"),
                "Network_Economies": st.column_config.NumberColumn("Network", format="%.1f"),
                "Counter_Positioning": st.column_config.NumberColumn("Counter", format="%.1f"),
                "Switching_Costs": st.column_config.NumberColumn("Switching", format="%.1f"),
                "Branding": st.column_config.NumberColumn("Brand", format="%.1f"),
                "Cornered_Resource": st.column_config.NumberColumn("Resource", format="%.1f"),
                "Process_Power": st.column_config.NumberColumn("Process", format="%.1f"),
                "Power_Bucket": st.column_config.TextColumn("Bucket"),
                "Rationale": st.column_config.TextColumn("Key Powers", width="large")
            }
        )
        
        # Charts section
        st.markdown("## 📈 Performance Analysis")
        
        # Normalized returns chart
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("3-Year Normalized Returns")
            
            # Get normalized returns
            returns_df = calculate_normalized_returns(stock_data)
            
            if not returns_df.empty:
                fig = go.Figure()
                
                for ticker in returns_df.columns:
                    if ticker in results_df['Ticker'].values:
                        bucket = results_df[results_df['Ticker'] == ticker]['Power_Bucket'].iloc[0]
                        color = get_bucket_color(bucket)
                        
                        fig.add_trace(go.Scatter(
                            x=returns_df.index,
                            y=returns_df[ticker],
                            mode='lines',
                            name=f"{ticker} ({bucket})",
                            line=dict(color=color, width=2)
                        ))
                
                fig.update_layout(
                    title="Stock Performance by Power Score Bucket",
                    xaxis_title="Date",
                    yaxis_title="Normalized Return (Base = 100)",
                    height=400,
                    showlegend=True
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Could not generate returns chart - insufficient data")
        
        with col2:
            st.subheader("Power Score vs Returns")
            
            # Scatter plot
            fig = px.scatter(
                results_df,
                x='Power_Score',
                y='3Y_Total_Return',
                color='Power_Bucket',
                hover_data=['Ticker'],
                color_discrete_map={
                    'High': '#00ff00',
                    'Medium': '#ffaa00',
                    'Low': '#ff0000'
                },
                title="Power Score vs 3-Year Total Return"
            )
            
            fig.update_layout(
                xaxis_title="Power Score",
                yaxis_title="3-Year Total Return (%)",
                height=400
            )
            
            fig.update_traces(marker=dict(size=10))
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Historical Trends Section (if historical data exists)
        if len(results_df) == 1:  # Single ticker analysis
            ticker = results_df['Ticker'].iloc[0]
            try:
                historical_data = db_manager.get_historical_analysis(ticker, days=180)
                if len(historical_data) > 1:
                    st.markdown("## 📊 Historical Power Score Trend")
                    
                    # Create historical trend chart
                    hist_df = pd.DataFrame([
                        {
                            'Date': h.analysis_date,
                            'Power_Score': h.power_score,
                            'Bucket': get_power_score_bucket(h.power_score)
                        }
                        for h in reversed(historical_data)  # Oldest first
                    ])
                    
                    fig = px.line(
                        hist_df,
                        x='Date',
                        y='Power_Score',
                        title=f"{ticker} Power Score History",
                        color_discrete_sequence=['#1f77b4']
                    )
                    
                    # Add bucket zones
                    fig.add_hline(y=70, line_dash="dash", line_color="green", 
                                 annotation_text="High Power Threshold")
                    fig.add_hline(y=40, line_dash="dash", line_color="orange",
                                 annotation_text="Medium Power Threshold")
                    
                    fig.update_layout(
                        yaxis_title="Power Score",
                        xaxis_title="Analysis Date",
                        height=300
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
            except Exception:
                pass  # Don't break app if historical data fails

else:
    # Default state
    st.markdown("""
    ## Welcome to the Power-Score Analyzer! 
    
    This tool analyzes stocks using **Hamilton's 7 Powers Framework** and correlates the results with stock performance.
    
    ### How it works:
    1. **Enter stock tickers** in the sidebar (comma-separated)
    2. **Click Analyze** to fetch data and calculate power scores
    3. **Review results** including detailed scores, performance charts, and correlations
    
    ### The 7 Powers Framework:
    - **Scale Economies** - Cost advantages from size
    - **Network Economies** - Value increases with user base
    - **Counter-Positioning** - Innovative business models
    - **Switching Costs** - Customer lock-in effects
    - **Branding** - Premium pricing power
    - **Cornered Resource** - Unique asset control
    - **Process Power** - Operational excellence
    
    ### Power Score Buckets:
    - 🟢 **High (>70)**: Strong competitive moats
    - 🟡 **Medium (40-70)**: Moderate advantages  
    - 🔴 **Low (<40)**: Weak competitive position
    
    **Get started by entering some stock tickers in the sidebar!**
    """)

# Footer
st.markdown("---")
st.markdown(
    "*Built with Streamlit • Data from Yahoo Finance • Framework by Hamilton Helmer*",
    help="This tool is for educational purposes only and should not be considered investment advice."
)
