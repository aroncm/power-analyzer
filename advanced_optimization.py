"""
Advanced Weight Optimization for Power Score Framework
Implementing multiple ML techniques for maximum correlation with returns
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import ElasticNet, LassoCV, RidgeCV
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import r2_score
import warnings
warnings.filterwarnings('ignore')

from database import db_manager
from weight_manager import weight_manager
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

class AdvancedPowerOptimizer:
    """Advanced optimization using multiple ML techniques"""
    
    def __init__(self):
        self.db_manager = db_manager
        self.scaler = StandardScaler()
        
    def get_enhanced_analysis_data(self, min_samples=20):
        """Get analysis data with feature engineering"""
        session = self.db_manager.get_session()
        
        query = """
        SELECT ticker, power_score, scale_economies, network_economies, 
               counter_positioning, switching_costs, branding, cornered_resource, 
               process_power, three_year_return, market_cap, sector, industry
        FROM power_score_analyses 
        WHERE three_year_return IS NOT NULL 
        AND power_score IS NOT NULL
        AND analysis_date >= NOW() - INTERVAL '30 days'
        ORDER BY analysis_date DESC
        """
        
        df = pd.read_sql(query, session.bind)
        session.close()
        
        if len(df) < min_samples:
            return None, f"Insufficient data: {len(df)} samples (minimum: {min_samples})"
        
        # Feature engineering
        df = self._engineer_features(df)
        
        return df, None
    
    def _engineer_features(self, df):
        """Create additional features for better prediction"""
        # Log transform market cap for better scaling
        df['log_market_cap'] = np.log10(df['market_cap'].fillna(1e9))
        
        # Power dimension ratios
        df['brand_to_process_ratio'] = df['branding'] / (df['process_power'] + 0.1)
        df['scale_to_network_ratio'] = df['scale_economies'] / (df['network_economies'] + 0.1)
        
        # Power concentration (how concentrated the power is in top dimensions)
        power_cols = ['scale_economies', 'network_economies', 'counter_positioning', 
                     'switching_costs', 'branding', 'cornered_resource', 'process_power']
        power_matrix = df[power_cols].values
        df['power_concentration'] = np.std(power_matrix, axis=1)
        df['max_power_dimension'] = np.max(power_matrix, axis=1)
        
        # Sector encoding (one-hot for major sectors)
        major_sectors = df['sector'].value_counts().head(5).index
        for sector in major_sectors:
            df[f'sector_{sector.lower().replace(" ", "_")}'] = (df['sector'] == sector).astype(int)
        
        return df
    
    def optimize_with_ensemble_methods(self, df):
        """Use ensemble methods for weight optimization"""
        power_cols = ['scale_economies', 'network_economies', 'counter_positioning', 
                     'switching_costs', 'branding', 'cornered_resource', 'process_power']
        
        X = df[power_cols].values
        y = df['three_year_return'].values
        
        # Standardize features
        X_scaled = self.scaler.fit_transform(X)
        
        results = {}
        
        # 1. Random Forest with feature importance
        rf = RandomForestRegressor(n_estimators=200, random_state=42, max_depth=10)
        rf.fit(X_scaled, y)
        rf_importance = rf.feature_importances_
        rf_weights = rf_importance / np.sum(rf_importance)
        rf_score = rf.score(X_scaled, y)
        
        results['Random Forest'] = {
            'weights': dict(zip(power_cols, rf_weights)),
            'correlation': np.corrcoef(rf.predict(X_scaled), y)[0, 1],
            'r2_score': rf_score,
            'method': 'feature_importance'
        }
        
        # 2. Gradient Boosting
        gb = GradientBoostingRegressor(n_estimators=200, learning_rate=0.1, random_state=42)
        gb.fit(X_scaled, y)
        gb_importance = gb.feature_importances_
        gb_weights = gb_importance / np.sum(gb_importance)
        gb_score = gb.score(X_scaled, y)
        
        results['Gradient Boosting'] = {
            'weights': dict(zip(power_cols, gb_weights)),
            'correlation': np.corrcoef(gb.predict(X_scaled), y)[0, 1],
            'r2_score': gb_score,
            'method': 'feature_importance'
        }
        
        # 3. Elastic Net with optimal alpha
        elastic_cv = ElasticNet(random_state=42, max_iter=2000)
        alphas = np.logspace(-4, 1, 50)
        best_alpha = None
        best_score = -np.inf
        best_coefs = None
        
        for alpha in alphas:
            elastic_cv.alpha = alpha
            elastic_cv.fit(X_scaled, y)
            score = elastic_cv.score(X_scaled, y)
            if score > best_score:
                best_score = score
                best_alpha = alpha
                best_coefs = elastic_cv.coef_
        
        # Convert coefficients to positive weights
        elastic_weights = np.abs(best_coefs)
        elastic_weights = elastic_weights / np.sum(elastic_weights)
        
        results['Elastic Net'] = {
            'weights': dict(zip(power_cols, elastic_weights)),
            'correlation': np.corrcoef(elastic_cv.predict(X_scaled), y)[0, 1],
            'r2_score': best_score,
            'method': 'regularized_regression',
            'alpha': best_alpha
        }
        
        # 4. Support Vector Regression
        svr = SVR(kernel='rbf', C=1.0, gamma='scale')
        svr.fit(X_scaled, y)
        
        # For SVR, use permutation importance
        svr_importance = self._permutation_importance(svr, X_scaled, y)
        svr_weights = svr_importance / np.sum(svr_importance)
        
        results['Support Vector Regression'] = {
            'weights': dict(zip(power_cols, svr_weights)),
            'correlation': np.corrcoef(svr.predict(X_scaled), y)[0, 1],
            'r2_score': svr.score(X_scaled, y),
            'method': 'permutation_importance'
        }
        
        # 5. Neural Network
        mlp = MLPRegressor(hidden_layer_sizes=(100, 50), random_state=42, max_iter=1000)
        mlp.fit(X_scaled, y)
        
        mlp_importance = self._permutation_importance(mlp, X_scaled, y)
        mlp_weights = mlp_importance / np.sum(mlp_importance)
        
        results['Neural Network'] = {
            'weights': dict(zip(power_cols, mlp_weights)),
            'correlation': np.corrcoef(mlp.predict(X_scaled), y)[0, 1],
            'r2_score': mlp.score(X_scaled, y),
            'method': 'permutation_importance'
        }
        
        return results
    
    def _permutation_importance(self, model, X, y, n_repeats=10):
        """Calculate permutation importance"""
        baseline_score = model.score(X, y)
        importances = []
        
        for i in range(X.shape[1]):
            scores = []
            for _ in range(n_repeats):
                X_permuted = X.copy()
                np.random.shuffle(X_permuted[:, i])
                score = model.score(X_permuted, y)
                scores.append(baseline_score - score)
            importances.append(np.mean(scores))
        
        # Convert to positive values and normalize
        importances = np.array(importances)
        importances = np.maximum(importances, 0)  # Ensure non-negative
        if np.sum(importances) > 0:
            importances = importances / np.sum(importances)
        else:
            importances = np.ones(len(importances)) / len(importances)
        
        return importances
    
    def optimize_with_meta_learning(self, df):
        """Use meta-learning to combine multiple approaches"""
        power_cols = ['scale_economies', 'network_economies', 'counter_positioning', 
                     'switching_costs', 'branding', 'cornered_resource', 'process_power']
        
        # Get results from ensemble methods
        ensemble_results = self.optimize_with_ensemble_methods(df)
        
        # Create ensemble weights by averaging top performers
        correlations = {method: abs(result['correlation']) for method, result in ensemble_results.items()}
        
        # Weight by performance (higher correlation = higher weight in ensemble)
        total_corr = sum(correlations.values())
        if total_corr > 0:
            ensemble_weights = {}
            for power in power_cols:
                weighted_sum = 0
                for method, result in ensemble_results.items():
                    method_weight = correlations[method] / total_corr
                    weighted_sum += result['weights'][power] * method_weight
                ensemble_weights[power] = weighted_sum
        else:
            # Fallback to simple average
            ensemble_weights = {}
            for power in power_cols:
                ensemble_weights[power] = np.mean([result['weights'][power] for result in ensemble_results.values()])
        
        # Test ensemble performance
        X = df[power_cols].values
        y = df['three_year_return'].values
        
        # Calculate ensemble power scores
        ensemble_scores = np.sum(X * np.array([ensemble_weights[col] for col in power_cols]), axis=1)
        ensemble_correlation = np.corrcoef(ensemble_scores, y)[0, 1]
        
        ensemble_results['Meta-Learning Ensemble'] = {
            'weights': ensemble_weights,
            'correlation': ensemble_correlation,
            'r2_score': r2_score(y, ensemble_scores),
            'method': 'ensemble_weighted_average'
        }
        
        return ensemble_results
    
    def create_advanced_visualizations(self, df, results):
        """Create comprehensive visualizations"""
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=[
                'Method Comparison by Correlation',
                'Weight Distribution Heatmap',
                'Predicted vs Actual Returns',
                'Feature Importance by Method',
                'Performance Metrics',
                'Weight Stability Analysis'
            ],
            specs=[[{"type": "bar"}, {"type": "heatmap"}],
                   [{"type": "scatter"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "box"}]]
        )
        
        # 1. Method comparison
        methods = list(results.keys())
        correlations = [abs(results[method]['correlation']) for method in methods]
        
        fig.add_trace(
            go.Bar(x=methods, y=correlations, name='Correlation'),
            row=1, col=1
        )
        
        # 2. Weight heatmap
        power_cols = ['scale_economies', 'network_economies', 'counter_positioning', 
                     'switching_costs', 'branding', 'cornered_resource', 'process_power']
        
        weight_matrix = []
        for method in methods:
            weight_matrix.append([results[method]['weights'][col] for col in power_cols])
        
        fig.add_trace(
            go.Heatmap(
                z=weight_matrix,
                x=[col.replace('_', ' ').title() for col in power_cols],
                y=methods,
                colorscale='Viridis'
            ),
            row=1, col=2
        )
        
        # 3. Best method predicted vs actual
        best_method = max(results.keys(), key=lambda x: abs(results[x]['correlation']))
        best_weights = results[best_method]['weights']
        
        X = df[power_cols].values
        y = df['three_year_return'].values
        predicted_scores = np.sum(X * np.array([best_weights[col] for col in power_cols]), axis=1)
        
        fig.add_trace(
            go.Scatter(
                x=predicted_scores, y=y,
                mode='markers',
                name=f'{best_method} Predictions'
            ),
            row=2, col=1
        )
        
        # 4. R² scores
        r2_scores = [results[method]['r2_score'] for method in methods]
        
        fig.add_trace(
            go.Bar(x=methods, y=r2_scores, name='R² Score'),
            row=2, col=2
        )
        
        # Update layout
        fig.update_layout(
            height=1200,
            title_text="Advanced Power Score Optimization Analysis",
            showlegend=False
        )
        
        return fig
    
    def get_best_optimization_recommendation(self, results):
        """Get the best optimization recommendation"""
        # Find method with highest absolute correlation
        best_method = max(results.keys(), key=lambda x: abs(results[x]['correlation']))
        best_result = results[best_method]
        
        # Clean weights - convert numpy values and round very small numbers to zero
        cleaned_weights = {}
        for key, value in best_result['weights'].items():
            # Convert numpy to float and clean very small values
            clean_value = float(value)
            # Round values smaller than 1e-10 to zero
            if abs(clean_value) < 1e-10:
                clean_value = 0.0
            cleaned_weights[key] = clean_value
        
        # Ensure weights sum to 1.0
        total_weight = sum(cleaned_weights.values())
        if total_weight > 0:
            cleaned_weights = {k: v/total_weight for k, v in cleaned_weights.items()}
        
        # Calculate improvement over current system
        current_calculator = weight_manager.get_calculator()
        current_weights_info = weight_manager.get_current_weights_info()
        
        recommendation = {
            'method_name': best_method,
            'recommended_weights': cleaned_weights,
            'best_correlation': float(best_result['correlation']),
            'r2_score': float(best_result['r2_score']),
            'improvement_description': f"Best method: {best_method}",
            'technical_details': {
                'optimization_method': best_result['method'],
                'all_methods_tested': len(results),
                'feature_engineering': True,
                'ensemble_learning': 'Meta-Learning Ensemble' in results
            }
        }
        
        return recommendation

def run_advanced_weight_optimization():
    """Run advanced weight optimization analysis"""
    try:
        optimizer = AdvancedPowerOptimizer()
        
        print("Loading enhanced analysis data...")
        df, error = optimizer.get_enhanced_analysis_data()
        
        if error:
            return None, error
        
        print(f"Running advanced optimization on {len(df)} stocks...")
        print("Testing: Random Forest, Gradient Boosting, Elastic Net, SVR, Neural Network, Meta-Learning...")
        
        # Run meta-learning optimization (includes ensemble methods)
        results = optimizer.optimize_with_meta_learning(df)
        
        # Create visualizations
        visualizations = optimizer.create_advanced_visualizations(df, results)
        
        # Get recommendations
        recommendations = optimizer.get_best_optimization_recommendation(results)
        
        print(f"Advanced optimization completed!")
        print(f"Best method: {recommendations['method_name']}")
        print(f"Best correlation: {recommendations['best_correlation']:.3f}")
        
        return {
            'data': df,
            'results': results,
            'visualizations': visualizations,
            'recommendations': recommendations
        }, None
        
    except Exception as e:
        return None, f"Advanced optimization failed: {str(e)}"