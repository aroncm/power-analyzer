import yfinance as yf
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from power_score import PowerScoreCalculator
from database import db_manager
from weight_manager import weight_manager
from sp500_companies import get_all_sp500_companies, get_sp500_companies_by_sector

class SP500CorrelationAnalyzer:
    """Analyze correlation between Power Scores and S&P 500 performance"""
    
    def __init__(self):
        self.calculator = weight_manager.get_calculator()
        self.sp500_ticker = '^GSPC'
        
    def get_sp500_data(self, start_date, end_date):
        """Fetch S&P 500 historical data"""
        sp500 = yf.Ticker(self.sp500_ticker)
        return sp500.history(start=start_date, end=end_date)
    
    def get_sp500_components(self, limit=None, sample_mode='full'):
        """Get S&P 500 components for analysis"""
        all_companies = get_all_sp500_companies()
        
        if sample_mode == 'full':
            # Return all 500 companies
            return all_companies
        elif sample_mode == 'representative':
            # Return representative sample from each sector
            sector_companies = get_sp500_companies_by_sector()
            representative = []
            for sector, companies in sector_companies.items():
                # Take top 3-5 companies from each sector
                representative.extend(companies[:5])
            return list(set(representative))  # Remove duplicates
        elif sample_mode == 'major':
            # Return major companies (legacy behavior)
            major_sp500_stocks = [
                'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'TSLA', 'META', 'NVDA', 'BRK-B',
                'UNH', 'JNJ', 'JPM', 'V', 'PG', 'HD', 'CVX', 'MA', 'BAC', 'ABBV',
                'PFE', 'KO', 'AVGO', 'PEP', 'TMO', 'COST', 'DIS', 'ABT', 'ACN',
                'NFLX', 'ADBE', 'CRM', 'VZ', 'DHR', 'NKE', 'TXN', 'BMY', 'QCOM',
                'NEE', 'PM', 'RTX', 'HON', 'UNP', 'T', 'LOW', 'SPGI', 'MDT', 'IBM',
                'INTU', 'CAT', 'AMD'
            ]
            return major_sp500_stocks[:limit] if limit else major_sp500_stocks
        
        # Apply limit if specified
        if limit and len(all_companies) > limit:
            return all_companies[:limit]
        
        return all_companies
    
    def calculate_3year_returns(self, ticker, end_date=None):
        """Calculate 3-year total return for a ticker"""
        if end_date is None:
            end_date = datetime.now()
        start_date = end_date - timedelta(days=3*365)
        
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty or len(hist) < 100:  # Need sufficient data
                return None
                
            start_price = hist['Close'].iloc[0]
            end_price = hist['Close'].iloc[-1]
            
            return ((end_price - start_price) / start_price) * 100
        except:
            return None
    
    def fetch_stock_data_for_analysis(self, ticker):
        """Fetch comprehensive stock data for power score calculation"""
        try:
            stock = yf.Ticker(ticker)
            
            # Get stock info
            info = stock.info
            if not info or 'symbol' not in info:
                return None
                
            # Get historical data for 3 years
            end_date = datetime.now()
            start_date = end_date - timedelta(days=3*365)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                return None
                
            # Get financials
            try:
                financials = stock.financials
                balance_sheet = stock.balance_sheet
            except:
                financials = pd.DataFrame()
                balance_sheet = pd.DataFrame()
            
            return {
                'info': info,
                'history': hist,
                'financials': financials,
                'balance_sheet': balance_sheet
            }
            
        except Exception:
            return None
    
    def run_correlation_analysis(self, stock_limit=None, sample_mode='full'):
        """Run comprehensive correlation analysis with all S&P 500 companies"""
        print("Starting S&P 500 correlation analysis...")
        
        # Get S&P 500 components
        sp500_stocks = self.get_sp500_components(stock_limit, sample_mode)
        
        print(f"Analyzing {len(sp500_stocks)} S&P 500 companies...")
        
        # Get S&P 500 index performance
        end_date = datetime.now()
        start_date = end_date - timedelta(days=3*365)
        sp500_data = self.get_sp500_data(start_date, end_date)
        
        if sp500_data.empty:
            return None
            
        # Calculate S&P 500 3-year return
        sp500_return = ((sp500_data['Close'].iloc[-1] - sp500_data['Close'].iloc[0]) / 
                       sp500_data['Close'].iloc[0]) * 100
        
        # Analyze individual stocks
        analysis_results = []
        successful_count = 0
        
        for i, ticker in enumerate(sp500_stocks):
            print(f"Analyzing {ticker} ({i+1}/{len(sp500_stocks)})...")
            
            # Fetch stock data
            stock_data = self.fetch_stock_data_for_analysis(ticker)
            if not stock_data:
                continue
                
            # Calculate power score
            try:
                power_result = self.calculator.calculate_power_score(ticker, stock_data)
                power_score = power_result['Power_Score']
            except:
                continue
                
            # Calculate 3-year return
            three_year_return = self.calculate_3year_returns(ticker, end_date)
            if three_year_return is None:
                continue
                
            # Calculate excess return vs S&P 500
            excess_return = three_year_return - sp500_return
            
            # Get additional info
            info = stock_data['info']
            
            analysis_results.append({
                'Ticker': ticker,
                'Power_Score': power_score,
                'Three_Year_Return': three_year_return,
                'SP500_Excess_Return': excess_return,
                'Sector': info.get('sector', 'Unknown'),
                'Industry': info.get('industry', 'Unknown'),
                'Market_Cap': info.get('marketCap', 0),
                'Scale_Economies': power_result['Scale_Economies'],
                'Network_Economies': power_result['Network_Economies'],
                'Counter_Positioning': power_result['Counter_Positioning'],
                'Switching_Costs': power_result['Switching_Costs'],
                'Branding': power_result['Branding'],
                'Cornered_Resource': power_result['Cornered_Resource'],
                'Process_Power': power_result['Process_Power'],
                'Power_Bucket': self.get_power_bucket(power_score),
                'Rationale': power_result['Rationale']
            })
            
            successful_count += 1
            
            # Process all companies for comprehensive analysis
            # Removed early break to analyze all 500+ S&P 500 companies
        
        if not analysis_results:
            return None
            
        # Create DataFrame
        df = pd.DataFrame(analysis_results)
        
        # Calculate correlations
        power_return_corr = df['Power_Score'].corr(df['Three_Year_Return'])
        power_excess_corr = df['Power_Score'].corr(df['SP500_Excess_Return'])
        
        # Add S&P 500 benchmark info
        sp500_info = {
            'sp500_return': sp500_return,
            'power_return_correlation': power_return_corr,
            'power_excess_correlation': power_excess_corr,
            'analysis_date': datetime.now(),
            'sample_size': len(df)
        }
        
        return df, sp500_info
    
    def get_power_bucket(self, score):
        """Categorize power scores into buckets"""
        if score > 70:
            return "High"
        elif score >= 40:
            return "Medium"
        else:
            return "Low"
    
    def create_correlation_visualizations(self, df, sp500_info):
        """Create comprehensive visualizations"""
        
        visualizations = {}
        
        # 1. Power Score vs Total Returns
        fig1 = px.scatter(
            df, 
            x='Power_Score', 
            y='Three_Year_Return',
            color='Power_Bucket',
            size='Market_Cap',
            hover_data=['Ticker', 'Sector'],
            title=f"Power Score vs 3-Year Returns (Correlation: {sp500_info['power_return_correlation']:.3f})",
            color_discrete_map={'High': '#00ff00', 'Medium': '#ffaa00', 'Low': '#ff0000'}
        )
        
        # Add S&P 500 benchmark line
        fig1.add_hline(
            y=sp500_info['sp500_return'], 
            line_dash="dash", 
            line_color="blue",
            annotation_text=f"S&P 500 Return: {sp500_info['sp500_return']:.1f}%"
        )
        
        fig1.update_layout(
            xaxis_title="Power Score",
            yaxis_title="3-Year Total Return (%)",
            height=500
        )
        
        visualizations['total_returns'] = fig1
        
        # 2. Power Score vs Excess Returns (vs S&P 500)
        fig2 = px.scatter(
            df,
            x='Power_Score',
            y='SP500_Excess_Return',
            color='Power_Bucket',
            size='Market_Cap',
            hover_data=['Ticker', 'Sector'],
            title=f"Power Score vs Excess Returns vs S&P 500 (Correlation: {sp500_info['power_excess_correlation']:.3f})",
            color_discrete_map={'High': '#00ff00', 'Medium': '#ffaa00', 'Low': '#ff0000'}
        )
        
        fig2.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="S&P 500 Benchmark")
        
        fig2.update_layout(
            xaxis_title="Power Score",
            yaxis_title="Excess Return vs S&P 500 (%)",
            height=500
        )
        
        visualizations['excess_returns'] = fig2
        
        # 3. Power Score Distribution by Performance vs S&P 500
        df['Outperformed_SP500'] = df['SP500_Excess_Return'] > 0
        
        fig3 = px.box(
            df,
            x='Outperformed_SP500',
            y='Power_Score',
            color='Outperformed_SP500',
            title="Power Score Distribution: Outperformers vs Underperformers vs S&P 500"
        )
        
        fig3.update_layout(
            xaxis_title="Outperformed S&P 500",
            yaxis_title="Power Score",
            height=400
        )
        
        visualizations['distribution'] = fig3
        
        # 4. Sector Analysis
        sector_stats = df.groupby('Sector').agg({
            'Power_Score': 'mean',
            'Three_Year_Return': 'mean',
            'SP500_Excess_Return': 'mean',
            'Ticker': 'count'
        }).reset_index()
        
        sector_stats = sector_stats[sector_stats['Ticker'] >= 2]  # Only sectors with 2+ stocks
        
        fig4 = px.scatter(
            sector_stats,
            x='Power_Score',
            y='SP500_Excess_Return',
            size='Ticker',
            hover_data=['Sector'],
            title="Average Power Score vs Average Excess Returns by Sector"
        )
        
        fig4.update_layout(
            xaxis_title="Average Power Score",
            yaxis_title="Average Excess Return vs S&P 500 (%)",
            height=400
        )
        
        visualizations['sector_analysis'] = fig4
        
        return visualizations
    
    def save_analysis_to_database(self, df, sp500_info):
        """Save correlation analysis results to database"""
        try:
            # Save individual stock analyses
            db_manager.save_analysis_results(df)
            
            # Log the correlation analysis query
            db_manager.log_user_query(
                df['Ticker'].tolist(),
                df['Ticker'].tolist(),
                []
            )
            
            print(f"Saved {len(df)} analyses to database")
            
        except Exception as e:
            print(f"Failed to save to database: {e}")

def run_sp500_correlation_analysis(sample_mode='full', stock_limit=None):
    """Main function to run the correlation analysis"""
    analyzer = SP500CorrelationAnalyzer()
    
    # Run analysis with all 500+ S&P 500 companies
    result = analyzer.run_correlation_analysis(stock_limit=stock_limit, sample_mode=sample_mode)
    
    if result is None:
        print("Failed to complete correlation analysis")
        return None, None
        
    df, sp500_info = result
    
    # Create visualizations
    visualizations = analyzer.create_correlation_visualizations(df, sp500_info)
    
    # Save to database
    analyzer.save_analysis_to_database(df, sp500_info)
    
    return df, sp500_info, visualizations