import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db_manager

st.set_page_config(
    page_title="Database Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Database Dashboard")
st.markdown("*Analytics and insights from stored power score analyses*")

# Refresh data button
if st.button("🔄 Refresh Data", type="secondary"):
    st.rerun()

try:
    # Get overall statistics
    stats = db_manager.get_analysis_stats()
    
    # Overview metrics
    st.markdown("## 📈 Overview")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Analyses", stats['total_analyses'])
    with col2:
        st.metric("Unique Stocks", stats['unique_tickers'])
    with col3:
        if stats['avg_power_score'] > 0:
            st.metric("Average Power Score", f"{stats['avg_power_score']:.1f}")
        else:
            st.metric("Average Power Score", "No data")
    with col4:
        st.metric("Recent Queries (7d)", stats['recent_queries'])
    
    # Get recent analyses
    session = db_manager.get_session()
    try:
        from database import PowerScoreAnalysis, UserQuery
        from sqlalchemy import desc
        
        # Recent analyses table
        st.markdown("## 📋 Recent Analyses")
        recent_analyses = session.query(PowerScoreAnalysis).order_by(
            desc(PowerScoreAnalysis.analysis_date)
        ).limit(20).all()
        
        if recent_analyses:
            analyses_data = []
            for analysis in recent_analyses:
                analyses_data.append({
                    'Date': analysis.analysis_date.strftime('%Y-%m-%d %H:%M'),
                    'Ticker': analysis.ticker,
                    'Power Score': f"{analysis.power_score:.1f}",
                    'Bucket': analysis.power_bucket,
                    'Sector': analysis.sector,
                    'Industry': analysis.industry,
                    '3Y Return': f"{analysis.three_year_return:.1f}%" if analysis.three_year_return else "N/A",
                    'Key Powers': analysis.rationale
                })
            
            df = pd.DataFrame(analyses_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No analyses found. Start analyzing stocks to see data here!")
        
        # Charts section
        if recent_analyses:
            st.markdown("## 📊 Analytics")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Power Score Distribution")
                
                # Power score histogram
                scores = [a.power_score for a in recent_analyses if a.power_score]
                if scores:
                    fig = px.histogram(
                        x=scores,
                        nbins=20,
                        title="Distribution of Power Scores",
                        labels={'x': 'Power Score', 'y': 'Count'}
                    )
                    fig.update_layout(height=400)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No power score data available")
            
            with col2:
                st.subheader("Analysis by Sector")
                
                # Sector breakdown
                sector_data = {}
                for analysis in recent_analyses:
                    sector = analysis.sector or 'Unknown'
                    if sector not in sector_data:
                        sector_data[sector] = {'count': 0, 'avg_score': 0, 'scores': []}
                    sector_data[sector]['count'] += 1
                    if analysis.power_score:
                        sector_data[sector]['scores'].append(analysis.power_score)
                
                # Calculate averages
                for sector in sector_data:
                    scores = sector_data[sector]['scores']
                    if scores:
                        sector_data[sector]['avg_score'] = sum(scores) / len(scores)
                
                if sector_data:
                    sector_df = pd.DataFrame([
                        {
                            'Sector': sector,
                            'Count': data['count'],
                            'Avg Score': data['avg_score']
                        }
                        for sector, data in sector_data.items()
                        if data['avg_score'] > 0
                    ])
                    
                    if not sector_df.empty:
                        fig = px.bar(
                            sector_df,
                            x='Sector',
                            y='Avg Score',
                            title="Average Power Score by Sector",
                            hover_data=['Count']
                        )
                        fig.update_layout(height=400)
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No sector data with scores available")
                else:
                    st.info("No sector data available")
            
            # Power Score vs Returns scatter (if return data exists)
            st.markdown("## 🎯 Power Score vs Returns Analysis")
            
            returns_data = [(a.power_score, a.three_year_return, a.ticker, a.power_bucket) 
                           for a in recent_analyses 
                           if a.power_score and a.three_year_return]
            
            if returns_data and len(returns_data) > 1:
                returns_df = pd.DataFrame(returns_data, 
                                        columns=['Power_Score', '3Y_Return', 'Ticker', 'Bucket'])
                
                fig = px.scatter(
                    returns_df,
                    x='Power_Score',
                    y='3Y_Return',
                    color='Bucket',
                    hover_data=['Ticker'],
                    title="Power Score vs 3-Year Returns Correlation",
                    color_discrete_map={
                        'High': '#00ff00',
                        'Medium': '#ffaa00',
                        'Low': '#ff0000'
                    }
                )
                
                # Add correlation line
                correlation = returns_df['Power_Score'].corr(returns_df['3Y_Return'])
                fig.add_annotation(
                    text=f"Correlation: {correlation:.3f}",
                    xref="paper", yref="paper",
                    x=0.02, y=0.98,
                    showarrow=False,
                    font=dict(size=14, color="black"),
                    bgcolor="white",
                    bordercolor="black",
                    borderwidth=1
                )
                
                fig.update_layout(height=500)
                st.plotly_chart(fig, use_container_width=True)
                
                # Show correlation insight
                if abs(correlation) > 0.3:
                    if correlation > 0:
                        st.success(f"🟢 Positive correlation ({correlation:.3f}) detected between Power Score and returns")
                    else:
                        st.error(f"🔴 Negative correlation ({correlation:.3f}) detected between Power Score and returns")
                else:
                    st.info(f"🟡 Weak correlation ({correlation:.3f}) between Power Score and returns")
            else:
                st.info("Need more analyses with return data to show correlation")
        
        # Query history
        st.markdown("## 🔍 Query History")
        recent_queries = session.query(UserQuery).order_by(
            desc(UserQuery.query_date)
        ).limit(10).all()
        
        if recent_queries:
            import json
            query_data = []
            for query in recent_queries:
                try:
                    requested = json.loads(query.tickers_requested)
                    successful = json.loads(query.successful_tickers)
                    failed = json.loads(query.failed_tickers) if query.failed_tickers else []
                    
                    query_data.append({
                        'Date': query.query_date.strftime('%Y-%m-%d %H:%M'),
                        'Requested': ', '.join(requested),
                        'Successful': ', '.join(successful),
                        'Failed': ', '.join(failed) if failed else 'None',
                        'Success Rate': f"{len(successful)/len(requested)*100:.0f}%" if requested else "0%"
                    })
                except:
                    continue
            
            if query_data:
                query_df = pd.DataFrame(query_data)
                st.dataframe(query_df, use_container_width=True, hide_index=True)
            else:
                st.info("No valid query history found")
        else:
            st.info("No queries recorded yet")
    
    finally:
        session.close()

except Exception as e:
    st.error(f"Database connection error: {e}")
    st.info("Make sure the database is properly initialized and running.")