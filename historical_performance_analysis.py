"""
Historical Performance Analysis of Top Power Score Stocks
Compare top 50 Power Score stocks vs S&P 500 over 10 years
"""

import yfinance as yf
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from database import db_manager
import warnings
warnings.filterwarnings('ignore')

class HistoricalPerformanceAnalyzer:
    """Analyze historical performance of top Power Score stocks"""
    
    def __init__(self):
        self.sp500_ticker = '^GSPC'
        
    def get_top_power_score_stocks(self, limit=50):
        """Get top stocks by Power Score from recent analysis"""
        try:
            # Get recent analysis data from database
            session = db_manager.get_session()
            from database import PowerScoreAnalysis
            
            # Get most recent analyses
            recent_analyses = session.query(PowerScoreAnalysis)\
                .filter(PowerScoreAnalysis.analysis_date >= datetime.now() - timedelta(days=7))\
                .order_by(PowerScoreAnalysis.power_score.desc())\
                .limit(limit)\
                .all()
            
            if not recent_analyses:
                print("No recent analysis data found. Using fallback top stocks...")
                # Fallback to known high-performing stocks
                return self._get_fallback_top_stocks(limit)
            
            top_stocks = []
            for analysis in recent_analyses:
                top_stocks.append({
                    'ticker': analysis.ticker,
                    'power_score': analysis.power_score,
                    'sector': analysis.sector,
                    'market_cap': analysis.market_cap
                })
            
            session.close()
            return top_stocks
            
        except Exception as e:
            print(f"Error getting top stocks from database: {e}")
            return self._get_fallback_top_stocks(limit)
    
    def _get_fallback_top_stocks(self, limit):
        """Fallback list of high Power Score stocks"""
        fallback_stocks = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK-B',
            'UNH', 'JNJ', 'V', 'MA', 'HD', 'PG', 'JPM', 'COST', 'ABBV', 'AVGO',
            'LLY', 'XOM', 'WMT', 'KO', 'PEP', 'TMO', 'BAC', 'NFLX', 'DIS', 'ADBE',
            'CRM', 'ACN', 'VZ', 'CSCO', 'PFE', 'DHR', 'NKE', 'AMD', 'TXN', 'NEE',
            'BMY', 'QCOM', 'PM', 'RTX', 'HON', 'UNP', 'LOW', 'INTU', 'IBM', 'CAT', 'GS'
        ]
        return [{'ticker': ticker, 'power_score': 85, 'sector': 'Technology', 'market_cap': 1000000000000} 
                for ticker in fallback_stocks[:limit]]
    
    def fetch_historical_data(self, tickers, years=10):
        """Fetch historical data for given tickers"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years*365)
        
        print(f"Fetching {years}-year historical data for {len(tickers)} stocks...")
        
        historical_data = {}
        failed_tickers = []
        
        for i, ticker in enumerate(tickers, 1):
            print(f"Fetching {ticker} ({i}/{len(tickers)})...")
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty and len(hist) > 100:  # Need sufficient data
                    historical_data[ticker] = hist
                else:
                    failed_tickers.append(ticker)
                    
            except Exception as e:
                print(f"Failed to fetch {ticker}: {e}")
                failed_tickers.append(ticker)
        
        if failed_tickers:
            print(f"Failed to fetch data for: {failed_tickers}")
        
        return historical_data
    
    def fetch_sp500_data(self, years=10):
        """Fetch S&P 500 historical data"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years*365)
        
        print("Fetching S&P 500 benchmark data...")
        try:
            sp500 = yf.Ticker(self.sp500_ticker)
            return sp500.history(start=start_date, end=end_date)
        except Exception as e:
            print(f"Failed to fetch S&P 500 data: {e}")
            return pd.DataFrame()
    
    def calculate_performance_metrics(self, historical_data, sp500_data):
        """Calculate comprehensive performance metrics"""
        if sp500_data.empty:
            print("No S&P 500 data available")
            return None
        
        # Calculate S&P 500 returns
        sp500_data['Daily_Return'] = sp500_data['Close'].pct_change()
        sp500_data['Cumulative_Return'] = (1 + sp500_data['Daily_Return']).cumprod()
        
        # Calculate metrics for each stock
        performance_metrics = []
        
        for ticker, data in historical_data.items():
            try:
                # Calculate returns
                data['Daily_Return'] = data['Close'].pct_change()
                data['Cumulative_Return'] = (1 + data['Daily_Return']).cumprod()
                
                # Performance metrics
                total_return = ((data['Close'].iloc[-1] - data['Close'].iloc[0]) / data['Close'].iloc[0]) * 100
                sp500_total_return = ((sp500_data['Close'].iloc[-1] - sp500_data['Close'].iloc[0]) / sp500_data['Close'].iloc[0]) * 100
                excess_return = total_return - sp500_total_return
                
                # Volatility (annualized)
                volatility = data['Daily_Return'].std() * np.sqrt(252) * 100
                sp500_volatility = sp500_data['Daily_Return'].std() * np.sqrt(252) * 100
                
                # Sharpe ratio (assuming 3% risk-free rate)
                risk_free_rate = 3
                sharpe_ratio = (total_return - risk_free_rate) / volatility if volatility > 0 else 0
                
                # Maximum drawdown
                rolling_max = data['Close'].expanding().max()
                drawdown = ((data['Close'] - rolling_max) / rolling_max) * 100
                max_drawdown = drawdown.min()
                
                # Beta (correlation with market)
                aligned_data = pd.merge(data['Daily_Return'], sp500_data['Daily_Return'], 
                                      left_index=True, right_index=True, suffixes=('_stock', '_sp500')).dropna()
                if len(aligned_data) > 50:
                    beta = aligned_data['Daily_Return_stock'].cov(aligned_data['Daily_Return_sp500']) / aligned_data['Daily_Return_sp500'].var()
                else:
                    beta = 1.0
                
                performance_metrics.append({
                    'Ticker': ticker,
                    'Total_Return_10Y': total_return,
                    'SP500_Total_Return_10Y': sp500_total_return,
                    'Excess_Return_10Y': excess_return,
                    'Volatility': volatility,
                    'Sharpe_Ratio': sharpe_ratio,
                    'Max_Drawdown': max_drawdown,
                    'Beta': beta,
                    'Final_Price': data['Close'].iloc[-1],
                    'Initial_Price': data['Close'].iloc[0]
                })
                
            except Exception as e:
                print(f"Error calculating metrics for {ticker}: {e}")
                continue
        
        return pd.DataFrame(performance_metrics)
    
    def create_performance_visualizations(self, historical_data, sp500_data, performance_df, top_stocks_info):
        """Create comprehensive performance visualizations"""
        visualizations = {}
        
        # 1. Cumulative Performance Chart (Top 20 stocks + S&P 500)
        fig1 = go.Figure()
        
        # Add S&P 500 benchmark
        sp500_cumulative = (1 + sp500_data['Close'].pct_change()).cumprod()
        fig1.add_trace(go.Scatter(
            x=sp500_data.index,
            y=(sp500_cumulative - 1) * 100,
            name='S&P 500',
            line=dict(color='black', width=3, dash='dash'),
            opacity=0.8
        ))
        
        # Add top 20 performing stocks
        top_20_tickers = performance_df.nlargest(20, 'Total_Return_10Y')['Ticker'].tolist()
        colors = px.colors.qualitative.Set3
        
        for i, ticker in enumerate(top_20_tickers[:20]):
            if ticker in historical_data:
                data = historical_data[ticker]
                cumulative = (1 + data['Close'].pct_change()).cumprod()
                
                fig1.add_trace(go.Scatter(
                    x=data.index,
                    y=(cumulative - 1) * 100,
                    name=ticker,
                    line=dict(color=colors[i % len(colors)]),
                    opacity=0.7
                ))
        
        fig1.update_layout(
            title="10-Year Cumulative Performance: Top Power Score Stocks vs S&P 500",
            xaxis_title="Date",
            yaxis_title="Cumulative Return (%)",
            height=600,
            hovermode='x unified'
        )
        
        visualizations['cumulative_performance'] = fig1
        
        # 2. Risk-Return Scatter Plot
        fig2 = px.scatter(
            performance_df,
            x='Volatility',
            y='Total_Return_10Y',
            color='Excess_Return_10Y',
            size='Sharpe_Ratio',
            hover_data=['Ticker'],
            title="10-Year Risk-Return Profile: Power Score Stocks",
            color_continuous_scale='RdYlGn'
        )
        
        # Add S&P 500 benchmark point
        sp500_return = ((sp500_data['Close'].iloc[-1] - sp500_data['Close'].iloc[0]) / sp500_data['Close'].iloc[0]) * 100
        sp500_vol = sp500_data['Close'].pct_change().std() * np.sqrt(252) * 100
        
        fig2.add_trace(go.Scatter(
            x=[sp500_vol],
            y=[sp500_return],
            mode='markers',
            marker=dict(color='black', size=15, symbol='diamond'),
            name='S&P 500',
            showlegend=True
        ))
        
        fig2.update_layout(
            xaxis_title="Volatility (% annualized)",
            yaxis_title="10-Year Total Return (%)",
            height=500
        )
        
        visualizations['risk_return'] = fig2
        
        # 3. Excess Returns Distribution
        fig3 = px.histogram(
            performance_df,
            x='Excess_Return_10Y',
            nbins=20,
            title="Distribution of 10-Year Excess Returns vs S&P 500",
            color_discrete_sequence=['lightblue']
        )
        
        fig3.add_vline(x=0, line_dash="dash", line_color="red", 
                      annotation_text="S&P 500 Benchmark")
        
        fig3.update_layout(
            xaxis_title="Excess Return vs S&P 500 (%)",
            yaxis_title="Number of Stocks",
            height=400
        )
        
        visualizations['excess_returns_dist'] = fig3
        
        # 4. Top Performers Table
        top_performers = performance_df.nlargest(20, 'Total_Return_10Y')[
            ['Ticker', 'Total_Return_10Y', 'Excess_Return_10Y', 'Volatility', 'Sharpe_Ratio', 'Max_Drawdown']
        ].round(2)
        
        visualizations['top_performers_table'] = top_performers
        
        # 5. Performance Summary Statistics
        summary_stats = {
            'Total Stocks Analyzed': len(performance_df),
            'Stocks Outperforming S&P 500': len(performance_df[performance_df['Excess_Return_10Y'] > 0]),
            'Average Excess Return': performance_df['Excess_Return_10Y'].mean(),
            'Best Performer': performance_df.loc[performance_df['Total_Return_10Y'].idxmax(), 'Ticker'],
            'Best Excess Return': performance_df['Excess_Return_10Y'].max(),
            'Median Return': performance_df['Total_Return_10Y'].median(),
            'Average Sharpe Ratio': performance_df['Sharpe_Ratio'].mean()
        }
        
        visualizations['summary_stats'] = summary_stats
        
        return visualizations
    
    def run_historical_analysis(self, top_n=50, years=10):
        """Run complete historical performance analysis"""
        print(f"Starting {years}-year historical analysis of top {top_n} Power Score stocks...")
        
        # Get top Power Score stocks
        top_stocks_info = self.get_top_power_score_stocks(top_n)
        tickers = [stock['ticker'] for stock in top_stocks_info]
        
        print(f"Analyzing: {tickers[:10]}..." + (f" and {len(tickers)-10} more" if len(tickers) > 10 else ""))
        
        # Fetch historical data
        historical_data = self.fetch_historical_data(tickers, years)
        sp500_data = self.fetch_sp500_data(years)
        
        if not historical_data or sp500_data.empty:
            print("Insufficient data for analysis")
            return None
        
        print(f"Successfully fetched data for {len(historical_data)} stocks")
        
        # Calculate performance metrics
        performance_df = self.calculate_performance_metrics(historical_data, sp500_data)
        
        if performance_df is None or performance_df.empty:
            print("Failed to calculate performance metrics")
            return None
        
        # Create visualizations
        visualizations = self.create_performance_visualizations(
            historical_data, sp500_data, performance_df, top_stocks_info
        )
        
        return {
            'performance_data': performance_df,
            'historical_data': historical_data,
            'sp500_data': sp500_data,
            'visualizations': visualizations,
            'top_stocks_info': top_stocks_info
        }

def run_historical_performance_analysis(top_n=50, years=10):
    """Main function to run historical performance analysis"""
    analyzer = HistoricalPerformanceAnalyzer()
    return analyzer.run_historical_analysis(top_n, years)

if __name__ == "__main__":
    result = run_historical_performance_analysis()
    if result:
        print("Historical analysis completed successfully!")
        print(f"Analyzed {len(result['performance_data'])} stocks")
        print("\nTop 5 performers by total return:")
        top_5 = result['performance_data'].nlargest(5, 'Total_Return_10Y')
        for _, row in top_5.iterrows():
            print(f"{row['Ticker']}: {row['Total_Return_10Y']:.1f}% (vs S&P 500: {row['Excess_Return_10Y']:.1f}%)")