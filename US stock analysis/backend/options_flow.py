#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Options Flow Analyzer
Analyzes options volume and open interest for major stocks
Detects unusual options activity
"""

import os
import json
import logging
import yfinance as yf
from datetime import datetime
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class OptionsFlowAnalyzer:
    """Analyze options flow for watchlist stocks"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'options_flow.json')
        
        # Default watchlist - high options volume stocks
        self.watchlist = [
            'AAPL', 'NVDA', 'TSLA', 'MSFT', 'AMZN', 'META', 'GOOGL',
            'SPY', 'QQQ', 'AMD', 'NFLX', 'COIN', 'PLTR', 'SOFI',
            'BA', 'DIS', 'PYPL', 'SQ', 'UBER', 'SNAP'
        ]
    
    def get_options_summary(self, ticker: str) -> Dict:
        """Get options summary for a single ticker"""
        try:
            stock = yf.Ticker(ticker)
            exps = stock.options
            
            if not exps:
                return {'ticker': ticker, 'error': 'No options available'}
            
            # Get nearest expiration
            nearest_exp = exps[0]
            
            # Get second expiration if available (for weekly vs monthly comparison)
            second_exp = exps[1] if len(exps) > 1 else None
            
            opt = stock.option_chain(nearest_exp)
            calls, puts = opt.calls, opt.puts
            
            # Volume metrics
            call_vol = calls['volume'].sum()
            put_vol = puts['volume'].sum()
            call_oi = calls['openInterest'].sum()
            put_oi = puts['openInterest'].sum()
            
            # Put/Call ratio
            pc_ratio = put_vol / call_vol if call_vol > 0 else 0
            pc_oi_ratio = put_oi / call_oi if call_oi > 0 else 0
            
            # Unusual activity detection
            avg_call_vol = calls['volume'].mean()
            avg_put_vol = puts['volume'].mean()
            
            unusual_calls = calls[calls['volume'] > avg_call_vol * 3]
            unusual_puts = puts[puts['volume'] > avg_put_vol * 3]
            
            # Get current stock price
            info = stock.info
            current_price = info.get('currentPrice', 0) or info.get('regularMarketPrice', 0)
            
            # Analyze unusual activity details
            unusual_call_details = []
            for _, row in unusual_calls.head(3).iterrows():
                unusual_call_details.append({
                    'strike': row['strike'],
                    'volume': int(row['volume']),
                    'oi': int(row['openInterest']),
                    'implied_vol': round(row.get('impliedVolatility', 0) * 100, 1)
                })
            
            unusual_put_details = []
            for _, row in unusual_puts.head(3).iterrows():
                unusual_put_details.append({
                    'strike': row['strike'],
                    'volume': int(row['volume']),
                    'oi': int(row['openInterest']),
                    'implied_vol': round(row.get('impliedVolatility', 0) * 100, 1)
                })
            
            # Sentiment analysis
            if pc_ratio < 0.5:
                sentiment = "Very Bullish"
            elif pc_ratio < 0.7:
                sentiment = "Bullish"
            elif pc_ratio < 1.0:
                sentiment = "Neutral-Bullish"
            elif pc_ratio < 1.3:
                sentiment = "Neutral-Bearish"
            elif pc_ratio < 1.5:
                sentiment = "Bearish"
            else:
                sentiment = "Very Bearish"
            
            return {
                'ticker': ticker,
                'current_price': round(current_price, 2),
                'expiration': nearest_exp,
                'metrics': {
                    'pc_ratio': round(pc_ratio, 2),
                    'pc_oi_ratio': round(pc_oi_ratio, 2),
                    'call_volume': int(call_vol),
                    'put_volume': int(put_vol),
                    'call_oi': int(call_oi),
                    'put_oi': int(put_oi),
                    'total_volume': int(call_vol + put_vol)
                },
                'unusual_activity': {
                    'unusual_calls': len(unusual_calls),
                    'unusual_puts': len(unusual_puts),
                    'call_details': unusual_call_details,
                    'put_details': unusual_put_details
                },
                'sentiment': sentiment
            }
            
        except Exception as e:
            logger.debug(f"Error analyzing {ticker}: {e}")
            return {'ticker': ticker, 'error': str(e)}
    
    def analyze_watchlist(self, tickers: List[str] = None) -> Dict:
        """Analyze options flow for watchlist"""
        if tickers is None:
            tickers = self.watchlist
        
        logger.info(f"📊 Analyzing options flow for {len(tickers)} stocks...")
        
        results = []
        summary = {
            'bullish': [],
            'bearish': [],
            'unusual_activity': []
        }
        
        for ticker in tickers:
            result = self.get_options_summary(ticker)
            
            if 'error' not in result:
                results.append(result)
                
                # Categorize by sentiment
                sentiment = result.get('sentiment', '')
                if 'Bullish' in sentiment:
                    summary['bullish'].append({
                        'ticker': ticker,
                        'pc_ratio': result['metrics']['pc_ratio'],
                        'sentiment': sentiment
                    })
                elif 'Bearish' in sentiment:
                    summary['bearish'].append({
                        'ticker': ticker,
                        'pc_ratio': result['metrics']['pc_ratio'],
                        'sentiment': sentiment
                    })
                
                # Track unusual activity
                unusual = result['unusual_activity']
                if unusual['unusual_calls'] > 2 or unusual['unusual_puts'] > 2:
                    summary['unusual_activity'].append({
                        'ticker': ticker,
                        'unusual_calls': unusual['unusual_calls'],
                        'unusual_puts': unusual['unusual_puts']
                    })
        
        # Sort by PC ratio
        results.sort(key=lambda x: x.get('metrics', {}).get('pc_ratio', 1))
        summary['bullish'].sort(key=lambda x: x['pc_ratio'])
        summary['bearish'].sort(key=lambda x: -x['pc_ratio'])
        
        return {
            'timestamp': datetime.now().isoformat(),
            'total_analyzed': len(results),
            'summary': summary,
            'options_flow': results
        }
    
    def run(self, tickers: List[str] = None):
        """Run options flow analysis and save results"""
        logger.info("🚀 Starting Options Flow Analysis...")
        
        output = self.analyze_watchlist(tickers)
        
        # Save to JSON
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"✅ Saved to {self.output_file}")
        
        # Print summary
        print("\n📊 Options Flow Summary:")
        print(f"   Total Analyzed: {output['total_analyzed']}")
        print(f"   Bullish Sentiment: {len(output['summary']['bullish'])}")
        print(f"   Bearish Sentiment: {len(output['summary']['bearish'])}")
        print(f"   Unusual Activity: {len(output['summary']['unusual_activity'])}")
        
        if output['summary']['bullish']:
            print("\n🟢 Most Bullish (Lowest P/C Ratio):")
            for item in output['summary']['bullish'][:5]:
                print(f"   {item['ticker']}: P/C {item['pc_ratio']} - {item['sentiment']}")
        
        if output['summary']['unusual_activity']:
            print("\n⚡ Unusual Activity Detected:")
            for item in output['summary']['unusual_activity'][:5]:
                print(f"   {item['ticker']}: {item['unusual_calls']} unusual calls, {item['unusual_puts']} unusual puts")
        
        return output


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Options Flow Analyzer')
    parser.add_argument('--dir', default='.', help='Data directory')
    parser.add_argument('--tickers', nargs='+', help='Specific tickers to analyze')
    args = parser.parse_args()
    
    analyzer = OptionsFlowAnalyzer(data_dir=args.dir)
    analyzer.run(tickers=args.tickers)


if __name__ == "__main__":
    main()
