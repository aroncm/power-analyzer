import os
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

# Database setup
DATABASE_URL = os.getenv('DATABASE_URL')
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PowerScoreAnalysis(Base):
    """Store power score analysis results"""
    __tablename__ = "power_score_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True)
    analysis_date = Column(DateTime, default=datetime.utcnow)
    power_score = Column(Float)
    scale_economies = Column(Float)
    network_economies = Column(Float)
    counter_positioning = Column(Float)
    switching_costs = Column(Float)
    branding = Column(Float)
    cornered_resource = Column(Float)
    process_power = Column(Float)
    power_bucket = Column(String)
    three_year_return = Column(Float)
    rationale = Column(Text)
    market_cap = Column(Float)
    sector = Column(String)
    industry = Column(String)

class UserQuery(Base):
    """Track user queries and analysis requests"""
    __tablename__ = "user_queries"
    
    id = Column(Integer, primary_key=True, index=True)
    query_date = Column(DateTime, default=datetime.utcnow)
    tickers_requested = Column(Text)  # JSON string of ticker list
    successful_tickers = Column(Text)  # JSON string of successful tickers
    failed_tickers = Column(Text)  # JSON string of failed tickers
    analysis_count = Column(Integer)

class StockDataCache(Base):
    """Cache stock data to reduce API calls"""
    __tablename__ = "stock_data_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True)
    cache_date = Column(DateTime, default=datetime.utcnow)
    stock_info = Column(Text)  # JSON string of stock info
    market_cap = Column(Float)
    sector = Column(String)
    industry = Column(String)
    operating_margin = Column(Float)
    valid_until = Column(DateTime)  # Cache expiry

class DatabaseManager:
    """Database operations manager"""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
        
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def save_analysis_results(self, results_df):
        """Save power score analysis results to database"""
        session = self.get_session()
        try:
            for _, row in results_df.iterrows():
                analysis = PowerScoreAnalysis(
                    ticker=row['Ticker'],
                    power_score=row['Power_Score'],
                    scale_economies=row['Scale_Economies'],
                    network_economies=row['Network_Economies'],
                    counter_positioning=row['Counter_Positioning'],
                    switching_costs=row['Switching_Costs'],
                    branding=row['Branding'],
                    cornered_resource=row['Cornered_Resource'],
                    process_power=row['Process_Power'],
                    power_bucket=row['Power_Bucket'],
                    three_year_return=row.get('3Y_Total_Return', 0),
                    rationale=row['Rationale'],
                    sector=row.get('Sector', ''),
                    industry=row.get('Industry', ''),
                    market_cap=row.get('Market_Cap', 0)
                )
                session.add(analysis)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def log_user_query(self, tickers_requested, successful_tickers, failed_tickers):
        """Log user query for analytics"""
        session = self.get_session()
        try:
            query = UserQuery(
                tickers_requested=json.dumps(tickers_requested),
                successful_tickers=json.dumps(successful_tickers),
                failed_tickers=json.dumps(failed_tickers),
                analysis_count=len(successful_tickers)
            )
            session.add(query)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_historical_analysis(self, ticker, days=30):
        """Get historical analysis for a ticker"""
        session = self.get_session()
        try:
            from sqlalchemy import and_
            cutoff_date = datetime.utcnow() - pd.Timedelta(days=days)
            
            analyses = session.query(PowerScoreAnalysis).filter(
                and_(
                    PowerScoreAnalysis.ticker == ticker,
                    PowerScoreAnalysis.analysis_date >= cutoff_date
                )
            ).order_by(PowerScoreAnalysis.analysis_date.desc()).all()
            
            return analyses
        finally:
            session.close()
    
    def get_analysis_stats(self):
        """Get overall analysis statistics"""
        session = self.get_session()
        try:
            # Get total analyses count
            total_analyses = session.query(PowerScoreAnalysis).count()
            
            # Get unique tickers analyzed
            unique_tickers = session.query(PowerScoreAnalysis.ticker).distinct().count()
            
            # Get average power score
            avg_power_score = session.query(PowerScoreAnalysis.power_score).filter(
                PowerScoreAnalysis.power_score.isnot(None)
            ).all()
            
            if avg_power_score:
                avg_score = sum(score[0] for score in avg_power_score) / len(avg_power_score)
            else:
                avg_score = 0
            
            # Get recent queries count
            recent_queries = session.query(UserQuery).filter(
                UserQuery.query_date >= datetime.utcnow() - pd.Timedelta(days=7)
            ).count()
            
            return {
                'total_analyses': total_analyses,
                'unique_tickers': unique_tickers,
                'avg_power_score': avg_score,
                'recent_queries': recent_queries
            }
        finally:
            session.close()
    
    def cache_stock_data(self, ticker, stock_info, valid_hours=24):
        """Cache stock data to reduce API calls"""
        session = self.get_session()
        try:
            # Remove old cache entry if exists
            session.query(StockDataCache).filter(StockDataCache.ticker == ticker).delete()
            
            valid_until = datetime.utcnow() + pd.Timedelta(hours=valid_hours)
            
            cache_entry = StockDataCache(
                ticker=ticker,
                stock_info=json.dumps(stock_info, default=str),
                market_cap=stock_info.get('marketCap', 0),
                sector=stock_info.get('sector', ''),
                industry=stock_info.get('industry', ''),
                operating_margin=stock_info.get('operatingMargins', 0),
                valid_until=valid_until
            )
            session.add(cache_entry)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_cached_stock_data(self, ticker):
        """Get cached stock data if valid"""
        session = self.get_session()
        try:
            cache_entry = session.query(StockDataCache).filter(
                and_(
                    StockDataCache.ticker == ticker,
                    StockDataCache.valid_until > datetime.utcnow()
                )
            ).first()
            
            if cache_entry:
                return json.loads(cache_entry.stock_info)
            return None
        finally:
            session.close()

# Global database manager instance
db_manager = DatabaseManager()