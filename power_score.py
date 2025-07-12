import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf

class PowerScoreCalculator:
    """
    Calculator for Hamilton's 7 Powers Framework scores
    """
    
    def __init__(self, custom_weights=None):
        # Weights for each power (must sum to 1.0)
        if custom_weights:
            self.weights = custom_weights
        else:
            # Original Hamilton Framework weights
            self.weights = {
                'scale': 0.15,
                'network': 0.20,
                'counter': 0.10,
                'switching': 0.15,
                'brand': 0.10,
                'corner': 0.10,
                'process': 0.20
            }
    
    def update_weights(self, new_weights):
        """Update the weights used for power score calculation"""
        # Validate that weights sum to approximately 1.0
        total_weight = sum(new_weights.values())
        if abs(total_weight - 1.0) > 0.01:
            # Normalize weights if they don't sum to 1
            normalized_weights = {k: v/total_weight for k, v in new_weights.items()}
            self.weights = normalized_weights
        else:
            self.weights = new_weights.copy()
    
    def calculate_power_score(self, ticker, stock_data):
        """
        Calculate comprehensive power score for a given ticker
        
        Args:
            ticker (str): Stock ticker symbol
            stock_data (dict): Dictionary containing stock info, history, financials, etc.
        
        Returns:
            dict: Complete power score breakdown
        """
        info = stock_data['info']
        history = stock_data['history']
        financials = stock_data.get('financials', pd.DataFrame())
        
        # Calculate individual power scores
        scale_score = self._calculate_scale_economies(info, financials)
        network_score = self._calculate_network_economies(info)
        counter_score = self._calculate_counter_positioning(info, financials)
        switching_score = self._calculate_switching_costs(info)
        brand_score = self._calculate_branding(info)
        corner_score = self._calculate_cornered_resource(info)
        process_score = self._calculate_process_power(history)
        
        # Store individual scores
        scores = {
            'Scale_Economies': scale_score,
            'Network_Economies': network_score,
            'Counter_Positioning': counter_score,
            'Switching_Costs': switching_score,
            'Branding': brand_score,
            'Cornered_Resource': corner_score,
            'Process_Power': process_score
        }
        
        # Ensure all scores are valid numbers
        for key, score in scores.items():
            if pd.isna(score) or not np.isfinite(score):
                scores[key] = 1  # Default to low score if invalid
        
        # Recalculate individual scores after validation
        scale_score = scores['Scale_Economies']
        network_score = scores['Network_Economies']
        counter_score = scores['Counter_Positioning']
        switching_score = scores['Switching_Costs']
        brand_score = scores['Branding']
        corner_score = scores['Cornered_Resource']
        process_score = scores['Process_Power']
        
        # Calculate composite score using flexible key mapping
        weight_keys = {
            'scale': ['scale', 'scale_economies'],
            'network': ['network', 'network_economies'], 
            'counter': ['counter', 'counter_positioning'],
            'switching': ['switching', 'switching_costs'],
            'brand': ['brand', 'branding'],
            'corner': ['corner', 'cornered_resource'],
            'process': ['process', 'process_power']
        }
        
        # Get weights using flexible key matching
        def get_weight(component):
            for key in weight_keys[component]:
                if key in self.weights:
                    return self.weights[key]
            return 0.0  # Default if not found
        
        composite_score = (
            (scale_score / 5) * get_weight('scale') +
            (network_score / 5) * get_weight('network') +
            (counter_score / 5) * get_weight('counter') +
            (switching_score / 5) * get_weight('switching') +
            (brand_score / 5) * get_weight('brand') +
            (corner_score / 5) * get_weight('corner') +
            (process_score / 5) * get_weight('process')
        )
        
        # Apply penalty for zero scores
        zero_count = sum(1 for score in scores.values() if score == 0)
        composite_score -= 0.02 * zero_count
        
        # Scale to 0-100
        power_score = max(0, composite_score * 100)
        
        # Generate rationale
        rationale = self._generate_rationale(scores)
        
        return {
            'Ticker': ticker,
            'Power_Score': power_score,
            **scores,
            'Rationale': rationale
        }
    
    def _calculate_scale_economies(self, info, financials):
        """
        Scale Economies: Based on operating margin
        0-5% margin = 0, 30% margin = 5
        """
        try:
            # Try to get operating margin from info
            operating_margin = info.get('operatingMargins')
            
            if operating_margin is None and not financials.empty:
                # Calculate from financials if available
                try:
                    # Get most recent year data
                    if len(financials.columns) > 0:
                        latest_col = financials.columns[0]
                        operating_income = financials.loc['Operating Income', latest_col] if 'Operating Income' in financials.index else None
                        total_revenue = financials.loc['Total Revenue', latest_col] if 'Total Revenue' in financials.index else None
                        
                        if operating_income is not None and total_revenue is not None and total_revenue != 0:
                            operating_margin = operating_income / total_revenue
                except:
                    pass
            
            if operating_margin is None:
                return 1  # Default low score if no data
            
            # Convert to percentage if needed
            if operating_margin > 1:
                operating_margin = operating_margin / 100
            
            # Scale: 0-5% = 0 points, 30% = 5 points
            if operating_margin <= 0.05:
                return 0
            elif operating_margin >= 0.30:
                return 5
            else:
                return ((operating_margin - 0.05) / 0.25) * 5
                
        except Exception:
            return 1  # Default low score on error
    
    def _calculate_network_economies(self, info):
        """
        Network Economies: 5 if industry contains network keywords, else 1
        """
        try:
            industry = info.get('industry', '').lower()
            business_summary = info.get('longBusinessSummary', '').lower()
            
            network_keywords = ['internet', 'platform', 'exchange', 'payment', 'social', 
                              'network', 'marketplace', 'ecommerce', 'software', 'cloud']
            
            text_to_check = f"{industry} {business_summary}"
            
            for keyword in network_keywords:
                if keyword in text_to_check:
                    return 5
            
            return 1
            
        except Exception:
            return 1
    
    def _calculate_counter_positioning(self, info, financials):
        """
        Counter-Positioning: R&D/Revenue ratio
        2% = 0 points, 20% = 5 points
        """
        try:
            # Try to get R&D expenses from financials
            rd_ratio = None
            
            if not financials.empty:
                try:
                    if len(financials.columns) > 0:
                        latest_col = financials.columns[0]
                        rd_expenses = None
                        total_revenue = None
                        
                        # Look for R&D in various possible names
                        for index_name in financials.index:
                            if 'research' in index_name.lower() and 'development' in index_name.lower():
                                rd_expenses = financials.loc[index_name, latest_col]
                                break
                        
                        if 'Total Revenue' in financials.index:
                            total_revenue = financials.loc['Total Revenue', latest_col]
                        
                        if rd_expenses is not None and total_revenue is not None and total_revenue != 0:
                            # Ensure we have valid numbers
                            if pd.notna(rd_expenses) and pd.notna(total_revenue):
                                rd_ratio = abs(float(rd_expenses)) / float(total_revenue)
                except:
                    pass
            
            if rd_ratio is None or pd.isna(rd_ratio):
                # Default based on sector
                sector = info.get('sector', '').lower()
                if 'technology' in sector or 'healthcare' in sector:
                    return 3  # Moderate default for tech/healthcare
                else:
                    return 1  # Low default for other sectors
            
            # Scale: 2% = 0 points, 20% = 5 points
            if rd_ratio <= 0.02:
                return 0
            elif rd_ratio >= 0.20:
                return 5
            else:
                return ((rd_ratio - 0.02) / 0.18) * 5
                
        except Exception:
            return 1
    
    def _calculate_switching_costs(self, info):
        """
        Switching Costs: 4 if Technology sector, else 2
        """
        try:
            sector = info.get('sector', '').lower()
            industry = info.get('industry', '').lower()
            
            high_switching_keywords = ['technology', 'software', 'telecommunications', 
                                     'financial', 'healthcare', 'utilities']
            
            for keyword in high_switching_keywords:
                if keyword in sector or keyword in industry:
                    return 4
            
            return 2
            
        except Exception:
            return 2
    
    def _calculate_branding(self, info):
        """
        Branding: log10(market cap) scale
        10^8 (100M) = 0 points, 10^12 (1T) = 5 points
        """
        try:
            market_cap = info.get('marketCap')
            
            if market_cap is None or market_cap <= 0:
                return 1  # Default low score
            
            log_cap = np.log10(market_cap)
            
            # Scale: 10^8 = 0 points, 10^12 = 5 points
            if log_cap <= 8:
                return 0
            elif log_cap >= 12:
                return 5
            else:
                return ((log_cap - 8) / 4) * 5
                
        except Exception:
            return 1
    
    def _calculate_cornered_resource(self, info):
        """
        Cornered Resource: Constant 2 (extensible for patents API later)
        """
        return 2
    
    def _calculate_process_power(self, history):
        """
        Process Power: Inverse of 5-year daily return volatility
        σ 0.05 = 0 points, σ 0.01 = 5 points
        """
        try:
            if history.empty or len(history) < 250:  # Need at least 1 year of data
                return 2  # Default moderate score
            
            # Calculate daily returns
            returns = history['Close'].pct_change().dropna()
            
            if len(returns) < 50:  # Need reasonable amount of data
                return 2
            
            # Calculate volatility (standard deviation of returns)
            volatility = returns.std()
            
            if volatility <= 0:
                return 5  # Perfect stability (unlikely but possible)
            
            # Scale: σ 0.05 = 0 points, σ 0.01 = 5 points
            if volatility >= 0.05:
                return 0
            elif volatility <= 0.01:
                return 5
            else:
                return ((0.05 - volatility) / 0.04) * 5
                
        except Exception:
            return 2
    
    def _generate_rationale(self, scores):
        """
        Generate a rationale explaining which powers drive the moat
        """
        try:
            # Find top 2 scoring powers
            sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_powers = [name for name, score in sorted_scores[:2] if score >= 3]
            
            if not top_powers:
                return "Weak competitive positioning across all dimensions"
            
            # Create readable power names
            power_names = {
                'Scale_Economies': 'Scale Economies',
                'Network_Economies': 'Network Effects',
                'Counter_Positioning': 'Counter-Positioning',
                'Switching_Costs': 'Switching Costs',
                'Branding': 'Brand Power',
                'Cornered_Resource': 'Cornered Resource',
                'Process_Power': 'Process Excellence'
            }
            
            readable_powers = [power_names.get(power, power) for power in top_powers]
            
            if len(readable_powers) == 1:
                return f"Driven by {readable_powers[0]}"
            else:
                return f"Driven by {readable_powers[0]} and {readable_powers[1]}"
                
        except Exception:
            return "Analysis incomplete"
