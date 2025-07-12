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
    
    def fetch_historical_data(self, tickers, max_years=10):
        """Fetch historical data for given tickers (gets max years for multiple period analysis)"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=max_years*365)
        
        print(f"Fetching {max_years}-year historical data for {len(tickers)} stocks...")
        
        historical_data = {}
        failed_tickers = []
        
        for i, ticker in enumerate(tickers, 1):
            print(f"Fetching {ticker} ({i}/{len(tickers)})...")
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty and len(hist) > 250:  # Need at least 1 year of data
                    historical_data[ticker] = hist
                else:
                    failed_tickers.append(ticker)
                    
            except Exception as e:
                print(f"Failed to fetch {ticker}: {e}")
                failed_tickers.append(ticker)
        
        if failed_tickers:
            print(f"Failed to fetch data for: {failed_tickers}")
        
        return historical_data
    
    def fetch_sp500_data(self, max_years=10):
        """Fetch S&P 500 historical data"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=max_years*365)
        
        print("Fetching S&P 500 benchmark data...")
        try:
            sp500 = yf.Ticker(self.sp500_ticker)
            return sp500.history(start=start_date, end=end_date)
        except Exception as e:
            print(f"Failed to fetch S&P 500 data: {e}")
            return pd.DataFrame()
    
    def calculate_performance_metrics(self, historical_data, sp500_data):
        """Calculate comprehensive performance metrics for multiple time periods"""
        if sp500_data.empty:
            print("No S&P 500 data available")
            return None
        
        # Calculate S&P 500 returns
        sp500_data['Daily_Return'] = sp500_data['Close'].pct_change()
        sp500_data['Cumulative_Return'] = (1 + sp500_data['Daily_Return']).cumprod()
        
        # Define time periods (in trading days)
        periods = {
            '3Y': 3 * 252,
            '5Y': 5 * 252,
            '10Y': 10 * 252
        }
        
        # Calculate metrics for each stock
        performance_metrics = []
        
        for ticker, data in historical_data.items():
            try:
                # Calculate returns
                data['Daily_Return'] = data['Close'].pct_change()
                data['Cumulative_Return'] = (1 + data['Daily_Return']).cumprod()
                
                metrics_row = {'Ticker': ticker}
                
                # Calculate metrics for each time period
                for period_name, trading_days in periods.items():
                    # Check if we have enough data for this period
                    if len(data) < trading_days:
                        continue
                    
                    # Get data for this period
                    period_data = data.iloc[-trading_days:]
                    period_sp500 = sp500_data.iloc[-trading_days:]
                    
                    if len(period_sp500) < trading_days * 0.8:  # Need at least 80% of expected data
                        continue
                    
                    # Calculate returns for this period
                    stock_return = ((period_data['Close'].iloc[-1] - period_data['Close'].iloc[0]) / period_data['Close'].iloc[0]) * 100
                    sp500_return = ((period_sp500['Close'].iloc[-1] - period_sp500['Close'].iloc[0]) / period_sp500['Close'].iloc[0]) * 100
                    excess_return = stock_return - sp500_return
                    
                    # Add to metrics
                    metrics_row[f'Total_Return_{period_name}'] = stock_return
                    metrics_row[f'SP500_Return_{period_name}'] = sp500_return
                    metrics_row[f'Excess_Return_{period_name}'] = excess_return
                
                # Calculate other metrics using full dataset
                volatility = data['Daily_Return'].std() * np.sqrt(252) * 100
                
                # Sharpe ratio (using 10Y data if available, otherwise full dataset)
                if 'Total_Return_10Y' in metrics_row:
                    risk_free_rate = 3
                    sharpe_ratio = (metrics_row['Total_Return_10Y'] - risk_free_rate) / volatility if volatility > 0 else 0
                else:
                    sharpe_ratio = 0
                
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
                
                # Add general metrics
                metrics_row.update({
                    'Volatility': volatility,
                    'Sharpe_Ratio': sharpe_ratio,
                    'Max_Drawdown': max_drawdown,
                    'Beta': beta,
                    'Final_Price': data['Close'].iloc[-1],
                    'Initial_Price': data['Close'].iloc[0]
                })
                
                # Only add if we have at least one period's data
                if any(key.startswith('Total_Return_') for key in metrics_row.keys()):
                    performance_metrics.append(metrics_row)
                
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
        
        # Add top 20 performing stocks (use best available return column)
        best_return_col = None
        for period in ['Total_Return_10Y', 'Total_Return_5Y', 'Total_Return_3Y']:
            if period in performance_df.columns:
                best_return_col = period
                break
        
        if best_return_col:
            top_20_tickers = performance_df.nlargest(20, best_return_col)['Ticker'].tolist()
        else:
            # Fallback to first 20 tickers if no return columns
            top_20_tickers = performance_df['Ticker'].head(20).tolist()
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
        
        # 2. Multi-Period Performance Comparison
        available_periods = []
        for period in ['Total_Return_3Y', 'Total_Return_5Y', 'Total_Return_10Y']:
            if period in performance_df.columns:
                available_periods.append(period)
        
        if len(available_periods) >= 2:  # Need at least 2 periods for comparison
            # Create multi-period comparison chart
            fig2 = go.Figure()
            
            # Get top 15 stocks for readability (use first available period for sorting)
            sort_column = available_periods[0]  # Use first available period
            top_15_tickers = performance_df.nlargest(15, sort_column)['Ticker'].tolist()
            
            period_mapping = {'Total_Return_3Y': '3-Year', 'Total_Return_5Y': '5-Year', 'Total_Return_10Y': '10-Year'}
            period_labels = [period_mapping[col] for col in available_periods]
            
            for i, ticker in enumerate(top_15_tickers):
                stock_data = performance_df[performance_df['Ticker'] == ticker].iloc[0]
                returns = [stock_data.get(col, 0) for col in available_periods]
                
                fig2.add_trace(go.Scatter(
                    x=period_labels,
                    y=returns,
                    mode='lines+markers',
                    name=ticker,
                    line=dict(width=2),
                    marker=dict(size=8)
                ))
            
            # Add S&P 500 benchmark lines
            sp500_returns = []
            period_days_map = {'Total_Return_3Y': 3*252, 'Total_Return_5Y': 5*252, 'Total_Return_10Y': 10*252}
            for period_col in available_periods:
                period_days = period_days_map[period_col]
                if len(sp500_data) >= period_days:
                    period_sp500 = sp500_data.iloc[-period_days:]
                    sp500_ret = ((period_sp500['Close'].iloc[-1] - period_sp500['Close'].iloc[0]) / period_sp500['Close'].iloc[0]) * 100
                    sp500_returns.append(sp500_ret)
                else:
                    sp500_returns.append(0)
            
            fig2.add_trace(go.Scatter(
                x=period_labels,
                y=sp500_returns,
                mode='lines+markers',
                name='S&P 500',
                line=dict(color='black', width=4, dash='dash'),
                marker=dict(size=10, symbol='diamond')
            ))
            
            fig2.update_layout(
                title="Multi-Period Performance Comparison: Top Power Score Stocks vs S&P 500",
                xaxis_title="Time Period",
                yaxis_title="Total Return (%)",
                height=600,
                hovermode='x unified'
            )
            
            visualizations['multi_period'] = fig2
        
        # 3. Risk-Return Scatter Plot (using 10Y data if available)
        return_col = 'Total_Return_10Y' if 'Total_Return_10Y' in performance_df.columns else 'Total_Return_5Y'
        if return_col in performance_df.columns:
            excess_col = return_col.replace('Total_Return_', 'Excess_Return_')
            
            fig3 = px.scatter(
                performance_df,
                x='Volatility',
                y=return_col,
                color=excess_col if excess_col in performance_df.columns else 'Volatility',
                size='Sharpe_Ratio',
                hover_data=['Ticker'],
                title=f"{return_col.replace('_', '-')} Risk-Return Profile: Power Score Stocks",
                color_continuous_scale='RdYlGn'
            )
            
            # Add S&P 500 benchmark point
            if return_col == 'Total_Return_10Y':
                sp500_return = ((sp500_data['Close'].iloc[-1] - sp500_data['Close'].iloc[0]) / sp500_data['Close'].iloc[0]) * 100
            else:
                period_days = 5 * 252
                period_sp500 = sp500_data.iloc[-period_days:]
                sp500_return = ((period_sp500['Close'].iloc[-1] - period_sp500['Close'].iloc[0]) / period_sp500['Close'].iloc[0]) * 100
            
            sp500_vol = sp500_data['Close'].pct_change().std() * np.sqrt(252) * 100
            
            fig3.add_trace(go.Scatter(
                x=[sp500_vol],
                y=[sp500_return],
                mode='markers',
                marker=dict(color='black', size=15, symbol='diamond'),
                name='S&P 500',
                showlegend=True
            ))
            
            fig3.update_layout(
                xaxis_title="Volatility (% annualized)",
                yaxis_title=f"{return_col.replace('_', '-')} Total Return (%)",
                height=500
            )
            
            visualizations['risk_return'] = fig3
        
        # 4. Excess Returns Distribution (use best available period)
        excess_col = None
        for period in ['10Y', '5Y', '3Y']:
            if f'Excess_Return_{period}' in performance_df.columns:
                excess_col = f'Excess_Return_{period}'
                break
        
        if excess_col:
            fig4 = px.histogram(
                performance_df,
                x=excess_col,
                nbins=20,
                title=f"Distribution of {excess_col.replace('_', '-')} Excess Returns vs S&P 500",
                color_discrete_sequence=['lightblue']
            )
            
            fig4.add_vline(x=0, line_dash="dash", line_color="red", 
                          annotation_text="S&P 500 Benchmark")
            
            fig4.update_layout(
                xaxis_title="Excess Return vs S&P 500 (%)",
                yaxis_title="Number of Stocks",
                height=400
            )
            
            visualizations['excess_returns_dist'] = fig4
        
        # 5. Top Performers Table (use best available return column for sorting)
        return_col = None
        for period in ['Total_Return_10Y', 'Total_Return_5Y', 'Total_Return_3Y']:
            if period in performance_df.columns:
                return_col = period
                break
        
        if return_col:
            # Select columns that exist
            table_columns = ['Ticker']
            for col in ['Total_Return_3Y', 'Total_Return_5Y', 'Total_Return_10Y', 
                       'Excess_Return_3Y', 'Excess_Return_5Y', 'Excess_Return_10Y',
                       'Volatility', 'Sharpe_Ratio', 'Max_Drawdown']:
                if col in performance_df.columns:
                    table_columns.append(col)
            
            top_performers = performance_df.nlargest(20, return_col)[table_columns].round(2)
            visualizations['top_performers_table'] = top_performers
        else:
            # Fallback if no return columns exist - include basic columns
            basic_columns = ['Ticker']
            for col in ['Volatility', 'Sharpe_Ratio', 'Max_Drawdown']:
                if col in performance_df.columns:
                    basic_columns.append(col)
            visualizations['top_performers_table'] = performance_df[basic_columns].head(20).round(2)
        
        # 6. Performance Summary Statistics (adaptive to available data)
        summary_stats = {'Total Stocks Analyzed': len(performance_df)}
        
        # Find best available period for statistics
        for period in ['10Y', '5Y', '3Y']:
            excess_col = f'Excess_Return_{period}'
            return_col = f'Total_Return_{period}'
            
            if excess_col in performance_df.columns and return_col in performance_df.columns:
                summary_stats.update({
                    f'Stocks Outperforming S&P 500 ({period})': len(performance_df[performance_df[excess_col] > 0]),
                    f'Average Excess Return ({period})': performance_df[excess_col].mean(),
                    f'Best Performer ({period})': performance_df.loc[performance_df[return_col].idxmax(), 'Ticker'],
                    f'Best Excess Return ({period})': performance_df[excess_col].max(),
                    f'Median Return ({period})': performance_df[return_col].median(),
                })
                break
        
        if 'Sharpe_Ratio' in performance_df.columns:
            summary_stats['Average Sharpe Ratio'] = performance_df['Sharpe_Ratio'].mean()
        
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