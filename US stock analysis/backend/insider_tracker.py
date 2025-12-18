#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Insider Trading Tracker
Tracks insider buying/selling activity for stocks
"""

import os
import json
import logging
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class InsiderTracker:
    """Track insider trading activity"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'insider_moves.json')
    
    def get_insider_activity(self, ticker: str) -> Dict:
        """Get insider trading activity for a single ticker"""
        try:
            stock = yf.Ticker(ticker)
            
            # Get insider transactions
            df = stock.insider_transactions
            if df is None or df.empty:
                return {'ticker': ticker, 'transactions': [], 'score': 0}
            
            # Filter to last 6 months
            cutoff = pd.Timestamp.now() - pd.Timedelta(days=180)
            
            # Process transactions
            recent_buys = []
            recent_sells = []
            total_buy_value = 0
            total_sell_value = 0
            
            df = df.sort_index(ascending=False)
            
            for date, row in df.iterrows():
                try:
                    if pd.Timestamp(date) < cutoff:
                        continue
                    
                    text = str(row.get('Text', '')).lower()
                    value = float(row.get('Value', 0) or 0)
                    shares = int(row.get('Shares', 0) or 0)
                    insider = str(row.get('Insider', 'Unknown'))
                    
                    transaction = {
                        'date': str(pd.Timestamp(date).date()),
                        'insider': insider[:50],  # Truncate long names
                        'value': value,
                        'shares': shares
                    }
                    
                    if 'purchase' in text or 'buy' in text or 'acquisition' in text:
                        recent_buys.append(transaction)
                        total_buy_value += value
                    elif 'sale' in text or 'sell' in text or 'disposition' in text:
                        recent_sells.append(transaction)
                        total_sell_value += value
                        
                except Exception as e:
                    continue
            
            # Calculate insider score (0-100)
            score = 50
            
            # Number of transactions
            if len(recent_buys) > len(recent_sells):
                score += min(20, (len(recent_buys) - len(recent_sells)) * 5)
            elif len(recent_sells) > len(recent_buys):
                score -= min(20, (len(recent_sells) - len(recent_buys)) * 3)
            
            # Value of transactions
            if total_buy_value > 1_000_000:
                score += 20
            elif total_buy_value > 500_000:
                score += 15
            elif total_buy_value > 100_000:
                score += 10
            
            if total_sell_value > 10_000_000:
                score -= 15
            elif total_sell_value > 5_000_000:
                score -= 10
            
            score = max(0, min(100, score))
            
            # Determine sentiment
            if score >= 70:
                sentiment = "Strong Buying"
            elif score >= 55:
                sentiment = "Buying"
            elif score >= 45:
                sentiment = "Neutral"
            elif score >= 30:
                sentiment = "Selling"
            else:
                sentiment = "Strong Selling"
            
            return {
                'ticker': ticker,
                'score': score,
                'sentiment': sentiment,
                'buy_count': len(recent_buys),
                'sell_count': len(recent_sells),
                'total_buy_value': round(total_buy_value, 0),
                'total_sell_value': round(total_sell_value, 0),
                'recent_buys': recent_buys[:5],  # Top 5 buys
                'recent_sells': recent_sells[:5]  # Top 5 sells
            }
            
        except Exception as e:
            logger.debug(f"Error getting insider data for {ticker}: {e}")
            return {'ticker': ticker, 'transactions': [], 'score': 50, 'error': str(e)}
    
    def analyze_tickers(self, tickers: List[str]) -> Dict:
        """Analyze insider activity for multiple tickers"""
        logger.info(f"📊 Analyzing insider activity for {len(tickers)} stocks...")
        
        results = []
        
        for ticker in tickers:
            result = self.get_insider_activity(ticker)
            if 'error' not in result:
                results.append(result)
        
        # Sort by score (highest buying activity first)
        results.sort(key=lambda x: x.get('score', 50), reverse=True)
        
        # Summary
        buying = [r for r in results if r.get('sentiment', '').startswith('Buying') or r.get('sentiment') == 'Strong Buying']
        selling = [r for r in results if r.get('sentiment', '').startswith('Selling') or r.get('sentiment') == 'Strong Selling']
        
        return {
            'timestamp': datetime.now().isoformat(),
            'total_analyzed': len(results),
            'summary': {
                'buying_activity': len(buying),
                'selling_activity': len(selling),
                'neutral': len(results) - len(buying) - len(selling)
            },
            'top_insider_buying': [r for r in results if r['score'] >= 60][:10],
            'top_insider_selling': [r for r in results if r['score'] <= 40][:10],
            'details': {r['ticker']: r for r in results}
        }
    
    def run(self, tickers: List[str] = None):
        """Run insider tracking analysis"""
        logger.info("🚀 Starting Insider Trading Tracker...")
        
        # Load tickers from smart money picks if not provided
        if tickers is None:
            picks_file = os.path.join(self.data_dir, 'smart_money_picks_v2.csv')
            if os.path.exists(picks_file):
                df = pd.read_csv(picks_file)
                tickers = df['ticker'].head(50).tolist()
            else:
                # Default tickers
                tickers = ['AAPL', 'NVDA', 'TSLA', 'MSFT', 'AMZN', 'META', 'GOOGL',
                          'JPM', 'V', 'MA', 'BAC', 'GS', 'WFC', 'C', 'MS',
                          'UNH', 'JNJ', 'PFE', 'LLY', 'ABBV']
        
        output = self.analyze_tickers(tickers)
        
        # Save results
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)
        
        logger.info(f"✅ Saved to {self.output_file}")
        
        # Print summary
        print("\n📊 Insider Trading Summary:")
        print(f"   Total Analyzed: {output['total_analyzed']}")
        print(f"   Insider Buying: {output['summary']['buying_activity']}")
        print(f"   Insider Selling: {output['summary']['selling_activity']}")
        
        if output['top_insider_buying']:
            print("\n🟢 Top Insider Buying:")
            for item in output['top_insider_buying'][:5]:
                print(f"   {item['ticker']}: Score {item['score']} | "
                      f"{item['buy_count']} buys (${item['total_buy_value']:,.0f})")
        
        if output['top_insider_selling']:
            print("\n🔴 Significant Insider Selling:")
            for item in output['top_insider_selling'][:5]:
                print(f"   {item['ticker']}: Score {item['score']} | "
                      f"{item['sell_count']} sells (${item['total_sell_value']:,.0f})")
        
        return output


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Insider Trading Tracker')
    parser.add_argument('--dir', default='.', help='Data directory')
    parser.add_argument('--tickers', nargs='+', help='Specific tickers to analyze')
    args = parser.parse_args()
    
    tracker = InsiderTracker(data_dir=args.dir)
    tracker.run(tickers=args.tickers)


if __name__ == "__main__":
    main()
