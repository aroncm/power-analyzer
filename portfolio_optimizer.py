"""
Optimal Power 50 Portfolio Analysis
Create optimal 10-stock portfolio from top Power Score stocks and compare to Hamilton Strategy Capital
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from database import DatabaseManager
from weight_manager import WeightManager
import json

class PowerPortfolioOptimizer:
    """Create and analyze optimal Power Score portfolio"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.weight_manager = WeightManager()
        
        # Hamilton Strategy Capital major holdings (approximate allocations - normalized to 100%)
        hamilton_raw = {
            'MSFT': 0.12,   # Microsoft
            'AAPL': 0.10,   # Apple
            'GOOGL': 0.09,  # Alphabet
            'AMZN': 0.08,   # Amazon
            'META': 0.07,   # Meta
            'NVDA': 0.06,   # Nvidia
            'TSLA': 0.05,   # Tesla
            'BRK-B': 0.04,  # Berkshire Hathaway
            'JPM': 0.04,    # JPMorgan Chase
            'V': 0.035      # Visa
        }
        
        # Normalize to 100%
        total_weight = sum(hamilton_raw.values())
        self.hamilton_holdings = {ticker: weight/total_weight for ticker, weight in hamilton_raw.items()}
    
    def get_top_power_score_stocks(self, limit=50):
        """Get top Power Score stocks from database"""
        try:
            session = self.db_manager.get_session()
            
            # Get recent analysis results
            from sqlalchemy import text
            query = text("""
            SELECT DISTINCT ON (ticker) ticker, power_score, market_cap, sector
            FROM power_score_analyses 
            WHERE power_score IS NOT NULL
            ORDER BY ticker, analysis_date DESC
            """)
            
            result = session.execute(query).fetchall()
            session.close()
            
            if result:
                stocks = []
                for row in result:
                    stocks.append({
                        'ticker': row[0],
                        'power_score': row[1],
                        'market_cap': row[2] or 1000000000000,  # Default 1T if None
                        'sector': row[3] or 'Technology'
                    })
                
                # Sort by power score and return top stocks
                stocks_sorted = sorted(stocks, key=lambda x: x['power_score'], reverse=True)
                return stocks_sorted[:limit]
            
        except Exception as e:
            print(f"Database error: {e}")
        
        # Fallback to high Power Score stocks
        return self._get_fallback_top_stocks(limit)
    
    def _get_fallback_top_stocks(self, limit):
        """Fallback list of high Power Score stocks"""
        fallback_stocks = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'BRK-B',
            'JPM', 'V', 'MA', 'JNJ', 'UNH', 'HD', 'PG', 'DIS', 'ABBV', 'KO',
            'PEP', 'COST', 'AVGO', 'CRM', 'NFLX', 'ADBE', 'PYPL', 'INTC',
            'CSCO', 'VZ', 'PFE', 'T', 'XOM', 'CVX', 'WMT', 'TMO', 'ABT',
            'DHR', 'LLY', 'MRK', 'NKE', 'UPS', 'HON', 'IBM', 'QCOM', 'TXN',
            'ORCL', 'AMD', 'COP', 'NEE', 'LIN', 'LOW'
        ]
        
        return [{'ticker': ticker, 'power_score': 90, 'market_cap': 500000000000, 'sector': 'Technology'} 
                for ticker in fallback_stocks[:limit]]
    
    def fetch_portfolio_data(self, tickers, years=5):
        """Fetch historical data for portfolio analysis"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years*365)
        
        print(f"Fetching {years}-year data for {len(tickers)} stocks...")
        
        portfolio_data = {}
        failed_tickers = []
        
        for i, ticker in enumerate(tickers, 1):
            print(f"Fetching {ticker} ({i}/{len(tickers)})...")
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty and len(hist) > 500:  # Need at least 2 years of data
                    portfolio_data[ticker] = hist
                else:
                    failed_tickers.append(ticker)
                    
            except Exception as e:
                print(f"Failed to fetch {ticker}: {e}")
                failed_tickers.append(ticker)
        
        if failed_tickers:
            print(f"Failed to fetch data for: {failed_tickers}")
        
        return portfolio_data
    
    def calculate_stock_metrics(self, portfolio_data):
        """Calculate key metrics for portfolio optimization"""
        metrics = {}
        
        for ticker, data in portfolio_data.items():
            # Calculate returns
            data['Daily_Return'] = data['Close'].pct_change()
            
            # 5-year metrics
            total_return_5y = ((data['Close'].iloc[-1] - data['Close'].iloc[0]) / data['Close'].iloc[0]) * 100
            volatility = data['Daily_Return'].std() * np.sqrt(252) * 100  # Annualized
            
            # Sharpe ratio (assuming 3% risk-free rate)
            annual_return = total_return_5y / 5
            sharpe_ratio = (annual_return - 3) / (volatility / 100) if volatility > 0 else 0
            
            # Maximum drawdown
            rolling_max = data['Close'].expanding().max()
            drawdown = ((data['Close'] - rolling_max) / rolling_max) * 100
            max_drawdown = drawdown.min()
            
            metrics[ticker] = {
                'total_return_5y': total_return_5y,
                'annual_return': annual_return,
                'volatility': volatility,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': max_drawdown
            }
        
        return metrics
    
    def optimize_portfolio_weights(self, metrics, top_stocks_info):
        """Create optimal 10-stock portfolio with strategic allocations"""
        
        # Combine metrics with Power Score data
        combined_data = []
        for stock_info in top_stocks_info:
            ticker = stock_info['ticker']
            if ticker in metrics:
                combined_data.append({
                    'ticker': ticker,
                    'power_score': stock_info['power_score'],
                    'market_cap': stock_info['market_cap'],
                    'sector': stock_info['sector'],
                    **metrics[ticker]
                })
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(combined_data)
        
        if df.empty:
            print("No valid data for optimization")
            return None
        
        # Calculate composite score (Power Score + Risk-Adjusted Return)
        df['risk_adjusted_return'] = np.where(df['volatility'] > 0, df['annual_return'] / (df['volatility'] / 100), 0)
        
        # Handle potential division by zero and inf values
        df['risk_adjusted_return'] = df['risk_adjusted_return'].replace([np.inf, -np.inf], 0)
        
        # Normalize components for composite score
        power_norm = df['power_score'] / df['power_score'].max() if df['power_score'].max() > 0 else 0
        risk_adj_norm = df['risk_adjusted_return'] / df['risk_adjusted_return'].max() if df['risk_adjusted_return'].max() > 0 else 0
        return_norm = df['total_return_5y'] / df['total_return_5y'].max() if df['total_return_5y'].max() > 0 else 0
        drawdown_norm = 1 - abs(df['max_drawdown']) / abs(df['max_drawdown']).max() if abs(df['max_drawdown']).max() > 0 else 0
        
        df['composite_score'] = (
            0.4 * power_norm +      # 40% Power Score
            0.3 * risk_adj_norm +   # 30% Risk-adj return
            0.2 * return_norm +     # 20% Total return
            0.1 * drawdown_norm     # 10% Drawdown protection
        )
        
        # Select top 10 stocks
        top_10 = df.nlargest(10, 'composite_score')
        
        # Strategic allocation based on composite score and diversification
        allocations = self._calculate_strategic_allocations(top_10)
        
        # Create portfolio dictionary
        optimal_portfolio = {}
        for i, (idx, row) in enumerate(top_10.iterrows()):
            optimal_portfolio[row['ticker']] = allocations[i]
        
        return {
            'portfolio': optimal_portfolio,
            'top_10_data': top_10,
            'selection_criteria': {
                'power_score_weight': 0.4,
                'risk_adjusted_return_weight': 0.3,
                'total_return_weight': 0.2,
                'drawdown_protection_weight': 0.1
            }
        }
    
    def _calculate_strategic_allocations(self, top_10_df):
        """Calculate strategic allocations for top 10 stocks"""
        
        # Ensure we have exactly 10 stocks
        if len(top_10_df) != 10:
            print(f"Warning: Expected 10 stocks, got {len(top_10_df)}. Using available stocks.")
        
        # Base allocation using composite score
        scores = top_10_df['composite_score'].values
        base_weights = scores / scores.sum()
        
        # Apply strategic constraints
        max_single_position = 0.25  # Max 25% in any single stock
        min_single_position = 0.05  # Min 5% in any single stock
        
        # Adjust weights to meet constraints
        adjusted_weights = np.clip(base_weights, min_single_position, max_single_position)
        
        # Normalize to sum to 1.0
        adjusted_weights = adjusted_weights / adjusted_weights.sum()
        
        # Apply sector diversification (limit tech exposure)
        tech_mask = top_10_df['sector'].str.contains('Technology', na=False)
        tech_total = adjusted_weights[tech_mask].sum() if tech_mask.any() else 0
        
        if tech_total > 0.6:  # Limit tech to 60%
            scale_factor = 0.6 / tech_total
            adjusted_weights[tech_mask] *= scale_factor
            
            # Redistribute excess to non-tech
            non_tech_mask = ~tech_mask
            if non_tech_mask.any():
                remaining = 1.0 - adjusted_weights.sum()
                non_tech_sum = adjusted_weights[non_tech_mask].sum()
                if non_tech_sum > 0:
                    adjusted_weights[non_tech_mask] += remaining * (adjusted_weights[non_tech_mask] / non_tech_sum)
        
        # Final normalization
        adjusted_weights = adjusted_weights / adjusted_weights.sum()
        
        return adjusted_weights
    
    def calculate_portfolio_performance(self, portfolio_weights, portfolio_data):
        """Calculate portfolio performance over time"""
        
        # Get common date range
        common_dates = None
        for ticker, data in portfolio_data.items():
            if ticker in portfolio_weights:
                if common_dates is None:
                    common_dates = data.index
                else:
                    common_dates = common_dates.intersection(data.index)
        
        if common_dates.empty:
            return None
        
        # Calculate portfolio returns
        portfolio_returns = pd.Series(0.0, index=common_dates)
        
        for ticker, weight in portfolio_weights.items():
            if ticker in portfolio_data:
                stock_data = portfolio_data[ticker].loc[common_dates]
                stock_returns = stock_data['Close'].pct_change()
                portfolio_returns += weight * stock_returns
        
        # Calculate cumulative returns
        portfolio_cumulative = (1 + portfolio_returns).cumprod()
        
        # Performance metrics
        total_return = (portfolio_cumulative.iloc[-1] - 1) * 100
        annual_return = ((portfolio_cumulative.iloc[-1]) ** (252 / len(portfolio_returns)) - 1) * 100
        volatility = portfolio_returns.std() * np.sqrt(252) * 100
        sharpe_ratio = (annual_return - 3) / volatility if volatility > 0 else 0
        
        # Maximum drawdown
        rolling_max = portfolio_cumulative.expanding().max()
        drawdown = (portfolio_cumulative - rolling_max) / rolling_max
        max_drawdown = drawdown.min() * 100
        
        return {
            'returns': portfolio_returns,
            'cumulative_returns': portfolio_cumulative,
            'total_return': total_return,
            'annual_return': annual_return,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'dates': common_dates
        }
    
    def create_portfolio_visualizations(self, optimal_perf, hamilton_perf, optimal_portfolio, sp500_perf=None):
        """Create comprehensive portfolio comparison visualizations"""
        
        visualizations = {}
        
        # 1. Portfolio Performance Comparison
        fig1 = go.Figure()
        
        # Optimal Power 50 Portfolio
        fig1.add_trace(go.Scatter(
            x=optimal_perf['dates'],
            y=(optimal_perf['cumulative_returns'] - 1) * 100,
            mode='lines',
            name='Optimal Power 50 Portfolio',
            line=dict(color='#1f77b4', width=3)
        ))
        
        # Hamilton Strategy Capital Portfolio
        fig1.add_trace(go.Scatter(
            x=hamilton_perf['dates'],
            y=(hamilton_perf['cumulative_returns'] - 1) * 100,
            mode='lines',
            name='Hamilton Strategy Capital',
            line=dict(color='#ff7f0e', width=3)
        ))
        
        # S&P 500 benchmark if available
        if sp500_perf:
            fig1.add_trace(go.Scatter(
                x=sp500_perf['dates'],
                y=(sp500_perf['cumulative_returns'] - 1) * 100,
                mode='lines',
                name='S&P 500',
                line=dict(color='gray', width=2, dash='dash')
            ))
        
        fig1.update_layout(
            title="5-Year Portfolio Performance Comparison",
            xaxis_title="Date",
            yaxis_title="Total Return (%)",
            height=500,
            hovermode='x unified'
        )
        
        visualizations['performance_comparison'] = fig1
        
        # 2. Portfolio Allocation Charts
        fig2 = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Optimal Power 50 Portfolio', 'Hamilton Strategy Capital'),
            specs=[[{'type': 'pie'}, {'type': 'pie'}]]
        )
        
        # Optimal portfolio pie chart
        optimal_tickers = list(optimal_portfolio.keys())
        optimal_weights = [optimal_portfolio[ticker] * 100 for ticker in optimal_tickers]
        
        fig2.add_trace(go.Pie(
            labels=optimal_tickers,
            values=optimal_weights,
            name="Optimal Portfolio"
        ), row=1, col=1)
        
        # Hamilton portfolio pie chart
        hamilton_tickers = list(self.hamilton_holdings.keys())
        hamilton_weights = [self.hamilton_holdings[ticker] * 100 for ticker in hamilton_tickers]
        
        fig2.add_trace(go.Pie(
            labels=hamilton_tickers,
            values=hamilton_weights,
            name="Hamilton Portfolio"
        ), row=1, col=2)
        
        fig2.update_layout(
            title="Portfolio Allocations Comparison",
            height=500
        )
        
        visualizations['allocation_comparison'] = fig2
        
        # 3. Risk-Return Comparison
        portfolios_data = {
            'Optimal Power 50': {
                'return': optimal_perf['annual_return'],
                'risk': optimal_perf['volatility'],
                'sharpe': optimal_perf['sharpe_ratio']
            },
            'Hamilton Strategy': {
                'return': hamilton_perf['annual_return'],
                'risk': hamilton_perf['volatility'],
                'sharpe': hamilton_perf['sharpe_ratio']
            }
        }
        
        if sp500_perf:
            portfolios_data['S&P 500'] = {
                'return': sp500_perf['annual_return'],
                'risk': sp500_perf['volatility'],
                'sharpe': sp500_perf['sharpe_ratio']
            }
        
        fig3 = go.Figure()
        
        colors = ['#1f77b4', '#ff7f0e', 'gray']
        for i, (name, data) in enumerate(portfolios_data.items()):
            fig3.add_trace(go.Scatter(
                x=[data['risk']],
                y=[data['return']],
                mode='markers+text',
                text=[name],
                textposition='top center',
                marker=dict(size=15, color=colors[i % len(colors)]),
                name=name,
                showlegend=True
            ))
        
        fig3.update_layout(
            title="Risk-Return Profile Comparison",
            xaxis_title="Volatility (% annualized)",
            yaxis_title="Annual Return (%)",
            height=400
        )
        
        visualizations['risk_return'] = fig3
        
        return visualizations
    
    def run_portfolio_analysis(self, years=5):
        """Run complete portfolio optimization and comparison analysis"""
        
        print("Starting Optimal Power 50 Portfolio Analysis...")
        print("=" * 50)
        
        # Get top Power Score stocks
        top_stocks = self.get_top_power_score_stocks(50)
        top_tickers = [stock['ticker'] for stock in top_stocks]
        
        print(f"Analyzing top {len(top_stocks)} Power Score stocks...")
        
        # Fetch historical data
        portfolio_data = self.fetch_portfolio_data(top_tickers, years)
        
        # Also fetch Hamilton holdings and S&P 500
        hamilton_tickers = list(self.hamilton_holdings.keys())
        hamilton_data = self.fetch_portfolio_data(hamilton_tickers, years)
        
        # Fetch S&P 500
        print("Fetching S&P 500 benchmark...")
        sp500 = yf.Ticker('^GSPC')
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years*365)
        sp500_data = sp500.history(start=start_date, end=end_date)
        
        # Calculate metrics for optimization
        print("Calculating optimization metrics...")
        metrics = self.calculate_stock_metrics(portfolio_data)
        
        # Optimize portfolio
        print("Optimizing portfolio weights...")
        optimization_result = self.optimize_portfolio_weights(metrics, top_stocks)
        
        if not optimization_result:
            print("Portfolio optimization failed")
            return None
        
        optimal_portfolio = optimization_result['portfolio']
        
        print(f"\nOptimal Power 50 Portfolio (10 Holdings):")
        for ticker, weight in optimal_portfolio.items():
            print(f"  {ticker}: {weight*100:.1f}%")
        
        # Calculate portfolio performances
        print("\nCalculating portfolio performances...")
        
        optimal_perf = self.calculate_portfolio_performance(optimal_portfolio, portfolio_data)
        hamilton_perf = self.calculate_portfolio_performance(self.hamilton_holdings, hamilton_data)
        
        # S&P 500 performance
        sp500_returns = sp500_data['Close'].pct_change()
        sp500_cumulative = (1 + sp500_returns).cumprod()
        sp500_perf = {
            'returns': sp500_returns,
            'cumulative_returns': sp500_cumulative,
            'total_return': (sp500_cumulative.iloc[-1] - 1) * 100,
            'annual_return': ((sp500_cumulative.iloc[-1]) ** (252 / len(sp500_returns)) - 1) * 100,
            'volatility': sp500_returns.std() * np.sqrt(252) * 100,
            'sharpe_ratio': ((sp500_cumulative.iloc[-1] ** (252 / len(sp500_returns)) - 1) * 100 - 3) / (sp500_returns.std() * np.sqrt(252) * 100),
            'dates': sp500_data.index
        }
        
        # Create visualizations
        print("Creating visualizations...")
        visualizations = self.create_portfolio_visualizations(
            optimal_perf, hamilton_perf, optimal_portfolio, sp500_perf
        )
        
        # Performance summary
        performance_summary = {
            'optimal_portfolio': {
                'holdings': optimal_portfolio,
                'total_return_5y': optimal_perf['total_return'],
                'annual_return': optimal_perf['annual_return'],
                'volatility': optimal_perf['volatility'],
                'sharpe_ratio': optimal_perf['sharpe_ratio'],
                'max_drawdown': optimal_perf['max_drawdown']
            },
            'hamilton_portfolio': {
                'holdings': self.hamilton_holdings,
                'total_return_5y': hamilton_perf['total_return'],
                'annual_return': hamilton_perf['annual_return'],
                'volatility': hamilton_perf['volatility'],
                'sharpe_ratio': hamilton_perf['sharpe_ratio'],
                'max_drawdown': hamilton_perf['max_drawdown']
            },
            'sp500_benchmark': {
                'total_return_5y': sp500_perf['total_return'],
                'annual_return': sp500_perf['annual_return'],
                'volatility': sp500_perf['volatility'],
                'sharpe_ratio': sp500_perf['sharpe_ratio']
            }
        }
        
        return {
            'optimization_result': optimization_result,
            'performance_summary': performance_summary,
            'visualizations': visualizations,
            'portfolio_data': portfolio_data
        }

def run_portfolio_optimization_analysis():
    """Main function to run portfolio optimization analysis"""
    optimizer = PowerPortfolioOptimizer()
    return optimizer.run_portfolio_analysis()

if __name__ == "__main__":
    result = run_portfolio_optimization_analysis()
    if result:
        print("\n" + "="*50)
        print("PORTFOLIO ANALYSIS COMPLETE")
        print("="*50)
        
        summary = result['performance_summary']
        
        print(f"\nOPTIMAL POWER 50 PORTFOLIO:")
        print(f"  5-Year Return: {summary['optimal_portfolio']['total_return_5y']:.1f}%")
        print(f"  Annual Return: {summary['optimal_portfolio']['annual_return']:.1f}%")
        print(f"  Sharpe Ratio: {summary['optimal_portfolio']['sharpe_ratio']:.2f}")
        
        print(f"\nHAMILTON STRATEGY CAPITAL:")
        print(f"  5-Year Return: {summary['hamilton_portfolio']['total_return_5y']:.1f}%")
        print(f"  Annual Return: {summary['hamilton_portfolio']['annual_return']:.1f}%")
        print(f"  Sharpe Ratio: {summary['hamilton_portfolio']['sharpe_ratio']:.2f}")
        
        excess_return = summary['optimal_portfolio']['total_return_5y'] - summary['hamilton_portfolio']['total_return_5y']
        print(f"\nEXCESS RETURN: {excess_return:+.1f}%")