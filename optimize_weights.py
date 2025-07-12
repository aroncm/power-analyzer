import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import r2_score, mean_absolute_error
import plotly.express as px
import plotly.graph_objects as go
from database import db_manager
from power_score import PowerScoreCalculator
import warnings
warnings.filterwarnings('ignore')

class PowerScoreOptimizer:
    """Optimize Power Score weights based on correlation analysis results"""
    
    def __init__(self):
        self.current_weights = {
            'scale': 0.15,
            'network': 0.20,
            'counter': 0.10,
            'switching': 0.15,
            'brand': 0.10,
            'corner': 0.10,
            'process': 0.20
        }
        
        self.power_columns = [
            'Scale_Economies', 'Network_Economies', 'Counter_Positioning',
            'Switching_Costs', 'Branding', 'Cornered_Resource', 'Process_Power'
        ]
        
    def get_analysis_data(self, min_samples=20):
        """Get analysis data from database"""
        session = db_manager.get_session()
        try:
            from database import PowerScoreAnalysis
            from sqlalchemy import and_
            
            # Get analyses with return data
            analyses = session.query(PowerScoreAnalysis).filter(
                and_(
                    PowerScoreAnalysis.three_year_return.isnot(None),
                    PowerScoreAnalysis.power_score.isnot(None),
                    PowerScoreAnalysis.scale_economies.isnot(None),
                    PowerScoreAnalysis.network_economies.isnot(None),
                    PowerScoreAnalysis.counter_positioning.isnot(None),
                    PowerScoreAnalysis.switching_costs.isnot(None),
                    PowerScoreAnalysis.branding.isnot(None),
                    PowerScoreAnalysis.cornered_resource.isnot(None),
                    PowerScoreAnalysis.process_power.isnot(None)
                )
            ).all()
            
            if len(analyses) < min_samples:
                return None, f"Need at least {min_samples} samples, found {len(analyses)}"
            
            # Convert to DataFrame
            data = []
            for analysis in analyses:
                data.append({
                    'Ticker': analysis.ticker,
                    'Scale_Economies': analysis.scale_economies,
                    'Network_Economies': analysis.network_economies,
                    'Counter_Positioning': analysis.counter_positioning,
                    'Switching_Costs': analysis.switching_costs,
                    'Branding': analysis.branding,
                    'Cornered_Resource': analysis.cornered_resource,
                    'Process_Power': analysis.process_power,
                    'Power_Score': analysis.power_score,
                    'Three_Year_Return': analysis.three_year_return,
                    'Sector': analysis.sector
                })
            
            df = pd.DataFrame(data)
            return df, None
            
        finally:
            session.close()
    
    def calculate_individual_correlations(self, df):
        """Calculate correlation of each power dimension with returns"""
        correlations = {}
        
        for power in self.power_columns:
            if power in df.columns:
                corr = df[power].corr(df['Three_Year_Return'])
                correlations[power] = corr if not pd.isna(corr) else 0
        
        return correlations
    
    def optimize_weights_linear_regression(self, df):
        """Use linear regression to find optimal weights"""
        
        # Prepare features (individual power scores)
        X = df[self.power_columns].fillna(0)
        y = df['Three_Year_Return']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)
        
        # Fit linear regression
        lr_model = LinearRegression()
        lr_model.fit(X_train, y_train)
        
        # Get coefficients (these represent the importance of each power)
        coefficients = lr_model.coef_
        
        # Convert to positive weights and normalize
        abs_coefficients = np.abs(coefficients)
        normalized_weights = abs_coefficients / abs_coefficients.sum()
        
        # Create weight dictionary
        optimized_weights = {}
        weight_names = ['scale', 'network', 'counter', 'switching', 'brand', 'corner', 'process']
        
        for i, weight_name in enumerate(weight_names):
            optimized_weights[weight_name] = float(normalized_weights[i])
        
        # Calculate performance metrics
        y_pred_train = lr_model.predict(X_train)
        y_pred_test = lr_model.predict(X_test)
        
        train_r2 = r2_score(y_train, y_pred_train)
        test_r2 = r2_score(y_test, y_pred_test)
        
        return optimized_weights, {
            'train_r2': train_r2,
            'test_r2': test_r2,
            'coefficients': coefficients,
            'model': lr_model
        }
    
    def optimize_weights_correlation_based(self, df):
        """Optimize weights based on individual correlations with returns"""
        
        correlations = self.calculate_individual_correlations(df)
        
        # Use absolute correlation values as weights
        abs_correlations = {k: abs(v) for k, v in correlations.items()}
        
        # Normalize to sum to 1
        total_correlation = sum(abs_correlations.values())
        if total_correlation == 0:
            return self.current_weights, correlations
        
        # Map to weight names
        weight_mapping = {
            'Scale_Economies': 'scale',
            'Network_Economies': 'network', 
            'Counter_Positioning': 'counter',
            'Switching_Costs': 'switching',
            'Branding': 'brand',
            'Cornered_Resource': 'corner',
            'Process_Power': 'process'
        }
        
        optimized_weights = {}
        for power, corr in abs_correlations.items():
            weight_name = weight_mapping.get(power, power.lower())
            optimized_weights[weight_name] = corr / total_correlation
        
        return optimized_weights, correlations
    
    def optimize_weights_ridge_regression(self, df):
        """Use Ridge regression for more stable weight optimization"""
        
        X = df[self.power_columns].fillna(0)
        y = df['Three_Year_Return']
        
        # Use cross-validation to find best alpha
        alphas = [0.1, 1.0, 10.0, 100.0]
        best_alpha = 1.0
        best_score = -np.inf
        
        for alpha in alphas:
            ridge = Ridge(alpha=alpha)
            scores = cross_val_score(ridge, X, y, cv=5, scoring='r2')
            avg_score = scores.mean()
            if avg_score > best_score:
                best_score = avg_score
                best_alpha = alpha
        
        # Fit final model
        ridge_model = Ridge(alpha=best_alpha)
        ridge_model.fit(X, y)
        
        # Get coefficients and normalize
        coefficients = ridge_model.coef_
        abs_coefficients = np.abs(coefficients)
        normalized_weights = abs_coefficients / abs_coefficients.sum()
        
        # Create weight dictionary
        optimized_weights = {}
        weight_names = ['scale', 'network', 'counter', 'switching', 'brand', 'corner', 'process']
        
        for i, weight_name in enumerate(weight_names):
            optimized_weights[weight_name] = float(normalized_weights[i])
        
        return optimized_weights, {
            'best_alpha': best_alpha,
            'cross_val_score': best_score,
            'coefficients': coefficients,
            'model': ridge_model
        }
    
    def calculate_new_power_scores(self, df, new_weights):
        """Calculate power scores with new weights"""
        
        new_scores = []
        
        for _, row in df.iterrows():
            # Calculate new composite score
            composite_score = (
                (row['Scale_Economies'] / 5) * new_weights['scale'] +
                (row['Network_Economies'] / 5) * new_weights['network'] +
                (row['Counter_Positioning'] / 5) * new_weights['counter'] +
                (row['Switching_Costs'] / 5) * new_weights['switching'] +
                (row['Branding'] / 5) * new_weights['brand'] +
                (row['Cornered_Resource'] / 5) * new_weights['corner'] +
                (row['Process_Power'] / 5) * new_weights['process']
            )
            
            # Apply zero penalty
            zero_count = sum(1 for col in self.power_columns if row[col] == 0)
            composite_score -= 0.02 * zero_count
            
            # Scale to 0-100
            new_power_score = max(0, composite_score * 100)
            new_scores.append(new_power_score)
        
        return new_scores
    
    def compare_weight_systems(self, df):
        """Compare different weight optimization approaches"""
        
        results = {}
        
        # Current system correlation
        current_corr = df['Power_Score'].corr(df['Three_Year_Return'])
        results['current'] = {
            'weights': self.current_weights,
            'correlation': current_corr,
            'method': 'Original Hamilton Framework'
        }
        
        # Correlation-based optimization
        corr_weights, correlations = self.optimize_weights_correlation_based(df)
        new_scores_corr = self.calculate_new_power_scores(df, corr_weights)
        corr_based_correlation = pd.Series(new_scores_corr).corr(df['Three_Year_Return'])
        
        results['correlation_based'] = {
            'weights': corr_weights,
            'correlation': corr_based_correlation,
            'method': 'Correlation-Based Weighting',
            'individual_correlations': correlations
        }
        
        # Linear regression optimization
        if len(df) > 10:  # Need sufficient data for train/test split
            lr_weights, lr_metrics = self.optimize_weights_linear_regression(df)
            new_scores_lr = self.calculate_new_power_scores(df, lr_weights)
            lr_correlation = pd.Series(new_scores_lr).corr(df['Three_Year_Return'])
            
            results['linear_regression'] = {
                'weights': lr_weights,
                'correlation': lr_correlation,
                'method': 'Linear Regression Optimization',
                'metrics': lr_metrics
            }
        
        # Ridge regression optimization
        if len(df) > 15:
            ridge_weights, ridge_metrics = self.optimize_weights_ridge_regression(df)
            new_scores_ridge = self.calculate_new_power_scores(df, ridge_weights)
            ridge_correlation = pd.Series(new_scores_ridge).corr(df['Three_Year_Return'])
            
            results['ridge_regression'] = {
                'weights': ridge_weights,
                'correlation': ridge_correlation,
                'method': 'Ridge Regression Optimization',
                'metrics': ridge_metrics
            }
        
        return results
    
    def create_optimization_visualizations(self, df, results):
        """Create visualizations comparing weight systems"""
        
        visualizations = {}
        
        # 1. Weight comparison chart
        methods = list(results.keys())
        weight_names = ['scale', 'network', 'counter', 'switching', 'brand', 'corner', 'process']
        
        weight_comparison_data = []
        for method in methods:
            weights = results[method]['weights']
            for weight_name in weight_names:
                weight_comparison_data.append({
                    'Method': results[method]['method'],
                    'Power_Dimension': weight_name.title(),
                    'Weight': weights.get(weight_name, 0)
                })
        
        weight_df = pd.DataFrame(weight_comparison_data)
        
        fig1 = px.bar(
            weight_df,
            x='Power_Dimension',
            y='Weight',
            color='Method',
            barmode='group',
            title="Weight Comparison Across Optimization Methods"
        )
        fig1.update_layout(height=400)
        visualizations['weight_comparison'] = fig1
        
        # 2. Correlation performance comparison
        correlation_data = []
        for method, data in results.items():
            correlation_data.append({
                'Method': data['method'],
                'Correlation': data['correlation']
            })
        
        corr_df = pd.DataFrame(correlation_data)
        
        fig2 = px.bar(
            corr_df,
            x='Method',
            y='Correlation',
            title="Correlation with Returns by Optimization Method",
            color='Correlation',
            color_continuous_scale='RdYlGn'
        )
        fig2.update_layout(height=400)
        visualizations['correlation_comparison'] = fig2
        
        # 3. Scatter plot with best method
        best_method = max(results.keys(), key=lambda k: abs(results[k]['correlation']))
        best_weights = results[best_method]['weights']
        new_scores = self.calculate_new_power_scores(df, best_weights)
        
        scatter_df = df.copy()
        scatter_df['Optimized_Power_Score'] = new_scores
        
        fig3 = go.Figure()
        
        # Original scores
        fig3.add_trace(go.Scatter(
            x=df['Power_Score'],
            y=df['Three_Year_Return'],
            mode='markers',
            name=f'Original (r={results["current"]["correlation"]:.3f})',
            marker=dict(color='blue', size=8)
        ))
        
        # Optimized scores
        fig3.add_trace(go.Scatter(
            x=new_scores,
            y=df['Three_Year_Return'],
            mode='markers',
            name=f'Optimized (r={results[best_method]["correlation"]:.3f})',
            marker=dict(color='red', size=8)
        ))
        
        fig3.update_layout(
            title=f"Original vs Optimized Power Scores ({results[best_method]['method']})",
            xaxis_title="Power Score",
            yaxis_title="3-Year Return (%)",
            height=500
        )
        
        visualizations['score_comparison'] = fig3
        
        return visualizations
    
    def get_optimization_recommendations(self, results):
        """Generate recommendations based on optimization results"""
        
        # Find best performing method
        best_method = max(results.keys(), key=lambda k: abs(results[k]['correlation']))
        best_result = results[best_method]
        
        current_corr = results['current']['correlation']
        best_corr = best_result['correlation']
        
        improvement = abs(best_corr) - abs(current_corr)
        improvement_pct = (improvement / abs(current_corr)) * 100 if current_corr != 0 else 0
        
        recommendations = {
            'best_method': best_method,
            'best_correlation': best_corr,
            'current_correlation': current_corr,
            'improvement': improvement,
            'improvement_percentage': improvement_pct,
            'recommended_weights': best_result['weights'],
            'method_name': best_result['method']
        }
        
        return recommendations

def run_weight_optimization_analysis():
    """Main function to run weight optimization analysis"""
    
    optimizer = PowerScoreOptimizer()
    
    # Get data from database
    df, error = optimizer.get_analysis_data()
    
    if error:
        return None, error
    
    print(f"Analyzing {len(df)} stocks for weight optimization...")
    
    # Compare different weight systems
    results = optimizer.compare_weight_systems(df)
    
    # Create visualizations
    visualizations = optimizer.create_optimization_visualizations(df, results)
    
    # Get recommendations
    recommendations = optimizer.get_optimization_recommendations(results)
    
    return {
        'data': df,
        'results': results,
        'visualizations': visualizations,
        'recommendations': recommendations
    }, None