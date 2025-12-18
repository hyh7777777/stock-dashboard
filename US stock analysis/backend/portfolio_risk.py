#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portfolio Risk Analyzer
Analyzes correlation and volatility risk for a portfolio
"""

import os
import json
import logging
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class PortfolioRiskAnalyzer:
    """Analyze portfolio risk metrics"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'portfolio_risk.json')
    
    def analyze_portfolio(self, tickers: List[str], weights: List[float] = None) -> Dict:
        """
        Analyze portfolio risk metrics
        
        Args:
            tickers: List of stock tickers
            weights: Optional weights (defaults to equal weight)
        """
        logger.info(f"📊 Analyzing portfolio risk for {len(tickers)} stocks...")
        
        if weights is None:
            weights = [1/len(tickers)] * len(tickers)
        
        weights = np.array(weights)
        
        try:
            # Download price data
            data = yf.download(tickers, period='6mo', progress=False)['Close']
            
            if data.empty:
                return {'error': 'No data retrieved'}
            
            # Handle single ticker case
            if len(tickers) == 1:
                data = data.to_frame(tickers[0])
            
            # Calculate daily returns
            returns = data.pct_change().dropna()
            
            # Correlation matrix
            corr_matrix = returns.corr()
            
            # Find highly correlated pairs (> 0.8)
            high_corr_pairs = []
            cols = corr_matrix.columns.tolist()
            for i in range(len(cols)):
                for j in range(i+1, len(cols)):
                    corr_val = corr_matrix.iloc[i, j]
                    if abs(corr_val) > 0.8:
                        high_corr_pairs.append({
                            'pair': [cols[i], cols[j]],
                            'correlation': round(corr_val, 3)
                        })
            
            # Portfolio variance and volatility
            cov_matrix = returns.cov() * 252  # Annualized
            portfolio_var = np.dot(weights.T, np.dot(cov_matrix.values, weights))
            portfolio_vol = np.sqrt(portfolio_var)
            
            # Individual stock metrics
            individual_stats = []
            for ticker in tickers:
                if ticker in returns.columns:
                    stock_returns = returns[ticker]
                    vol = stock_returns.std() * np.sqrt(252) * 100  # Annualized %
                    sharpe = (stock_returns.mean() * 252) / (stock_returns.std() * np.sqrt(252)) if stock_returns.std() > 0 else 0
                    max_dd = self._calculate_max_drawdown(data[ticker])
                    
                    individual_stats.append({
                        'ticker': ticker,
                        'volatility': round(vol, 2),
                        'sharpe_ratio': round(sharpe, 2),
                        'max_drawdown': round(max_dd * 100, 2)
                    })
            
            # Sort by volatility
            individual_stats.sort(key=lambda x: x['volatility'], reverse=True)
            
            # Risk assessment
            if portfolio_vol * 100 < 15:
                risk_level = "Low"
            elif portfolio_vol * 100 < 25:
                risk_level = "Moderate"
            elif portfolio_vol * 100 < 35:
                risk_level = "High"
            else:
                risk_level = "Very High"
            
            # Diversification score (lower avg correlation = better)
            avg_corr = corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)].mean()
            diversification_score = round((1 - avg_corr) * 100, 1)
            
            result = {
                'timestamp': datetime.now().isoformat(),
                'portfolio_metrics': {
                    'volatility_annual': round(portfolio_vol * 100, 2),
                    'risk_level': risk_level,
                    'diversification_score': diversification_score,
                    'num_stocks': len(tickers)
                },
                'high_correlations': high_corr_pairs,
                'individual_stats': individual_stats,
                'correlation_matrix': corr_matrix.round(3).to_dict(),
                'recommendations': self._generate_recommendations(
                    portfolio_vol * 100, 
                    high_corr_pairs,
                    individual_stats,
                    diversification_score
                )
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing portfolio: {e}")
            return {'error': str(e)}
    
    def _calculate_max_drawdown(self, prices: pd.Series) -> float:
        """Calculate maximum drawdown"""
        peak = prices.expanding(min_periods=1).max()
        drawdown = (prices - peak) / peak
        return drawdown.min()
    
    def _generate_recommendations(self, vol: float, high_corr: List, stats: List, div_score: float) -> List[str]:
        """Generate risk management recommendations"""
        recommendations = []
        
        if vol > 30:
            recommendations.append("⚠️ Portfolio volatility is high. Consider adding defensive stocks or bonds.")
        elif vol > 20:
            recommendations.append("📊 Portfolio has moderate risk. Monitor position sizes during market stress.")
        else:
            recommendations.append("✅ Portfolio volatility is within acceptable range.")
        
        if len(high_corr) > 3:
            recommendations.append(f"⚠️ {len(high_corr)} highly correlated pairs detected. Consider diversifying across sectors.")
        
        if div_score < 40:
            recommendations.append("⚠️ Low diversification score. Adding uncorrelated assets could reduce risk.")
        elif div_score > 60:
            recommendations.append("✅ Good diversification across holdings.")
        
        # High volatility stocks
        high_vol_stocks = [s['ticker'] for s in stats if s['volatility'] > 40]
        if high_vol_stocks:
            recommendations.append(f"⚠️ High volatility stocks: {', '.join(high_vol_stocks[:5])}. Consider smaller position sizes.")
        
        return recommendations
    
    def run(self, tickers: List[str] = None):
        """Run portfolio risk analysis"""
        logger.info("🚀 Starting Portfolio Risk Analysis...")
        
        # Load tickers from smart money picks if not provided
        if tickers is None:
            picks_file = os.path.join(self.data_dir, 'smart_money_picks_v2.csv')
            if os.path.exists(picks_file):
                df = pd.read_csv(picks_file)
                tickers = df['ticker'].head(20).tolist()  # Top 20 picks
            else:
                # Default portfolio
                tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA',
                          'JPM', 'V', 'UNH', 'JNJ', 'PG']
        
        output = self.analyze_portfolio(tickers)
        
        if 'error' not in output:
            # Save results
            with open(self.output_file, 'w', encoding='utf-8') as f:
                json.dump(output, f, indent=2)
            
            logger.info(f"✅ Saved to {self.output_file}")
            
            # Print summary
            metrics = output['portfolio_metrics']
            print("\n📊 Portfolio Risk Summary:")
            print(f"   Stocks: {metrics['num_stocks']}")
            print(f"   Annual Volatility: {metrics['volatility_annual']:.1f}%")
            print(f"   Risk Level: {metrics['risk_level']}")
            print(f"   Diversification Score: {metrics['diversification_score']}/100")
            
            if output['high_correlations']:
                print(f"\n⚠️ Highly Correlated Pairs ({len(output['high_correlations'])}):")
                for pair in output['high_correlations'][:5]:
                    print(f"   {pair['pair'][0]} ↔ {pair['pair'][1]}: {pair['correlation']:.2f}")
            
            print("\n📋 Recommendations:")
            for rec in output['recommendations']:
                print(f"   {rec}")
        else:
            logger.error(f"Analysis failed: {output['error']}")
        
        return output


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Portfolio Risk Analyzer')
    parser.add_argument('--dir', default='.', help='Data directory')
    parser.add_argument('--tickers', nargs='+', help='Tickers to analyze')
    args = parser.parse_args()
    
    analyzer = PortfolioRiskAnalyzer(data_dir=args.dir)
    analyzer.run(tickers=args.tickers)


if __name__ == "__main__":
    main()
