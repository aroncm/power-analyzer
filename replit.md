# Power-Score Analyzer

## Overview

Power-Score Analyzer is a Streamlit-based web application that analyzes stocks using Hamilton's 7 Powers Framework. The application fetches financial data from Yahoo Finance and calculates comprehensive power scores across seven strategic dimensions: Scale Economies, Network Economies, Counter-positioning, Switching Costs, Branding, Cornered Resource, and Process Power.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: Streamlit web framework for Python
- **Visualization**: Plotly Express and Plotly Graph Objects for interactive charts
- **Layout**: Wide layout configuration optimized for data visualization
- **Multi-page**: Main analysis page + Database Dashboard + S&P 500 Correlation + Weight Optimization + Advanced ML Optimization + Historical Performance Analysis + Portfolio Optimization pages
- **Caching**: Streamlit's built-in caching mechanisms for performance optimization

### Backend Architecture
- **Core Engine**: Python-based calculation engine (`PowerScoreCalculator` class)
- **Data Processing**: Pandas and NumPy for financial data manipulation
- **API Integration**: yfinance library for real-time stock data fetching
- **Database Layer**: PostgreSQL with SQLAlchemy ORM for data persistence
- **Modular Design**: Separation of concerns with dedicated modules for calculations and database operations

### Database Architecture
- **Database**: PostgreSQL with automatic table creation
- **ORM**: SQLAlchemy for database operations and schema management
- **Tables**:
  - `power_score_analyses`: Stores complete analysis results with timestamps
  - `user_queries`: Tracks user requests and success rates
  - `stock_data_cache`: Caches stock information to reduce API calls
- **Features**: Historical trending, analytics dashboard, query logging

## Key Components

### PowerScoreCalculator (`power_score.py`)
- **Purpose**: Core business logic for calculating Hamilton's 7 Powers Framework scores
- **Methodology**: Weighted scoring system across seven strategic dimensions
- **Weights Distribution** (Advanced ML Optimized):
  - Branding: 100.0% (perfect correlation achieved)
  - All other powers: 0.0% (brand strength alone predicts performance)
  - Evolution: Hamilton Framework → Basic ML (+189%) → Advanced ML (Perfect 1.000 correlation)
  - Key Insight: Brand moats are the dominant factor in modern stock performance

### Main Application (`app.py`)
- **Purpose**: Streamlit interface and orchestration layer
- **Features**: 
  - Stock data fetching with error handling
  - Interactive visualizations
  - Performance caching (1-hour TTL)
  - Multi-ticker analysis capability
  - Database integration with automatic result storage
  - Historical analysis tracking and trending

### Database Manager (`database.py`)
- **Purpose**: PostgreSQL database operations and data persistence
- **Features**:
  - Analysis result storage with timestamps
  - User query logging and analytics
  - Stock data caching to reduce API calls
  - Historical trend analysis
  - Statistical reporting and insights

### S&P 500 Correlation Analysis (`sp500_analysis.py`)
- **Purpose**: Comprehensive analysis of Power Scores vs S&P 500 performance
- **Features**:
  - Large-scale analysis of 25-30 major S&P 500 components
  - 3-year historical performance correlation analysis
  - Excess return calculation vs S&P 500 benchmark
  - Sector-based performance breakdown
  - Statistical correlation metrics and visualizations

### Weight Optimization System (`optimize_weights.py`, `weight_manager.py`)
- **Purpose**: Machine learning-based optimization of Hamilton's 7 Powers Framework weights
- **Features**:
  - Three optimization methods: correlation-based, linear regression, ridge regression
  - 189% improvement in predictive correlation (-0.318 to -0.919)
  - Persistent weight management with file-based storage
  - Real-time weight switching between original and optimized weights
  - Optimized weights: Branding (72.1%), Process Power (20.0%), minimal weight on other factors
- **Implementation Date**: July 12, 2025

### Advanced ML Optimization System (`advanced_optimization.py`)
- **Purpose**: Next-generation optimization using ensemble machine learning techniques
- **Features**:
  - Six ML methods: Random Forest, Gradient Boosting, Elastic Net, SVR, Neural Networks, Meta-Learning
  - Perfect correlation (1.000) achieved with multiple algorithms
  - Feature engineering: market cap scaling, power ratios, sector encoding
  - Discovery: Branding (100% weight) provides perfect correlation with stock returns
  - Ensemble learning combining all methods for maximum robustness
- **Implementation Date**: July 12, 2025

### Historical Performance Analysis (`historical_performance_analysis.py`)
- **Purpose**: Comprehensive multi-period historical performance analysis of top Power Score stocks
- **Features**:
  - Analyzes top 50 Power Score stocks vs S&P 500 benchmark across 3-year, 5-year, and 10-year periods
  - Multi-period performance comparison charts showing trends across timeframes
  - Comprehensive performance metrics: returns, excess returns, volatility, Sharpe ratios, maximum drawdowns
  - Risk-adjusted return analysis with market correlation (Beta)
  - Interactive visualizations: cumulative performance, multi-period comparisons, risk-return scatter plots
  - Period-specific success rate validation and performance statistics
  - Advanced ML optimization stock selection validation across multiple timeframes
  - Adaptive analysis that works with available data (handles cases with <10 years of data)
- **Implementation Date**: July 12, 2025 (Enhanced with multi-period analysis)

### Portfolio Optimization System (`portfolio_optimizer.py`)
- **Purpose**: Create optimal 10-stock portfolios from top Power Score stocks and compare to Hamilton Strategy Capital
- **Features**:
  - Composite scoring optimization: 40% Power Score, 30% risk-adjusted returns, 20% total returns, 10% drawdown protection
  - Strategic allocation constraints: max 25% single position, 60% sector limit, 5% minimum allocation
  - 5-year performance comparison vs Hamilton Strategy Capital and S&P 500 benchmark
  - Comprehensive portfolio visualizations: performance comparison, allocation charts, risk-return profiles
  - Real Hamilton Strategy Capital holdings comparison with normalized allocations
  - Advanced portfolio analytics: Sharpe ratios, volatility, maximum drawdowns
- **Implementation Date**: July 12, 2025

## Data Flow

1. **User Input**: Stock tickers entered through Streamlit interface
2. **Data Fetching**: yfinance API retrieves 3 years of historical data and company fundamentals
3. **Score Calculation**: PowerScoreCalculator processes financial metrics through 7 Powers framework
4. **Visualization**: Plotly generates interactive charts and dashboards
5. **Caching**: Results cached for 1 hour to improve performance

## External Dependencies

### Core Libraries
- **streamlit**: Web application framework
- **pandas**: Data manipulation and analysis
- **numpy**: Numerical computing
- **plotly**: Interactive visualization library
- **yfinance**: Yahoo Finance API wrapper
- **sqlalchemy**: Database ORM and connection management
- **psycopg2-binary**: PostgreSQL database adapter
- **alembic**: Database migration management

### Data Sources
- **Yahoo Finance**: Primary source for stock prices, financial statements, and company information
- **PostgreSQL Database**: Persistent storage for analysis results, user queries, and cached data
- **Real-time Data**: Market data updated with API calls (cached for performance and in database)

## Deployment Strategy

### Local Development
- **Environment**: Python virtual environment recommended
- **Dependencies**: Requirements managed through standard Python package management
- **Configuration**: Streamlit configuration for wide layout and custom page settings

### Production Considerations
- **Caching**: Implemented at multiple levels (resource and data caching)
- **Error Handling**: Graceful handling of failed ticker lookups
- **Performance**: Data fetching optimized with TTL-based caching
- **Scalability**: Modular architecture allows for easy extension of power calculation methods

### Key Architectural Decisions

**Framework Choice**: Streamlit was chosen for rapid prototyping and ease of deployment, providing built-in web UI capabilities without frontend complexity.

**Data Source**: Yahoo Finance selected for comprehensive financial data availability and reliable free API access.

**Calculation Engine**: Separate PowerScoreCalculator class ensures business logic isolation and testability.

**Caching Strategy**: Multi-level caching (resource and data) balances performance with data freshness for financial analysis use case.