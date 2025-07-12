#!/usr/bin/env python3
"""
Command-line interface for running S&P 500 correlation analysis
"""

import argparse
from sp500_analysis import run_sp500_correlation_analysis
import pandas as pd

def main():
    parser = argparse.ArgumentParser(description='Run S&P 500 Power Score Correlation Analysis')
    parser.add_argument('--limit', type=int, default=25, help='Number of stocks to analyze (default: 25)')
    parser.add_argument('--output', type=str, help='Output CSV file path (optional)')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    print("🚀 Starting S&P 500 Power Score Correlation Analysis")
    print(f"📊 Analyzing up to {args.limit} stocks...")
    print("-" * 50)
    
    # Run analysis
    result = run_sp500_correlation_analysis()
    
    if result is None:
        print("❌ Analysis failed")
        return
    
    df, sp500_info, visualizations = result
    
    print("✅ Analysis completed successfully!")
    print("\n📈 Key Results:")
    print(f"  • Sample size: {len(df)} stocks")
    print(f"  • S&P 500 3-year return: {sp500_info['sp500_return']:.1f}%")
    print(f"  • Power Score vs Returns correlation: {sp500_info['power_return_correlation']:.3f}")
    print(f"  • Power Score vs Excess Returns correlation: {sp500_info['power_excess_correlation']:.3f}")
    
    # Summary stats
    outperformers = len(df[df['SP500_Excess_Return'] > 0])
    avg_power_outperformers = df[df['SP500_Excess_Return'] > 0]['Power_Score'].mean()
    avg_power_underperformers = df[df['SP500_Excess_Return'] <= 0]['Power_Score'].mean()
    
    print(f"\n🎯 Performance Analysis:")
    print(f"  • Stocks outperforming S&P 500: {outperformers}/{len(df)} ({outperformers/len(df)*100:.0f}%)")
    if outperformers > 0:
        print(f"  • Average Power Score (outperformers): {avg_power_outperformers:.1f}")
    if len(df) - outperformers > 0:
        print(f"  • Average Power Score (underperformers): {avg_power_underperformers:.1f}")
    
    # Top and bottom performers
    print(f"\n🏆 Top Performers:")
    top_3 = df.nlargest(3, 'SP500_Excess_Return')[['Ticker', 'Power_Score', 'SP500_Excess_Return']]
    for _, row in top_3.iterrows():
        print(f"  • {row['Ticker']}: Power Score {row['Power_Score']:.1f}, Excess Return {row['SP500_Excess_Return']:.1f}%")
    
    print(f"\n📉 Bottom Performers:")
    bottom_3 = df.nsmallest(3, 'SP500_Excess_Return')[['Ticker', 'Power_Score', 'SP500_Excess_Return']]
    for _, row in bottom_3.iterrows():
        print(f"  • {row['Ticker']}: Power Score {row['Power_Score']:.1f}, Excess Return {row['SP500_Excess_Return']:.1f}%")
    
    # Power bucket analysis
    print(f"\n💪 Power Score Buckets:")
    bucket_analysis = df.groupby('Power_Bucket').agg({
        'SP500_Excess_Return': 'mean',
        'Ticker': 'count'
    }).round(1)
    
    for bucket, data in bucket_analysis.iterrows():
        print(f"  • {bucket} Power ({data['Ticker']} stocks): Avg Excess Return {data['SP500_Excess_Return']:.1f}%")
    
    # Interpretation
    power_excess_corr = sp500_info['power_excess_correlation']
    print(f"\n🧠 Interpretation:")
    if power_excess_corr > 0.3:
        print(f"  • Strong positive correlation: Higher Power Scores tend to outperform S&P 500")
    elif power_excess_corr < -0.3:
        print(f"  • Strong negative correlation: Higher Power Scores tend to underperform S&P 500")
    else:
        print(f"  • Weak correlation: Power Scores show limited predictive power for market outperformance")
    
    # Save to file if requested
    if args.output:
        df.to_csv(args.output, index=False)
        print(f"\n💾 Results saved to: {args.output}")
    
    print(f"\n🗄️  Results saved to database for further analysis")
    print("-" * 50)
    print("Analysis complete! Check the Streamlit app for detailed visualizations.")

if __name__ == "__main__":
    main()