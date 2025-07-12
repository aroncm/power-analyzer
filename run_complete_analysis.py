#!/usr/bin/env python3
"""
Complete analysis pipeline: S&P 500 correlation + weight optimization
"""

import argparse
from sp500_analysis import run_sp500_correlation_analysis
from optimize_weights import run_weight_optimization_analysis
import pandas as pd

def main():
    parser = argparse.ArgumentParser(description='Run Complete Power Score Analysis Pipeline')
    parser.add_argument('--skip-sp500', action='store_true', help='Skip S&P 500 analysis')
    parser.add_argument('--skip-optimization', action='store_true', help='Skip weight optimization')
    parser.add_argument('--output', type=str, help='Output directory for results')
    
    args = parser.parse_args()
    
    print("🚀 Starting Complete Power Score Analysis Pipeline")
    print("=" * 60)
    
    # Step 1: S&P 500 Correlation Analysis
    if not args.skip_sp500:
        print("\n📈 STEP 1: S&P 500 Correlation Analysis")
        print("-" * 40)
        
        sp500_result = run_sp500_correlation_analysis()
        
        if sp500_result:
            df, sp500_info, visualizations = sp500_result
            print(f"✅ S&P 500 analysis completed with {len(df)} stocks")
            print(f"  • S&P 500 3-year return: {sp500_info['sp500_return']:.1f}%")
            print(f"  • Power-Return correlation: {sp500_info['power_return_correlation']:.3f}")
            print(f"  • Power-Excess correlation: {sp500_info['power_excess_correlation']:.3f}")
            
            # Save S&P 500 results
            if args.output:
                sp500_path = f"{args.output}/sp500_analysis.csv"
                df.to_csv(sp500_path, index=False)
                print(f"  • Results saved to: {sp500_path}")
        else:
            print("❌ S&P 500 analysis failed")
            return
    else:
        print("⏭️  Skipping S&P 500 analysis")
    
    # Step 2: Weight Optimization
    if not args.skip_optimization:
        print("\n⚖️  STEP 2: Weight Optimization Analysis")
        print("-" * 40)
        
        optimization_result = run_weight_optimization_analysis()
        
        if optimization_result[1]:  # Error
            print(f"❌ Weight optimization failed: {optimization_result[1]}")
        else:
            analysis_data = optimization_result[0]
            df = analysis_data['data']
            results = analysis_data['results']
            recommendations = analysis_data['recommendations']
            
            print(f"✅ Weight optimization completed with {len(df)} stocks")
            print(f"  • Current correlation: {recommendations['current_correlation']:.3f}")
            print(f"  • Optimized correlation: {recommendations['best_correlation']:.3f}")
            print(f"  • Improvement: {recommendations['improvement']:+.3f} ({recommendations['improvement_percentage']:+.1f}%)")
            print(f"  • Best method: {recommendations['method_name']}")
            
            print("\n🎯 Optimized Weights:")
            for key, value in recommendations['recommended_weights'].items():
                print(f"  • {key.title()}: {value:.1%}")
            
            # Save optimization results
            if args.output:
                opt_path = f"{args.output}/weight_optimization.csv"
                df.to_csv(opt_path, index=False)
                print(f"  • Results saved to: {opt_path}")
    else:
        print("⏭️  Skipping weight optimization")
    
    print("\n" + "=" * 60)
    print("🎉 Complete analysis pipeline finished!")
    print("\nView detailed results and visualizations in the Streamlit app:")
    print("  • S&P 500 Correlation page for market analysis")
    print("  • Weight Optimization page for framework tuning")
    print("  • Database Dashboard for historical insights")

if __name__ == "__main__":
    main()