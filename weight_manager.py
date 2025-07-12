"""
Weight management system for Power Score calculations
"""
import json
import os
from power_score import PowerScoreCalculator

class WeightManager:
    """Manages Power Score weights with persistence"""
    
    def __init__(self):
        self.weights_file = "optimized_weights.json"
        self.default_weights = {
            'scale': 0.15,
            'network': 0.20,
            'counter': 0.10,
            'switching': 0.15,
            'brand': 0.10,
            'corner': 0.10,
            'process': 0.20
        }
    
    def load_weights(self):
        """Load weights from file or return defaults"""
        if os.path.exists(self.weights_file):
            try:
                with open(self.weights_file, 'r') as f:
                    weights = json.load(f)
                return weights
            except:
                return self.default_weights
        return self.default_weights
    
    def save_weights(self, weights):
        """Save weights to file"""
        try:
            with open(self.weights_file, 'w') as f:
                json.dump(weights, f, indent=2)
            return True
        except:
            return False
    
    def get_calculator(self):
        """Get PowerScoreCalculator instance with current weights"""
        current_weights = self.load_weights()
        return PowerScoreCalculator(custom_weights=current_weights)
    
    def apply_optimized_weights(self, optimized_weights):
        """Apply and save optimized weights"""
        return self.save_weights(optimized_weights)
    
    def reset_to_defaults(self):
        """Reset to original Hamilton framework weights"""
        if os.path.exists(self.weights_file):
            os.remove(self.weights_file)
        return True
    
    def get_current_weights_info(self):
        """Get information about current weights"""
        current_weights = self.load_weights()
        is_optimized = os.path.exists(self.weights_file)
        
        return {
            'weights': current_weights,
            'is_optimized': is_optimized,
            'source': 'Optimized' if is_optimized else 'Original Hamilton Framework'
        }

# Global weight manager instance
weight_manager = WeightManager()