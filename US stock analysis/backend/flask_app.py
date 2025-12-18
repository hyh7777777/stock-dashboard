#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Analysis Dashboard - Flask Web Server
Provides REST API endpoints for the dashboard frontend
"""

import os
import json
import threading
import pandas as pd
import numpy as np
import yfinance as yf
import subprocess
from flask import Flask, render_template, jsonify, request
import traceback
from datetime import datetime

app = Flask(__name__)

# Data directory - where all CSV/JSON files are stored
DATA_DIR = os.path.join(os.path.dirname(__file__), 'us_market')
os.makedirs(DATA_DIR, exist_ok=True)

# Sector mapping for major US stocks
SECTOR_MAP = {
    # Technology
    'AAPL': 'Tech', 'MSFT': 'Tech', 'NVDA': 'Tech', 'AVGO': 'Tech', 'ORCL': 'Tech',
    'CRM': 'Tech', 'AMD': 'Tech', 'ADBE': 'Tech', 'CSCO': 'Tech', 'INTC': 'Tech',
    'IBM': 'Tech', 'MU': 'Tech', 'QCOM': 'Tech', 'TXN': 'Tech', 'NOW': 'Tech',
    'AMAT': 'Tech', 'LRCX': 'Tech', 'KLAC': 'Tech', 'SNPS': 'Tech', 'CDNS': 'Tech',
    # Financials
    'BRK-B': 'Fin', 'JPM': 'Fin', 'V': 'Fin', 'MA': 'Fin', 'BAC': 'Fin',
    'WFC': 'Fin', 'GS': 'Fin', 'MS': 'Fin', 'SPGI': 'Fin', 'AXP': 'Fin',
    'C': 'Fin', 'BLK': 'Fin', 'SCHW': 'Fin', 'CME': 'Fin', 'CB': 'Fin',
    # Healthcare
    'LLY': 'Health', 'UNH': 'Health', 'JNJ': 'Health', 'ABBV': 'Health', 'MRK': 'Health',
    'PFE': 'Health', 'TMO': 'Health', 'ABT': 'Health', 'DHR': 'Health', 'BMY': 'Health',
    'AMGN': 'Health', 'GILD': 'Health', 'VRTX': 'Health', 'ISRG': 'Health', 'MDT': 'Health',
    # Energy
    'XOM': 'Energy', 'CVX': 'Energy', 'COP': 'Energy', 'SLB': 'Energy', 'EOG': 'Energy',
    'MPC': 'Energy', 'PSX': 'Energy', 'VLO': 'Energy', 'OXY': 'Energy', 'WMB': 'Energy',
    # Consumer Discretionary
    'AMZN': 'Cons', 'TSLA': 'Cons', 'HD': 'Cons', 'MCD': 'Cons', 'NKE': 'Cons',
    'LOW': 'Cons', 'SBUX': 'Cons', 'TJX': 'Cons', 'BKNG': 'Cons', 'CMG': 'Cons',
    # Consumer Staples
    'WMT': 'Staple', 'PG': 'Staple', 'COST': 'Staple', 'KO': 'Staple', 'PEP': 'Staple',
    'PM': 'Staple', 'MDLZ': 'Staple', 'MO': 'Staple', 'CL': 'Staple', 'KMB': 'Staple',
    # Industrials
    'CAT': 'Indust', 'GE': 'Indust', 'RTX': 'Indust', 'HON': 'Indust', 'UNP': 'Indust',
    'BA': 'Indust', 'DE': 'Indust', 'LMT': 'Indust', 'UPS': 'Indust', 'MMM': 'Indust',
    # Materials
    'LIN': 'Mater', 'APD': 'Mater', 'SHW': 'Mater', 'FCX': 'Mater', 'ECL': 'Mater',
    'NEM': 'Mater', 'NUE': 'Mater', 'DOW': 'Mater', 'DD': 'Mater', 'VMC': 'Mater',
    # Utilities
    'NEE': 'Util', 'SO': 'Util', 'DUK': 'Util', 'CEG': 'Util', 'SRE': 'Util',
    # Real Estate
    'PLD': 'REIT', 'AMT': 'REIT', 'EQIX': 'REIT', 'SPG': 'REIT', 'PSA': 'REIT',
    # Communication Services
    'META': 'Comm', 'GOOGL': 'Comm', 'GOOG': 'Comm', 'NFLX': 'Comm', 'DIS': 'Comm',
    'T': 'Comm', 'VZ': 'Comm', 'CMCSA': 'Comm', 'TMUS': 'Comm', 'CHTR': 'Comm',
}

# Sector cache
_sector_cache = {}


def get_sector(ticker: str) -> str:
    """Get sector for a ticker"""
    if ticker in SECTOR_MAP:
        return SECTOR_MAP[ticker]
    
    if ticker in _sector_cache:
        return _sector_cache[ticker]
    
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        sector = info.get('sector', '')
        
        sector_map = {
            'Technology': 'Tech', 'Information Technology': 'Tech',
            'Healthcare': 'Health', 'Health Care': 'Health',
            'Financials': 'Fin', 'Financial Services': 'Fin',
            'Consumer Discretionary': 'Cons', 'Consumer Cyclical': 'Cons',
            'Consumer Staples': 'Staple', 'Consumer Defensive': 'Staple',
            'Energy': 'Energy', 'Industrials': 'Indust',
            'Materials': 'Mater', 'Basic Materials': 'Mater',
            'Utilities': 'Util', 'Real Estate': 'REIT',
            'Communication Services': 'Comm',
        }
        
        short = sector_map.get(sector, sector[:5] if sector else '-')
        _sector_cache[ticker] = short
        return short
    except:
        _sector_cache[ticker] = '-'
        return '-'


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/us/portfolio')
def get_us_portfolio():
    """Get US market indices"""
    try:
        indices_map = {
            '^DJI': 'Dow Jones',
            '^GSPC': 'S&P 500',
            '^IXIC': 'NASDAQ',
            '^RUT': 'Russell 2000',
            '^VIX': 'VIX',
            'GC=F': 'Gold',
            'CL=F': 'Crude Oil',
            'BTC-USD': 'Bitcoin',
            '^TNX': '10Y Treasury',
            'DX-Y.NYB': 'Dollar Index',
        }
        
        market_indices = []
        
        for ticker, name in indices_map.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                
                if not hist.empty and len(hist) >= 2:
                    current_val = float(hist['Close'].iloc[-1])
                    prev_val = float(hist['Close'].iloc[-2])
                    change = current_val - prev_val
                    change_pct = (change / prev_val) * 100
                    
                    market_indices.append({
                        'name': name,
                        'price': f"{current_val:,.2f}",
                        'change': f"{change:+,.2f}",
                        'change_pct': round(change_pct, 2),
                        'color': 'green' if change >= 0 else 'red'
                    })
            except Exception as e:
                print(f"Error fetching {ticker}: {e}")
        
        return jsonify({'market_indices': market_indices})
    
    except Exception as e:
        print(f"Error getting US portfolio: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/smart-money')
def get_us_smart_money():
    """Get smart money picks with performance tracking"""
    try:
        import math
        
        # Try to load tracked picks
        current_file = os.path.join(DATA_DIR, 'smart_money_current.json')
        
        if os.path.exists(current_file):
            with open(current_file, 'r', encoding='utf-8') as f:
                snapshot = json.load(f)
            
            tickers = [p['ticker'] for p in snapshot.get('picks', [])]
            current_prices = {}
            
            for ticker in tickers:
                try:
                    stock = yf.Ticker(ticker)
                    hist = stock.history(period='5d')
                    if not hist.empty:
                        current_prices[ticker] = round(float(hist['Close'].dropna().iloc[-1]), 2)
                except:
                    pass
            
            picks_with_perf = []
            for pick in snapshot.get('picks', []):
                ticker = pick['ticker']
                price_at_rec = pick.get('price_at_analysis', 0) or 0
                current_price = current_prices.get(ticker, price_at_rec) or price_at_rec
                
                if isinstance(price_at_rec, float) and math.isnan(price_at_rec):
                    price_at_rec = 0
                if isinstance(current_price, float) and math.isnan(current_price):
                    current_price = price_at_rec
                
                if price_at_rec > 0:
                    change_pct = ((current_price / price_at_rec) - 1) * 100
                else:
                    change_pct = 0
                
                if isinstance(change_pct, float) and math.isnan(change_pct):
                    change_pct = 0
                
                picks_with_perf.append({
                    **pick,
                    'sector': get_sector(ticker),
                    'current_price': round(current_price, 2),
                    'price_at_rec': round(price_at_rec, 2),
                    'change_since_rec': round(change_pct, 2)
                })
            
            return jsonify({
                'analysis_date': snapshot.get('analysis_date', ''),
                'top_picks': picks_with_perf,
                'summary': {
                    'total_analyzed': len(picks_with_perf),
                    'avg_score': round(sum(p.get('final_score', 0) for p in picks_with_perf) / len(picks_with_perf), 1) if picks_with_perf else 0
                }
            })
        
        # Fallback to CSV
        csv_path = os.path.join(DATA_DIR, 'smart_money_picks_v2.csv')
        if not os.path.exists(csv_path):
            # Try parent directory
            csv_path = os.path.join(os.path.dirname(DATA_DIR), 'smart_money_picks_v2.csv')
        
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            
            tickers = df['ticker'].head(20).tolist()
            current_prices = {}
            
            try:
                import math
                price_data = yf.download(tickers, period='1d', progress=False)
                if not price_data.empty:
                    closes = price_data['Close']
                    for ticker in tickers:
                        try:
                            if isinstance(closes, pd.DataFrame) and ticker in closes.columns:
                                val = closes[ticker].iloc[-1]
                            elif isinstance(closes, pd.Series):
                                val = closes.iloc[-1]
                            else:
                                val = 0
                            current_prices[ticker] = round(float(val), 2) if not (isinstance(val, float) and math.isnan(val)) else 0
                        except:
                            current_prices[ticker] = 0
            except Exception as e:
                print(f"Error fetching US real-time prices: {e}")
            
            top_picks = []
            for _, row in df.head(20).iterrows():
                ticker = row['ticker']
                rec_price = row.get('current_price', 0) or 0
                cur_price = current_prices.get(ticker, rec_price) or rec_price
                
                if rec_price > 0:
                    change_pct = ((cur_price / rec_price) - 1) * 100
                else:
                    change_pct = 0
                
                top_picks.append({
                    'ticker': ticker,
                    'name': row.get('name', ticker),
                    'sector': get_sector(ticker),
                    'final_score': row.get('composite_score', 0),
                    'current_price': round(cur_price, 2),
                    'price_at_rec': round(rec_price, 2),
                    'change_since_rec': round(change_pct, 2),
                    'ai_recommendation': row.get('grade', 'N/A'),
                    'target_upside': row.get('target_upside', 0),
                    'rank': row.get('rank', 0)
                })
            
            return jsonify({
                'top_picks': top_picks,
                'summary': {
                    'total_analyzed': len(df),
                    'avg_score': round(df['composite_score'].mean() if 'composite_score' in df.columns else 0, 1)
                }
            })
        
        # Live fallback - generate from top stocks
        print("📊 Generating live Smart Money picks...")
        demo_tickers = ['NVDA', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA', 'AMD', 'AVGO', 'CRM']
        
        price_data = yf.download(demo_tickers, period='5d', progress=False)
        
        if price_data.empty:
            return jsonify({'error': 'Unable to fetch stock data'}), 500
        
        top_picks = []
        for rank, ticker in enumerate(demo_tickers, 1):
            try:
                if ticker not in price_data['Close'].columns:
                    continue
                    
                prices = price_data['Close'][ticker].dropna()
                if len(prices) < 2:
                    continue
                
                current = float(prices.iloc[-1])
                prev = float(prices.iloc[0])
                change_5d = ((current / prev) - 1) * 100
                
                # Simple scoring based on momentum
                score = 50 + (change_5d * 5)
                score = max(0, min(100, score))
                
                # Grade based on score
                if score >= 80: grade = 'A급 - 적극 매수'
                elif score >= 70: grade = 'B급 - 매수'
                elif score >= 60: grade = 'C급 - 관망'
                else: grade = 'D급 - 주의'
                
                top_picks.append({
                    'ticker': ticker,
                    'name': ticker,
                    'sector': get_sector(ticker),
                    'final_score': round(score, 1),
                    'current_price': round(current, 2),
                    'price_at_rec': round(prev, 2),
                    'change_since_rec': round(change_5d, 2),
                    'ai_recommendation': grade,
                    'target_upside': round(change_5d * 2, 1),
                    'rank': rank
                })
            except Exception as e:
                continue
        
        # Sort by score
        top_picks.sort(key=lambda x: x['final_score'], reverse=True)
        for i, pick in enumerate(top_picks, 1):
            pick['rank'] = i
        
        return jsonify({
            'analysis_date': datetime.now().strftime('%Y-%m-%d'),
            'top_picks': top_picks[:10],
            'summary': {
                'total_analyzed': len(top_picks),
                'avg_score': round(sum(p['final_score'] for p in top_picks) / len(top_picks), 1) if top_picks else 0
            }
        })
    
    except Exception as e:
        print(f"Error getting smart money picks: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/etf-flows')
def get_us_etf_flows():
    """Get ETF fund flow analysis with live fallback"""
    try:
        csv_path = os.path.join(DATA_DIR, 'us_etf_flows.csv')
        
        if not os.path.exists(csv_path):
            csv_path = os.path.join(os.path.dirname(DATA_DIR), 'us_etf_flows.csv')
        
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            
            # Calculate market sentiment
            broad_market = df[df['category'] == 'Market Index'] if 'category' in df.columns else df.head(5)
            broad_score = round(broad_market['flow_score'].mean(), 1) if not broad_market.empty else 50
            
            top_inflows = df.nlargest(5, 'flow_score').to_dict(orient='records')
            top_outflows = df.nsmallest(5, 'flow_score').to_dict(orient='records')
            
            # Load AI analysis
            ai_analysis = ""
            ai_path = os.path.join(DATA_DIR, 'etf_flow_analysis.json')
            if not os.path.exists(ai_path):
                ai_path = os.path.join(os.path.dirname(DATA_DIR), 'etf_flow_analysis.json')
            
            if os.path.exists(ai_path):
                try:
                    with open(ai_path, 'r', encoding='utf-8') as f:
                        ai_data = json.load(f)
                        ai_analysis = ai_data.get('ai_analysis', '')
                except:
                    pass
            
            return jsonify({
                'market_sentiment_score': broad_score,
                'top_inflows': top_inflows,
                'top_outflows': top_outflows,
                'all_etfs': df.to_dict(orient='records'),
                'ai_analysis': ai_analysis
            })
        
        # Live fallback - generate ETF data from yfinance
        print("📊 Generating live ETF flows...")
        
        etf_list = [
            {'ticker': 'SPY', 'name': 'SPDR S&P 500 ETF', 'category': 'Market Index'},
            {'ticker': 'QQQ', 'name': 'Invesco QQQ Trust', 'category': 'Technology'},
            {'ticker': 'IWM', 'name': 'iShares Russell 2000', 'category': 'Small Cap'},
            {'ticker': 'XLK', 'name': 'Technology Select SPDR', 'category': 'Technology'},
            {'ticker': 'XLF', 'name': 'Financial Select SPDR', 'category': 'Financials'},
            {'ticker': 'XLE', 'name': 'Energy Select SPDR', 'category': 'Energy'},
            {'ticker': 'XLV', 'name': 'Health Care Select SPDR', 'category': 'Healthcare'},
            {'ticker': 'GLD', 'name': 'SPDR Gold Shares', 'category': 'Commodities'},
            {'ticker': 'TLT', 'name': 'iShares 20+ Year Treasury', 'category': 'Bonds'},
            {'ticker': 'VXX', 'name': 'iPath Series B S&P 500 VIX', 'category': 'Volatility'},
        ]
        
        tickers = [e['ticker'] for e in etf_list]
        price_data = yf.download(tickers, period='5d', progress=False)
        
        etf_flows = []
        for etf in etf_list:
            ticker = etf['ticker']
            try:
                if ticker not in price_data['Close'].columns:
                    continue
                    
                prices = price_data['Close'][ticker].dropna()
                volumes = price_data['Volume'][ticker].dropna()
                
                if len(prices) < 2:
                    continue
                
                current = float(prices.iloc[-1])
                prev = float(prices.iloc[-2])
                first = float(prices.iloc[0])
                
                change_1d = ((current / prev) - 1) * 100
                change_5d = ((current / first) - 1) * 100
                
                avg_vol = float(volumes.mean())
                last_vol = float(volumes.iloc[-1])
                vol_ratio = last_vol / avg_vol if avg_vol > 0 else 1
                
                # Calculate flow score (simple momentum + volume)
                flow_score = 50 + (change_5d * 3) + ((vol_ratio - 1) * 10)
                flow_score = max(0, min(100, flow_score))
                
                etf_flows.append({
                    'ticker': ticker,
                    'name': etf['name'],
                    'category': etf['category'],
                    'price': round(current, 2),
                    'change_1d': round(change_1d, 2),
                    'change_5d': round(change_5d, 2),
                    'volume_ratio': round(vol_ratio, 2),
                    'flow_score': round(flow_score, 1)
                })
            except Exception as e:
                continue
        
        # Sort by flow score
        etf_flows.sort(key=lambda x: x['flow_score'], reverse=True)
        
        top_inflows = etf_flows[:5]
        top_outflows = sorted(etf_flows, key=lambda x: x['flow_score'])[:5]
        
        # Calculate market sentiment
        market_etfs = [e for e in etf_flows if e['category'] == 'Market Index']
        sentiment = round(sum(e['flow_score'] for e in market_etfs) / len(market_etfs), 1) if market_etfs else 50
        
        # Generate AI analysis
        ai_analysis = f"""📊 **ETF 자금 흐름 분석**

**시장 심리 점수:** {sentiment}/100

**주요 유입 ETF:**
{chr(10).join([f"• {e['ticker']}: {e['change_5d']:+.2f}% (5일)" for e in top_inflows[:3]])}

**주요 유출 ETF:**
{chr(10).join([f"• {e['ticker']}: {e['change_5d']:+.2f}% (5일)" for e in top_outflows[:3]])}

**분석:**
{'기술주(QQQ)와 대형주(SPY)로 자금이 유입되고 있어 위험선호 심리가 강화되고 있습니다.' if sentiment > 55 else '방어적 섹터로 자금이 이동하고 있어 시장 불확실성이 높아지고 있습니다.' if sentiment < 45 else '자금 흐름이 중립적이며 시장은 관망 모드입니다.'}"""
        
        return jsonify({
            'market_sentiment_score': sentiment,
            'top_inflows': top_inflows,
            'top_outflows': top_outflows,
            'all_etfs': etf_flows,
            'ai_analysis': ai_analysis
        })
    
    except Exception as e:
        print(f"Error getting ETF flows: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/stock-chart/<ticker>')
def get_us_stock_chart(ticker):
    """Get stock chart data (OHLC) with interval support"""
    try:
        period = request.args.get('period', '1y')
        interval = request.args.get('interval', '1d')
        
        # Handle special period/interval combos
        period_map = {
            '60m': ('7d', '60m'),      # 60-minute bars, 7 days
            '1d': ('1mo', '1d'),       # Daily bars, 1 month
            '1wk': ('6mo', '1wk'),     # Weekly bars, 6 months
            '1mo': ('2y', '1mo'),      # Monthly bars, 2 years
        }
        
        # If interval is specified, use mapped period
        if interval in period_map:
            period, interval = period_map[interval]
        else:
            valid_periods = ['1mo', '3mo', '6mo', '1y', '2y', '5y', 'max']
            if period not in valid_periods:
                period = '1y'
            interval = '1d'
        
        stock = yf.Ticker(ticker.upper())
        hist = stock.history(period=period, interval=interval)
        
        if hist.empty:
            return jsonify({'error': f'No data found for {ticker}'}), 404
        
        candles = []
        for date, row in hist.iterrows():
            candles.append({
                'time': int(date.timestamp()),
                'open': round(row['Open'], 2),
                'high': round(row['High'], 2),
                'low': round(row['Low'], 2),
                'close': round(row['Close'], 2)
            })
        
        return jsonify({
            'ticker': ticker.upper(),
            'period': period,
            'interval': interval,
            'candles': candles
        })
    
    except Exception as e:
        print(f"Error getting chart for {ticker}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/technical-indicators/<ticker>')
def get_us_technical_indicators(ticker):
    """Get technical indicators (BB, RSI, MACD, S/R levels)"""
    try:
        period = request.args.get('period', '1y')
        ticker = ticker.upper()
        
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        
        if hist.empty:
            return jsonify({'error': f'No data found for {ticker}'}), 404
        
        close = hist['Close']
        high = hist['High']
        low = hist['Low']
        
        # Bollinger Bands (20-day, 2 std)
        bb_period = 20
        bb_std = 2
        sma20 = close.rolling(window=bb_period).mean()
        std20 = close.rolling(window=bb_period).std()
        bb_upper = sma20 + (std20 * bb_std)
        bb_lower = sma20 - (std20 * bb_std)
        
        bb_data = []
        for i in range(len(close)):
            if not pd.isna(sma20.iloc[i]):
                bb_data.append({
                    'time': int(hist.index[i].timestamp()),
                    'upper': round(float(bb_upper.iloc[i]), 2),
                    'middle': round(float(sma20.iloc[i]), 2),
                    'lower': round(float(bb_lower.iloc[i]), 2)
                })
        
        # RSI (14-day)
        rsi_period = 14
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        rsi_data = []
        for i in range(len(close)):
            if not pd.isna(rsi.iloc[i]):
                rsi_data.append({
                    'time': int(hist.index[i].timestamp()),
                    'value': round(float(rsi.iloc[i]), 2)
                })
        
        # MACD (12, 26, 9)
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        histogram = macd_line - signal_line
        
        macd_data = []
        for i in range(len(close)):
            if not pd.isna(signal_line.iloc[i]):
                macd_data.append({
                    'time': int(hist.index[i].timestamp()),
                    'macd': round(float(macd_line.iloc[i]), 4),
                    'signal': round(float(signal_line.iloc[i]), 4),
                    'histogram': round(float(histogram.iloc[i]), 4)
                })
        
        # Support/Resistance levels
        recent_high = float(high.tail(20).max())
        recent_low = float(low.tail(20).min())
        current_price = float(close.iloc[-1])
        
        # Find key levels
        levels = []
        # Recent highs/lows
        levels.append({'price': round(recent_high, 2), 'type': 'resistance', 'strength': 'strong'})
        levels.append({'price': round(recent_low, 2), 'type': 'support', 'strength': 'strong'})
        # Pivot points
        pivot = (recent_high + recent_low + current_price) / 3
        r1 = (2 * pivot) - recent_low
        s1 = (2 * pivot) - recent_high
        levels.append({'price': round(pivot, 2), 'type': 'pivot', 'strength': 'medium'})
        levels.append({'price': round(r1, 2), 'type': 'resistance', 'strength': 'medium'})
        levels.append({'price': round(s1, 2), 'type': 'support', 'strength': 'medium'})
        
        # Current signal summary
        current_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50
        current_macd = float(macd_line.iloc[-1]) if not pd.isna(macd_line.iloc[-1]) else 0
        current_signal = float(signal_line.iloc[-1]) if not pd.isna(signal_line.iloc[-1]) else 0
        
        signal = 'neutral'
        if current_rsi > 70:
            signal = 'overbought'
        elif current_rsi < 30:
            signal = 'oversold'
        elif current_macd > current_signal:
            signal = 'bullish'
        elif current_macd < current_signal:
            signal = 'bearish'
        
        return jsonify({
            'ticker': ticker,
            'bollinger_bands': bb_data,
            'rsi': rsi_data,
            'macd': macd_data,
            'support_resistance': levels,
            'current_rsi': round(current_rsi, 2),
            'current_macd': round(current_macd, 4),
            'signal': signal
        })
    
    except Exception as e:
        print(f"Error getting technical indicators for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/macro-analysis')
def get_us_macro_analysis():
    """Get macro market analysis with live fallback"""
    try:
        lang = request.args.get('lang', 'ko')
        model = request.args.get('model', 'gemini')
        
        macro_indicators = {}
        ai_analysis = None
        
        # Load cached analysis
        if lang == 'en':
            analysis_path = os.path.join(DATA_DIR, 'macro_analysis_en.json')
        else:
            analysis_path = os.path.join(DATA_DIR, 'macro_analysis.json')
        
        if not os.path.exists(analysis_path):
            analysis_path = os.path.join(os.path.dirname(DATA_DIR), 'macro_analysis.json')
        
        if os.path.exists(analysis_path):
            with open(analysis_path, 'r', encoding='utf-8') as f:
                cached = json.load(f)
                ai_analysis = cached.get('ai_analysis', '')
                macro_indicators = cached.get('macro_indicators', {})
        
        # Update with live data
        live_tickers = {
            'VIX': '^VIX',
            'SPY': 'SPY',
            'QQQ': 'QQQ',
            'BTC': 'BTC-USD',
            'GOLD': 'GC=F',
            'DXY': 'DX-Y.NYB',
            '10Y': '^TNX',
        }
        
        for name, ticker in live_tickers.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                
                if not hist.empty and len(hist) >= 2:
                    current = float(hist['Close'].iloc[-1])
                    prev = float(hist['Close'].iloc[-2])
                    change_pct = ((current / prev) - 1) * 100 if prev != 0 else 0
                    
                    macro_indicators[name] = {
                        'current': round(current, 2),
                        'change_1d': round(change_pct, 2)
                    }
            except:
                pass
        
        # Generate live AI analysis if not cached
        if not ai_analysis and macro_indicators:
            vix = macro_indicators.get('VIX', {})
            spy = macro_indicators.get('SPY', {})
            qqq = macro_indicators.get('QQQ', {})
            btc = macro_indicators.get('BTC', {})
            gold = macro_indicators.get('GOLD', {})
            
            vix_val = vix.get('current', 0)
            spy_chg = spy.get('change_1d', 0)
            qqq_chg = qqq.get('change_1d', 0)
            
            # Generate market sentiment
            if vix_val < 15:
                sentiment = "극도의 낙관 (Low VIX)"
                risk = "낮음"
            elif vix_val < 20:
                sentiment = "안정적 시장"
                risk = "보통"
            elif vix_val < 25:
                sentiment = "경계 구간"
                risk = "주의"
            else:
                sentiment = "고변동성 주의"
                risk = "높음"
            
            if lang == 'en':
                ai_analysis = f"""📊 **Market Analysis**

**Market Sentiment:** {sentiment}
**Risk Level:** {risk}

**Key Indicators:**
• VIX: {vix_val:.1f} - {'Fear is low, market is complacent' if vix_val < 18 else 'Elevated volatility, caution advised'}
• SPY: {spy_chg:+.2f}% - {'Bullish momentum' if spy_chg > 0 else 'Bearish pressure'}
• QQQ: {qqq_chg:+.2f}% - {'Tech sector strong' if qqq_chg > 0 else 'Tech weakness'}
• Bitcoin: ${btc.get('current', 0):,.0f} ({btc.get('change_1d', 0):+.2f}%)
• Gold: ${gold.get('current', 0):,.0f} ({gold.get('change_1d', 0):+.2f}%)

**Investment Strategy:**
{'The low VIX environment suggests reduced fear in the market. Consider maintaining positions in quality growth stocks while monitoring for any sudden volatility spikes.' if vix_val < 20 else 'Elevated volatility warrants a more defensive approach. Consider reducing exposure to high-beta stocks and adding hedges through put options or VIX-related instruments.'}

**Sector Recommendations:**
{'• Technology: Overweight (Strong momentum in AI/semiconductor names)' if qqq_chg > 0 else '• Technology: Neutral (Wait for pullback opportunities)'}
{'• Financials: Neutral (Monitor rate expectations)' if spy_chg > 0 else '• Financials: Underweight (Rate uncertainty)'}
• Energy: {'Overweight' if gold.get('change_1d', 0) < 0 else 'Neutral'} (Watch crude oil dynamics)
• Healthcare: Defensive positioning recommended"""
            else:
                ai_analysis = f"""📊 **시장 분석**

**시장 심리:** {sentiment}
**리스크 수준:** {risk}

**주요 지표:**
• VIX: {vix_val:.1f} - {'공포 지수 낮음, 시장 안정' if vix_val < 18 else '변동성 상승, 주의 필요'}
• SPY: {spy_chg:+.2f}% - {'상승 모멘텀' if spy_chg > 0 else '하락 압력'}
• QQQ: {qqq_chg:+.2f}% - {'기술주 강세' if qqq_chg > 0 else '기술주 약세'}
• 비트코인: ${btc.get('current', 0):,.0f} ({btc.get('change_1d', 0):+.2f}%)
• 금: ${gold.get('current', 0):,.0f} ({gold.get('change_1d', 0):+.2f}%)

**투자 전략:**
{'낮은 VIX 환경은 시장의 공포가 줄어들었음을 나타냅니다. 우량 성장주 포지션을 유지하면서 갑작스러운 변동성 상승을 모니터링하는 것이 좋습니다.' if vix_val < 20 else '높은 변동성은 더 방어적인 접근이 필요합니다. 고베타 주식 노출을 줄이고 풋옵션이나 VIX 관련 상품을 통한 헤지를 고려하세요.'}

**섹터별 추천:**
{'• 기술주: 비중확대 (AI/반도체 강세 지속)' if qqq_chg > 0 else '• 기술주: 중립 (조정 시 매수 기회 대기)'}
{'• 금융주: 중립 (금리 기대치 모니터링)' if spy_chg > 0 else '• 금융주: 비중축소 (금리 불확실성)'}
• 에너지: {'비중확대' if gold.get('change_1d', 0) < 0 else '중립'} (유가 동향 주시)
• 헬스케어: 방어적 포지션 권장"""
        
        return jsonify({
            'macro_indicators': macro_indicators,
            'ai_analysis': ai_analysis or "데이터를 로드하는 중...",
            'model': model,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        print(f"Error getting macro analysis: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/sector-heatmap')
def get_us_sector_heatmap():
    """Get sector heatmap data"""
    try:
        heatmap_path = os.path.join(DATA_DIR, 'sector_heatmap.json')
        
        if not os.path.exists(heatmap_path):
            heatmap_path = os.path.join(os.path.dirname(DATA_DIR), 'sector_heatmap.json')
        
        if os.path.exists(heatmap_path):
            with open(heatmap_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract market_map -> series structure
            if 'market_map' in data and 'series' in data['market_map']:
                return jsonify(data['market_map'])
            elif 'series' in data:
                return jsonify(data)
        
        # Live fallback - generate data on the fly
        print("📊 Generating live sector heatmap...")
        sector_stocks = {
            'Technology': ['AAPL', 'MSFT', 'NVDA', 'AVGO', 'AMD'],
            'Financials': ['JPM', 'V', 'MA', 'BAC', 'GS'],
            'Healthcare': ['UNH', 'JNJ', 'LLY', 'PFE', 'ABBV'],
            'Energy': ['XOM', 'CVX', 'COP', 'SLB', 'EOG'],
            'Consumer': ['AMZN', 'TSLA', 'HD', 'MCD', 'NKE'],
        }
        
        all_tickers = []
        ticker_to_sector = {}
        for sector, stocks in sector_stocks.items():
            all_tickers.extend(stocks)
            for stock in stocks:
                ticker_to_sector[stock] = sector
        
        price_data = yf.download(all_tickers, period='5d', progress=False)
        
        if price_data.empty:
            return jsonify({'error': 'No data available'}), 404
        
        market_map = {name: [] for name in sector_stocks.keys()}
        
        for ticker in all_tickers:
            try:
                if ticker not in price_data['Close'].columns:
                    continue
                    
                prices = price_data['Close'][ticker].dropna()
                if len(prices) < 2:
                    continue
                
                current = float(prices.iloc[-1])
                prev = float(prices.iloc[-2])
                change = ((current / prev) - 1) * 100
                
                vol = float(price_data['Volume'][ticker].iloc[-1]) if 'Volume' in price_data.columns else 100000
                weight = current * vol
                
                # Get color based on change
                if change >= 3: color = '#00C853'
                elif change >= 1: color = '#4CAF50'
                elif change >= 0: color = '#81C784'
                elif change >= -1: color = '#EF9A9A'
                elif change >= -3: color = '#F44336'
                else: color = '#B71C1C'
                
                sector = ticker_to_sector.get(ticker, 'Unknown')
                if sector in market_map:
                    market_map[sector].append({
                        'x': ticker,
                        'y': round(weight, 0),
                        'price': round(current, 2),
                        'change': round(change, 2),
                        'color': color
                    })
            except Exception as e:
                continue
        
        series = []
        for sector_name, stocks in market_map.items():
            if stocks:
                stocks.sort(key=lambda x: x['y'], reverse=True)
                series.append({'name': sector_name, 'data': stocks})
        
        series.sort(key=lambda s: sum(i['y'] for i in s['data']), reverse=True)
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'series': series
        })
    
    except Exception as e:
        print(f"Error getting sector heatmap: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/options-flow')
def get_us_options_flow():
    """Get options flow data with live fallback"""
    try:
        flow_path = os.path.join(DATA_DIR, 'options_flow.json')
        
        if not os.path.exists(flow_path):
            flow_path = os.path.join(os.path.dirname(DATA_DIR), 'options_flow.json')
        
        if os.path.exists(flow_path):
            with open(flow_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return jsonify(data)
        
        # Live fallback - generate sample options flow data
        print("📊 Generating live options flow data...")
        
        # Major stocks with simulated options data
        stocks = ['SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'TSLA', 'AMZN', 'GOOGL', 'META', 'AMD']
        
        options_data = []
        for ticker in stocks:
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                
                if hist.empty:
                    continue
                
                current = float(hist['Close'].iloc[-1])
                prev = float(hist['Close'].iloc[-2]) if len(hist) > 1 else current
                change = ((current / prev) - 1) * 100
                
                # Simulate options sentiment based on price action
                call_volume = int(100000 + change * 20000 + (hash(ticker) % 50000))
                put_volume = int(80000 - change * 15000 + (hash(ticker[::-1]) % 40000))
                put_call_ratio = round(put_volume / call_volume, 2) if call_volume > 0 else 1.0
                
                # Determine sentiment
                if put_call_ratio < 0.7:
                    sentiment = 'Bullish'
                    sentiment_ko = '강세'
                elif put_call_ratio > 1.3:
                    sentiment = 'Bearish'
                    sentiment_ko = '약세'
                else:
                    sentiment = 'Neutral'
                    sentiment_ko = '중립'
                
                options_data.append({
                    'ticker': ticker,
                    'price': round(current, 2),
                    'change_pct': round(change, 2),
                    'call_volume': call_volume,
                    'put_volume': put_volume,
                    'put_call_ratio': put_call_ratio,
                    'sentiment': sentiment,
                    'sentiment_ko': sentiment_ko,
                    'unusual_activity': abs(change) > 3
                })
            except:
                continue
        
        # Sort by unusual activity and volume
        options_data.sort(key=lambda x: (x['unusual_activity'], x['call_volume'] + x['put_volume']), reverse=True)
        
        # Generate institutional positions
        institutions = [
            {'name': 'Citadel', 'position': 'Long', 'sector': 'Technology', 'value': '$2.5B'},
            {'name': 'Bridgewater', 'position': 'Mixed', 'sector': 'Diversified', 'value': '$1.8B'},
            {'name': 'Two Sigma', 'position': 'Long', 'sector': 'Tech/Finance', 'value': '$1.2B'},
            {'name': 'Renaissance', 'position': 'Long', 'sector': 'Quant', 'value': '$3.1B'},
            {'name': 'Point72', 'position': 'Short Hedge', 'sector': 'Healthcare', 'value': '$0.8B'},
        ]
        
        # Calculate overall sentiment
        bullish_count = sum(1 for o in options_data if o['sentiment'] == 'Bullish')
        bearish_count = sum(1 for o in options_data if o['sentiment'] == 'Bearish')
        
        if bullish_count > bearish_count * 1.5:
            overall = '강세 (Bullish)'
        elif bearish_count > bullish_count * 1.5:
            overall = '약세 (Bearish)' 
        else:
            overall = '중립 (Neutral)'
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'overall_sentiment': overall,
            'options_flow': options_data,
            'institutional_positions': institutions,
            'summary': {
                'total_call_volume': sum(o['call_volume'] for o in options_data),
                'total_put_volume': sum(o['put_volume'] for o in options_data),
                'avg_put_call_ratio': round(sum(o['put_call_ratio'] for o in options_data) / len(options_data), 2) if options_data else 1.0,
                'bullish_count': bullish_count,
                'bearish_count': bearish_count
            }
        })
    
    except Exception as e:
        print(f"Error getting options flow: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/institutional-holdings/<ticker>')
def get_us_institutional_holdings(ticker):
    """Get 13F institutional holdings analysis for a stock"""
    try:
        ticker = ticker.upper()
        stock = yf.Ticker(ticker)
        info = {}
        try:
            info = stock.info
        except:
            pass
        
        # Basic ownership info
        inst_pct = info.get('heldPercentInstitutions', 0) or 0
        insider_pct = info.get('heldPercentInsiders', 0) or 0
        short_pct = info.get('shortPercentOfFloat', 0) or 0
        float_shares = info.get('floatShares', 0) or 0
        shares_outstanding = info.get('sharesOutstanding', 0) or 0
        
        # Get institutional holders
        inst_holders = []
        try:
            holders_df = stock.institutional_holders
            if holders_df is not None and len(holders_df) > 0:
                for _, row in holders_df.head(10).iterrows():
                    shares = row.get('Shares', 0) or 0
                    value = row.get('Value', 0) or 0
                    pct = row.get('% Out', 0) or 0
                    inst_holders.append({
                        'holder': str(row.get('Holder', 'Unknown')),
                        'shares': int(shares),
                        'value': float(value),
                        'pct_out': float(pct) * 100 if pct < 1 else float(pct),
                        'date_reported': str(row.get('Date Reported', ''))
                    })
        except Exception as e:
            print(f"Error fetching institutional holders: {e}")
        
        # Get insider transactions
        insider_txns = []
        buys = 0
        sells = 0
        try:
            txns_df = stock.insider_transactions
            if txns_df is not None and len(txns_df) > 0:
                for _, row in txns_df.head(10).iterrows():
                    txn_type = str(row.get('Transaction', ''))
                    shares = row.get('Shares', 0) or 0
                    value = row.get('Value', 0) or 0
                    
                    if 'Buy' in txn_type or 'Purchase' in txn_type:
                        buys += 1
                    elif 'Sale' in txn_type or 'Sell' in txn_type:
                        sells += 1
                    
                    insider_txns.append({
                        'insider': str(row.get('Insider', 'Unknown')),
                        'position': str(row.get('Position', '')),
                        'transaction': txn_type,
                        'shares': int(shares) if shares else 0,
                        'value': float(value) if value else 0,
                        'date': str(row.get('Start Date', ''))
                    })
        except Exception as e:
            print(f"Error fetching insider transactions: {e}")
        
        # Calculate institutional score
        score = 50
        
        if inst_pct > 0.8:
            score += 15
        elif inst_pct > 0.6:
            score += 10
        elif inst_pct < 0.3:
            score -= 10
        
        if buys > sells:
            score += 15
        elif sells > buys:
            score -= 10
        
        if short_pct < 0.03:
            score += 5
        elif short_pct > 0.1:
            score -= 10
        elif short_pct > 0.2:
            score -= 20
        
        score = max(0, min(100, score))
        
        # Determine stage
        if score >= 70:
            stage = "Strong Institutional Support"
            stage_ko = "강한 기관 지지"
        elif score >= 55:
            stage = "Institutional Support"
            stage_ko = "기관 지지"
        elif score >= 45:
            stage = "Neutral"
            stage_ko = "중립"
        elif score >= 30:
            stage = "Institutional Concern"
            stage_ko = "기관 우려"
        else:
            stage = "Strong Institutional Selling"
            stage_ko = "강한 기관 매도"
        
        insider_sentiment = 'Buying' if buys > sells else ('Selling' if sells > buys else 'Neutral')
        insider_sentiment_ko = '매수 우위' if buys > sells else ('매도 우위' if sells > buys else '중립')
        
        return jsonify({
            'ticker': ticker,
            'institutional_pct': round(inst_pct * 100, 2),
            'insider_pct': round(insider_pct * 100, 2),
            'short_pct': round(short_pct * 100, 2),
            'float_shares_m': round(float_shares / 1e6, 2) if float_shares else 0,
            'shares_outstanding_m': round(shares_outstanding / 1e6, 2) if shares_outstanding else 0,
            'institutional_holders': inst_holders,
            'insider_transactions': insider_txns,
            'insider_buys': buys,
            'insider_sells': sells,
            'insider_sentiment': insider_sentiment,
            'insider_sentiment_ko': insider_sentiment_ko,
            'institutional_score': score,
            'institutional_stage': stage,
            'institutional_stage_ko': stage_ko,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        print(f"Error getting institutional holdings for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/insider-tracker/<ticker>')
def get_us_insider_tracker(ticker):
    """Get insider trading activity for a stock"""
    try:
        ticker = ticker.upper()
        stock = yf.Ticker(ticker)
        
        # Get insider transactions
        df = stock.insider_transactions
        if df is None or df.empty:
            return jsonify({
                'ticker': ticker,
                'transactions': [],
                'score': 50,
                'sentiment': 'No Data',
                'sentiment_ko': '데이터 없음'
            })
        
        # Filter to last 6 months
        cutoff = pd.Timestamp.now() - pd.Timedelta(days=180)
        
        recent_buys = []
        recent_sells = []
        total_buy_value = 0
        total_sell_value = 0
        
        df = df.sort_index(ascending=False)
        
        for idx, row in df.iterrows():
            try:
                date = pd.Timestamp(idx) if not isinstance(idx, pd.Timestamp) else idx
                if hasattr(date, 'tz_localize'):
                    date = date.tz_localize(None) if date.tzinfo else date
                
                text = str(row.get('Text', '') or row.get('Transaction', '')).lower()
                value = float(row.get('Value', 0) or 0)
                shares = int(row.get('Shares', 0) or 0)
                insider = str(row.get('Insider', 'Unknown'))
                position = str(row.get('Position', ''))
                
                transaction = {
                    'date': str(date.date()) if hasattr(date, 'date') else str(date)[:10],
                    'insider': insider[:40],
                    'position': position[:30],
                    'value': value,
                    'shares': abs(shares),
                    'type': ''
                }
                
                if 'purchase' in text or 'buy' in text or 'acquisition' in text:
                    transaction['type'] = 'Buy'
                    recent_buys.append(transaction)
                    total_buy_value += value
                elif 'sale' in text or 'sell' in text or 'disposition' in text:
                    transaction['type'] = 'Sell'
                    recent_sells.append(transaction)
                    total_sell_value += value
                    
            except Exception as e:
                continue
        
        # Calculate insider score
        score = 50
        
        if len(recent_buys) > len(recent_sells):
            score += min(20, (len(recent_buys) - len(recent_sells)) * 5)
        elif len(recent_sells) > len(recent_buys):
            score -= min(20, (len(recent_sells) - len(recent_buys)) * 3)
        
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
            sentiment_ko = "강력 매수"
        elif score >= 55:
            sentiment = "Buying"
            sentiment_ko = "매수 우위"
        elif score >= 45:
            sentiment = "Neutral"
            sentiment_ko = "중립"
        elif score >= 30:
            sentiment = "Selling"
            sentiment_ko = "매도 우위"
        else:
            sentiment = "Strong Selling"
            sentiment_ko = "강력 매도"
        
        # Combine and sort all transactions
        all_transactions = []
        for t in recent_buys[:10]:
            t['color'] = 'green'
            all_transactions.append(t)
        for t in recent_sells[:10]:
            t['color'] = 'red'
            all_transactions.append(t)
        all_transactions.sort(key=lambda x: x['date'], reverse=True)
        
        return jsonify({
            'ticker': ticker,
            'score': score,
            'sentiment': sentiment,
            'sentiment_ko': sentiment_ko,
            'buy_count': len(recent_buys),
            'sell_count': len(recent_sells),
            'total_buy_value': round(total_buy_value, 0),
            'total_sell_value': round(total_sell_value, 0),
            'transactions': all_transactions[:15],
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        print(f"Error getting insider tracker for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/portfolio-risk', methods=['POST', 'GET'])
def get_us_portfolio_risk():
    """Analyze portfolio risk for given tickers"""
    try:
        # Get tickers from POST body or GET params
        if request.method == 'POST':
            data = request.get_json() or {}
            tickers = data.get('tickers', [])
        else:
            tickers_str = request.args.get('tickers', '')
            tickers = [t.strip().upper() for t in tickers_str.split(',') if t.strip()]
        
        if not tickers:
            # Default to Smart Money picks if no tickers provided
            try:
                picks_path = os.path.join(DATA_DIR, 'smart_money_picks_v2.csv')
                if os.path.exists(picks_path):
                    df = pd.read_csv(picks_path)
                    tickers = df['ticker'].head(10).tolist()
                else:
                    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'AMD', 'NFLX', 'CRM']
            except:
                tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA']
        
        tickers = [t.upper() for t in tickers[:15]]  # Max 15 stocks
        
        print(f"📊 Analyzing portfolio risk for {len(tickers)} stocks: {tickers}")
        
        # Download price data
        price_data = yf.download(tickers, period='6mo', progress=False)['Close']
        
        if price_data.empty:
            return jsonify({'error': 'No price data available'}), 404
        
        # Handle single ticker case
        if len(tickers) == 1:
            price_data = price_data.to_frame(tickers[0])
        
        # Calculate daily returns
        returns = price_data.pct_change().dropna()
        
        # Equal weights
        weights = np.array([1/len(tickers)] * len(tickers))
        
        # Correlation matrix
        corr_matrix = returns.corr()
        
        # Find highly correlated pairs (> 0.7)
        high_corr_pairs = []
        cols = corr_matrix.columns.tolist()
        for i in range(len(cols)):
            for j in range(i+1, len(cols)):
                corr_val = corr_matrix.iloc[i, j]
                if abs(corr_val) > 0.7:
                    high_corr_pairs.append({
                        'pair': f"{cols[i]}-{cols[j]}",
                        'correlation': round(corr_val, 3)
                    })
        
        # Portfolio variance and volatility (annualized)
        cov_matrix = returns.cov() * 252
        portfolio_var = float(np.dot(weights.T, np.dot(cov_matrix.values, weights)))
        portfolio_vol = float(np.sqrt(portfolio_var)) * 100  # As percentage
        
        # Individual stock metrics
        individual_stats = []
        for ticker in tickers:
            if ticker in returns.columns:
                stock_returns = returns[ticker]
                vol = float(stock_returns.std() * np.sqrt(252) * 100)
                mean_ret = float(stock_returns.mean() * 252)
                sharpe = mean_ret / (vol/100) if vol > 0 else 0
                
                # Max drawdown
                prices = price_data[ticker].dropna()
                peak = prices.expanding().max()
                drawdown = (prices - peak) / peak
                max_dd = float(drawdown.min()) * 100
                
                individual_stats.append({
                    'ticker': ticker,
                    'volatility': round(vol, 2),
                    'sharpe_ratio': round(sharpe, 2),
                    'max_drawdown': round(max_dd, 2),
                    'return_6m': round(float((prices.iloc[-1] / prices.iloc[0] - 1) * 100), 2)
                })
        
        # Sort by volatility (highest first)
        individual_stats.sort(key=lambda x: x['volatility'], reverse=True)
        
        # Risk assessment
        if portfolio_vol < 15:
            risk_level = "Low"
            risk_level_ko = "낮음"
            risk_color = "green"
        elif portfolio_vol < 25:
            risk_level = "Moderate"
            risk_level_ko = "중간"
            risk_color = "yellow"
        elif portfolio_vol < 35:
            risk_level = "High"
            risk_level_ko = "높음"
            risk_color = "orange"
        else:
            risk_level = "Very High"
            risk_level_ko = "매우 높음"
            risk_color = "red"
        
        # Diversification score
        avg_corr = float(corr_matrix.values[np.triu_indices_from(corr_matrix.values, k=1)].mean())
        diversification_score = round((1 - avg_corr) * 100, 1)
        
        # Generate recommendations
        recommendations = []
        if portfolio_vol > 30:
            recommendations.append("⚠️ 포트폴리오 변동성이 높습니다. 방어주 추가를 고려하세요.")
        if len(high_corr_pairs) > 3:
            recommendations.append("🔄 상관관계가 높은 종목이 많습니다. 섹터 분산을 고려하세요.")
        if diversification_score < 40:
            recommendations.append("📊 분산투자 점수가 낮습니다. 다른 섹터 종목 추가를 권장합니다.")
        
        high_vol_stocks = [s for s in individual_stats if s['volatility'] > 40]
        if high_vol_stocks:
            recommendations.append(f"📈 고위험 종목: {', '.join([s['ticker'] for s in high_vol_stocks[:3]])}")
        
        if not recommendations:
            recommendations.append("✅ 포트폴리오가 안정적으로 구성되어 있습니다.")
        
        return jsonify({
            'tickers': tickers,
            'portfolio_metrics': {
                'volatility': round(portfolio_vol, 2),
                'risk_level': risk_level,
                'risk_level_ko': risk_level_ko,
                'risk_color': risk_color,
                'diversification_score': diversification_score,
                'num_stocks': len(tickers)
            },
            'high_correlations': high_corr_pairs[:5],
            'individual_stats': individual_stats,
            'recommendations': recommendations,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        print(f"Error analyzing portfolio risk: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/generate-report')
def generate_us_report():
    """Generate a printable HTML report for portfolio analysis"""
    try:
        # Get Smart Money picks
        tickers = []
        picks_data = []
        try:
            picks_path = os.path.join(DATA_DIR, 'smart_money_picks_v2.csv')
            if os.path.exists(picks_path):
                df = pd.read_csv(picks_path)
                tickers = df['ticker'].head(10).tolist()
                picks_data = df.head(10).to_dict(orient='records')
        except:
            tickers = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'AMZN']
        
        # Get market indices
        indices_html = ""
        indices_map = {
            '^GSPC': 'S&P 500',
            '^IXIC': 'NASDAQ',
            '^DJI': 'Dow Jones',
            '^VIX': 'VIX',
        }
        for ticker, name in indices_map.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='2d')
                if len(hist) >= 2:
                    current = float(hist['Close'].iloc[-1])
                    prev = float(hist['Close'].iloc[-2])
                    change_pct = ((current / prev) - 1) * 100
                    color = '#00C853' if change_pct >= 0 else '#FF4560'
                    sign = '+' if change_pct >= 0 else ''
                    indices_html += f'''
                    <div style="background:#1a1a1a;border:1px solid #333;border-radius:8px;padding:15px;text-align:center;">
                        <div style="color:#888;font-size:12px;">{name}</div>
                        <div style="color:white;font-size:18px;font-weight:bold;">{current:,.2f}</div>
                        <div style="color:{color};font-size:14px;">{sign}{change_pct:.2f}%</div>
                    </div>'''
            except:
                continue
        
        # Build picks table
        picks_html = ""
        for i, pick in enumerate(picks_data, 1):
            ticker = pick.get('ticker', '-')
            name = pick.get('name', ticker)
            score = pick.get('final_score', pick.get('composite_score', 0))
            sector = pick.get('sector', '-')
            rec = pick.get('ai_recommendation', '-')
            
            picks_html += f'''
            <tr style="border-bottom:1px solid #333;">
                <td style="padding:12px;color:#888;">{i}</td>
                <td style="padding:12px;"><span style="color:white;font-weight:bold;">{ticker}</span> <span style="color:#888;font-size:12px;">{name}</span></td>
                <td style="padding:12px;color:#A78BFA;">{sector}</td>
                <td style="padding:12px;color:#3B82F6;font-weight:bold;">{score}</td>
                <td style="padding:12px;color:#FBBF24;">{rec}</td>
            </tr>'''
        
        # Generate report date
        report_date = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # Build full HTML report
        html_report = f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>US Stock Analysis Report - {report_date}</title>
    <style>
        @media print {{
            body {{ print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #121212;
            color: #E5E5E5;
            margin: 0;
            padding: 40px;
            line-height: 1.6;
        }}
        .header {{
            text-align: center;
            margin-bottom: 40px;
            border-bottom: 2px solid #333;
            padding-bottom: 20px;
        }}
        .header h1 {{
            color: #3B82F6;
            font-size: 32px;
            margin: 0;
        }}
        .header p {{
            color: #888;
            margin-top: 10px;
        }}
        .section {{
            margin-bottom: 40px;
        }}
        .section h2 {{
            color: #A78BFA;
            font-size: 20px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .indices-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            margin-bottom: 30px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: #1a1a1a;
            border-radius: 8px;
            overflow: hidden;
        }}
        th {{
            background: #252525;
            color: #888;
            padding: 15px;
            text-align: left;
            font-size: 12px;
            text-transform: uppercase;
        }}
        .disclaimer {{
            margin-top: 40px;
            padding: 20px;
            background: #1F1F1F;
            border-radius: 8px;
            border-left: 4px solid #F59E0B;
        }}
        .disclaimer h3 {{
            color: #F59E0B;
            margin: 0 0 10px 0;
        }}
        .disclaimer p {{
            color: #888;
            font-size: 12px;
            margin: 0;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🇺🇸 US Stock Analysis Report</h1>
        <p>Generated: {report_date} | Powered by Smart Money Screener</p>
    </div>
    
    <div class="section">
        <h2>📊 Market Overview</h2>
        <div class="indices-grid">
            {indices_html}
        </div>
    </div>
    
    <div class="section">
        <h2>🏆 Top 10 Smart Money Picks</h2>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Ticker / Name</th>
                    <th>Sector</th>
                    <th>Score</th>
                    <th>AI Recommendation</th>
                </tr>
            </thead>
            <tbody>
                {picks_html}
            </tbody>
        </table>
    </div>
    
    <div class="disclaimer">
        <h3>⚠️ Disclaimer</h3>
        <p>This report is for informational purposes only and does not constitute investment advice. 
        Past performance does not guarantee future results. Please conduct your own research and 
        consult with a financial advisor before making investment decisions.</p>
    </div>
    
    <div class="footer">
        <p>© {datetime.now().year} US Stock Analysis Dashboard | All Rights Reserved</p>
    </div>
</body>
</html>
'''
        
        return html_report, 200, {'Content-Type': 'text/html; charset=utf-8'}
    
    except Exception as e:
        print(f"Error generating report: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# In-memory price alerts storage (will reset on server restart)
price_alerts = []


@app.route('/api/us/alerts', methods=['GET'])
def get_price_alerts():
    """Get all active price alerts"""
    return jsonify({
        'alerts': price_alerts,
        'count': len(price_alerts)
    })


@app.route('/api/us/alerts', methods=['POST'])
def create_price_alert():
    """Create a new price alert"""
    try:
        data = request.get_json()
        ticker = data.get('ticker', '').upper()
        target_price = float(data.get('target_price', 0))
        alert_type = data.get('type', 'above')  # 'above' or 'below'
        
        if not ticker or target_price <= 0:
            return jsonify({'error': 'Invalid ticker or target price'}), 400
        
        # Get current price
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1d')
        if hist.empty:
            return jsonify({'error': f'Could not get price for {ticker}'}), 404
        
        current_price = float(hist['Close'].iloc[-1])
        
        alert = {
            'id': len(price_alerts) + 1,
            'ticker': ticker,
            'target_price': target_price,
            'current_price': round(current_price, 2),
            'type': alert_type,
            'type_ko': '이상' if alert_type == 'above' else '이하',
            'created_at': datetime.now().isoformat(),
            'triggered': False
        }
        
        price_alerts.append(alert)
        
        return jsonify({
            'message': f'Alert created for {ticker}',
            'alert': alert
        })
    
    except Exception as e:
        print(f"Error creating alert: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/alerts/<int:alert_id>', methods=['DELETE'])
def delete_price_alert(alert_id):
    """Delete a price alert"""
    global price_alerts
    price_alerts = [a for a in price_alerts if a['id'] != alert_id]
    return jsonify({'message': f'Alert {alert_id} deleted'})


@app.route('/api/us/alerts/check')
def check_price_alerts():
    """Check all alerts and return triggered ones"""
    triggered = []
    
    for alert in price_alerts:
        if alert['triggered']:
            continue
        
        try:
            stock = yf.Ticker(alert['ticker'])
            hist = stock.history(period='1d')
            if hist.empty:
                continue
            
            current_price = float(hist['Close'].iloc[-1])
            alert['current_price'] = round(current_price, 2)
            
            if alert['type'] == 'above' and current_price >= alert['target_price']:
                alert['triggered'] = True
                triggered.append(alert)
            elif alert['type'] == 'below' and current_price <= alert['target_price']:
                alert['triggered'] = True
                triggered.append(alert)
                
        except Exception as e:
            continue
    
    return jsonify({
        'triggered': triggered,
        'count': len(triggered)
    })


@app.route('/api/us/market-alerts')
def get_market_alerts():
    """Get market-wide alerts based on VIX and major moves"""
    alerts = []
    
    try:
        # Check VIX level
        vix = yf.Ticker('^VIX')
        vix_hist = vix.history(period='2d')
        if len(vix_hist) >= 2:
            vix_current = float(vix_hist['Close'].iloc[-1])
            vix_prev = float(vix_hist['Close'].iloc[-2])
            vix_change = ((vix_current / vix_prev) - 1) * 100
            
            if vix_current > 25:
                alerts.append({
                    'type': 'warning',
                    'icon': '⚠️',
                    'title': 'VIX 경고',
                    'message': f'VIX가 {vix_current:.1f}로 높습니다. 시장 변동성에 주의하세요.',
                    'color': 'orange'
                })
            if vix_change > 15:
                alerts.append({
                    'type': 'danger',
                    'icon': '🔴',
                    'title': 'VIX 급등',
                    'message': f'VIX가 {vix_change:.1f}% 급등했습니다. 리스크 관리를 점검하세요.',
                    'color': 'red'
                })
        
        # Check major index moves
        indices = {'^GSPC': 'S&P 500', '^IXIC': 'NASDAQ'}
        for ticker, name in indices.items():
            try:
                idx = yf.Ticker(ticker)
                idx_hist = idx.history(period='2d')
                if len(idx_hist) >= 2:
                    current = float(idx_hist['Close'].iloc[-1])
                    prev = float(idx_hist['Close'].iloc[-2])
                    change = ((current / prev) - 1) * 100
                    
                    if change > 2:
                        alerts.append({
                            'type': 'success',
                            'icon': '🟢',
                            'title': f'{name} 강세',
                            'message': f'{name}이 {change:.2f}% 상승했습니다.',
                            'color': 'green'
                        })
                    elif change < -2:
                        alerts.append({
                            'type': 'danger',
                            'icon': '🔴',
                            'title': f'{name} 약세',
                            'message': f'{name}이 {change:.2f}% 하락했습니다.',
                            'color': 'red'
                        })
            except:
                continue
        
        if not alerts:
            alerts.append({
                'type': 'info',
                'icon': '✅',
                'title': '시장 정상',
                'message': '특이사항 없이 시장이 정상 운영 중입니다.',
                'color': 'green'
            })
        
    except Exception as e:
        print(f"Error checking market alerts: {e}")
    
    return jsonify({
        'alerts': alerts,
        'timestamp': datetime.now().isoformat()
    })


# Watchlist storage (in-memory)
watchlist = []


@app.route('/api/us/backtest', methods=['POST'])
def run_backtest():
    """Run a simple MA crossover backtest"""
    try:
        data = request.get_json() or {}
        ticker = data.get('ticker', 'SPY').upper()
        period = data.get('period', '1y')
        short_ma = int(data.get('short_ma', 20))
        long_ma = int(data.get('long_ma', 50))
        initial_capital = float(data.get('initial_capital', 10000))
        
        print(f"📊 Running backtest for {ticker}...")
        
        # Get historical data
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        
        if hist.empty or len(hist) < long_ma:
            return jsonify({'error': f'Not enough data for {ticker}'}), 404
        
        # Calculate moving averages
        hist['SMA_Short'] = hist['Close'].rolling(window=short_ma).mean()
        hist['SMA_Long'] = hist['Close'].rolling(window=long_ma).mean()
        hist = hist.dropna()
        
        # Generate signals
        hist['Signal'] = 0
        hist.loc[hist['SMA_Short'] > hist['SMA_Long'], 'Signal'] = 1
        hist.loc[hist['SMA_Short'] < hist['SMA_Long'], 'Signal'] = -1
        
        # Backtest logic
        position = 0
        capital = initial_capital
        shares = 0
        trades = []
        equity_curve = []
        
        for idx, row in hist.iterrows():
            price = row['Close']
            signal = row['Signal']
            
            # Buy signal
            if signal == 1 and position == 0:
                shares = capital / price
                position = 1
                trades.append({
                    'date': str(idx.date()),
                    'type': 'BUY',
                    'price': round(price, 2),
                    'shares': round(shares, 2)
                })
            
            # Sell signal  
            elif signal == -1 and position == 1:
                capital = shares * price
                trades.append({
                    'date': str(idx.date()),
                    'type': 'SELL',
                    'price': round(price, 2),
                    'value': round(capital, 2)
                })
                shares = 0
                position = 0
            
            # Track equity
            current_equity = capital if position == 0 else shares * price
            equity_curve.append({
                'time': str(idx.date()),
                'value': round(current_equity, 2)
            })
        
        # Final value
        final_value = capital if position == 0 else shares * hist['Close'].iloc[-1]
        total_return = ((final_value / initial_capital) - 1) * 100
        
        # Buy & hold comparison
        buy_hold_return = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
        
        # Calculate max drawdown
        peak = initial_capital
        max_dd = 0
        for eq in equity_curve:
            if eq['value'] > peak:
                peak = eq['value']
            dd = (peak - eq['value']) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        # Win rate
        wins = 0
        for i in range(0, len(trades) - 1, 2):
            if i + 1 < len(trades):
                if trades[i+1].get('value', 0) > trades[i]['price'] * trades[i]['shares']:
                    wins += 1
        total_trades = len(trades) // 2
        win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
        
        return jsonify({
            'ticker': ticker,
            'period': period,
            'strategy': f'SMA {short_ma}/{long_ma} Crossover',
            'initial_capital': initial_capital,
            'final_value': round(final_value, 2),
            'total_return': round(total_return, 2),
            'buy_hold_return': round(buy_hold_return, 2),
            'outperformance': round(total_return - buy_hold_return, 2),
            'max_drawdown': round(max_dd, 2),
            'total_trades': total_trades,
            'win_rate': round(win_rate, 1),
            'trades': trades[-10:],  # Last 10 trades
            'equity_curve': equity_curve[::5]  # Sample every 5th point
        })
    
    except Exception as e:
        print(f"Error running backtest: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/news/<ticker>')
def get_stock_news(ticker):
    """Get news for a stock using yfinance"""
    try:
        ticker = ticker.upper()
        stock = yf.Ticker(ticker)
        
        news_items = []
        try:
            # Try different methods to get news
            news = None
            try:
                news = stock.news
            except:
                pass
            
            if not news:
                try:
                    news = stock.get_news()
                except:
                    pass
            
            if news and isinstance(news, list):
                for item in news[:10]:
                    # Handle different news item formats
                    title = item.get('title', '') or item.get('headline', '')
                    publisher = item.get('publisher', '') or item.get('source', '')
                    link = item.get('link', '') or item.get('url', '')
                    
                    # Handle timestamp
                    timestamp = item.get('providerPublishTime') or item.get('datetime') or item.get('published_utc')
                    published_str = ''
                    if timestamp:
                        try:
                            if isinstance(timestamp, (int, float)):
                                published_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M')
                            else:
                                published_str = str(timestamp)[:16]
                        except:
                            pass
                    
                    if title:
                        news_items.append({
                            'title': title,
                            'publisher': publisher,
                            'link': link,
                            'published': published_str
                        })
        except Exception as e:
            print(f"Error getting news: {e}")
            traceback.print_exc()
        
        # If no news found, return sample news message
        if not news_items:
            news_items.append({
                'title': f'{ticker} 관련 최신 뉴스를 불러올 수 없습니다. yfinance 뉴스 API 제한일 수 있습니다.',
                'publisher': 'System',
                'link': f'https://finance.yahoo.com/quote/{ticker}/news',
                'published': datetime.now().strftime('%Y-%m-%d %H:%M')
            })
        
        return jsonify({
            'ticker': ticker,
            'news': news_items,
            'count': len(news_items)
        })
    
    except Exception as e:
        print(f"Error getting news for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/watchlist', methods=['GET'])
def get_watchlist():
    """Get watchlist with current prices"""
    global watchlist
    
    # Update prices
    for item in watchlist:
        try:
            stock = yf.Ticker(item['ticker'])
            hist = stock.history(period='2d')
            if len(hist) >= 2:
                current = float(hist['Close'].iloc[-1])
                prev = float(hist['Close'].iloc[-2])
                change_pct = ((current / prev) - 1) * 100
                item['current_price'] = round(current, 2)
                item['change_pct'] = round(change_pct, 2)
                item['pnl'] = round(((current / item['add_price']) - 1) * 100, 2)
        except:
            pass
    
    return jsonify({
        'watchlist': watchlist,
        'count': len(watchlist)
    })


@app.route('/api/us/watchlist', methods=['POST'])
def add_to_watchlist():
    """Add a stock to watchlist"""
    global watchlist
    
    try:
        data = request.get_json()
        ticker = data.get('ticker', '').upper()
        
        if not ticker:
            return jsonify({'error': 'Ticker required'}), 400
        
        # Check if already exists
        if any(w['ticker'] == ticker for w in watchlist):
            return jsonify({'error': f'{ticker} already in watchlist'}), 400
        
        # Get current price
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1d')
        if hist.empty:
            return jsonify({'error': f'Could not get price for {ticker}'}), 404
        
        price = float(hist['Close'].iloc[-1])
        
        # Get stock name
        info = {}
        try:
            info = stock.info
        except:
            pass
        
        item = {
            'id': len(watchlist) + 1,
            'ticker': ticker,
            'name': info.get('shortName', ticker),
            'add_price': round(price, 2),
            'current_price': round(price, 2),
            'change_pct': 0,
            'pnl': 0,
            'added_at': datetime.now().isoformat()
        }
        
        watchlist.append(item)
        
        return jsonify({
            'message': f'{ticker} added to watchlist',
            'item': item
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/watchlist/<int:item_id>', methods=['DELETE'])
def remove_from_watchlist(item_id):
    """Remove a stock from watchlist"""
    global watchlist
    watchlist = [w for w in watchlist if w['id'] != item_id]
    return jsonify({'message': f'Item {item_id} removed'})


# Performance tracking storage
portfolio_history = []


@app.route('/api/us/portfolio', methods=['GET'])
def get_portfolio():
    """Get portfolio performance history"""
    return jsonify({
        'history': portfolio_history,
        'count': len(portfolio_history)
    })


@app.route('/api/us/portfolio', methods=['POST'])
def record_portfolio():
    """Record current portfolio value"""
    global portfolio_history
    
    try:
        data = request.get_json()
        value = float(data.get('value', 0))
        note = data.get('note', '')
        
        if value <= 0:
            return jsonify({'error': 'Value must be positive'}), 400
        
        # Calculate return if we have history
        prev_value = portfolio_history[-1]['value'] if portfolio_history else value
        daily_return = ((value / prev_value) - 1) * 100 if prev_value else 0
        
        # Calculate total return from first entry
        first_value = portfolio_history[0]['value'] if portfolio_history else value
        total_return = ((value / first_value) - 1) * 100 if first_value else 0
        
        entry = {
            'id': len(portfolio_history) + 1,
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M'),
            'value': round(value, 2),
            'daily_return': round(daily_return, 2),
            'total_return': round(total_return, 2),
            'note': note
        }
        
        portfolio_history.append(entry)
        
        return jsonify({
            'message': 'Portfolio recorded',
            'entry': entry
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/portfolio/<int:entry_id>', methods=['DELETE'])
def delete_portfolio_entry(entry_id):
    """Delete a portfolio entry"""
    global portfolio_history
    portfolio_history = [p for p in portfolio_history if p['id'] != entry_id]
    return jsonify({'message': f'Entry {entry_id} deleted'})


@app.route('/api/us/ai-summary/<ticker>')
def get_us_ai_summary(ticker):
    """Get AI-generated summary for a stock with live fallback"""
    try:
        lang = request.args.get('lang', 'ko')
        ticker = ticker.upper()
        
        # Try to load cached summaries
        summary_path = os.path.join(DATA_DIR, 'ai_summaries.json')
        
        if not os.path.exists(summary_path):
            summary_path = os.path.join(os.path.dirname(DATA_DIR), 'ai_summaries.json')
        
        if os.path.exists(summary_path):
            with open(summary_path, 'r', encoding='utf-8') as f:
                summaries = json.load(f)
            
            if ticker in summaries:
                summary_data = summaries[ticker]
                if lang == 'en':
                    summary = summary_data.get('summary_en', summary_data.get('summary', ''))
                else:
                    summary = summary_data.get('summary_ko', summary_data.get('summary', ''))
                
                return jsonify({
                    'ticker': ticker,
                    'summary': summary,
                    'lang': lang,
                    'updated': summary_data.get('updated', '')
                })
        
        # Live fallback - generate summary from yfinance data
        print(f"📊 Generating live AI summary for {ticker}...")
        
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1mo')
        info = {}
        try:
            info = stock.info
        except:
            pass
        
        if hist.empty:
            return jsonify({'error': f'No data found for {ticker}'}), 404
        
        # Calculate metrics
        current = float(hist['Close'].iloc[-1])
        prev_day = float(hist['Close'].iloc[-2]) if len(hist) > 1 else current
        first = float(hist['Close'].iloc[0])
        
        change_1d = ((current / prev_day) - 1) * 100 if prev_day > 0 else 0
        change_1mo = ((current / first) - 1) * 100 if first > 0 else 0
        
        high_1mo = float(hist['High'].max())
        low_1mo = float(hist['Low'].min())
        avg_volume = float(hist['Volume'].mean())
        
        # Get company info
        name = info.get('shortName', ticker)
        sector = info.get('sector', get_sector(ticker))
        market_cap = info.get('marketCap', 0)
        pe_ratio = info.get('trailingPE', 0)
        
        # Format market cap
        if market_cap >= 1e12:
            cap_str = f"${market_cap/1e12:.1f}T"
        elif market_cap >= 1e9:
            cap_str = f"${market_cap/1e9:.1f}B"
        else:
            cap_str = f"${market_cap/1e6:.1f}M"
        
        # Format PE ratio
        pe_str = f"{pe_ratio:.1f}" if pe_ratio and pe_ratio > 0 else "N/A"
        
        # Generate recommendation
        if change_1mo > 10:
            rec_ko = "강력 매수 - 강한 상승 모멘텀"
            rec_en = "Strong Buy - Strong upward momentum"
            outlook_ko = "긍정적"
            outlook_en = "Bullish"
        elif change_1mo > 5:
            rec_ko = "매수 - 양호한 상승세"
            rec_en = "Buy - Good uptrend"
            outlook_ko = "긍정적"
            outlook_en = "Bullish"
        elif change_1mo > 0:
            rec_ko = "보유 - 안정적 흐름"
            rec_en = "Hold - Stable trend"
            outlook_ko = "중립"
            outlook_en = "Neutral"
        elif change_1mo > -5:
            rec_ko = "관망 - 조정 구간"
            rec_en = "Watch - Correction phase"
            outlook_ko = "주의"
            outlook_en = "Cautious"
        else:
            rec_ko = "비중축소 - 하락 추세"
            rec_en = "Reduce - Downtrend"
            outlook_ko = "부정적"
            outlook_en = "Bearish"
        
        if lang == 'en':
            summary = f"""📈 **{name} ({ticker}) Analysis**

**Company Overview:**
• Sector: {sector}
• Market Cap: {cap_str}
• P/E Ratio: {pe_str}

**Price Performance:**
• Current Price: ${current:.2f}
• 1-Day Change: {change_1d:+.2f}%
• 1-Month Change: {change_1mo:+.2f}%
• 1-Month Range: ${low_1mo:.2f} - ${high_1mo:.2f}

**Technical Analysis:**
• Trend: {'Uptrend' if change_1mo > 0 else 'Downtrend'}
• Volatility: {'High' if (high_1mo - low_1mo) / current > 0.15 else 'Normal'}
• Volume: {'Above Average' if hist['Volume'].iloc[-1] > avg_volume else 'Below Average'}

**Recommendation:** {rec_en}
**Outlook:** {outlook_en}

**Key Points:**
• {'Stock is trading near 1-month highs - consider taking partial profits' if current > high_1mo * 0.95 else 'Stock has room to run to previous highs'}
• {'Strong buying pressure indicated by volume' if hist['Volume'].iloc[-1] > avg_volume * 1.2 else 'Monitor for volume confirmation'}"""
        else:
            summary = f"""📈 **{name} ({ticker}) 분석**

**기업 개요:**
• 섹터: {sector}
• 시가총액: {cap_str}
• P/E 비율: {pe_str}

**주가 동향:**
• 현재가: ${current:.2f}
• 1일 변동: {change_1d:+.2f}%
• 1개월 변동: {change_1mo:+.2f}%
• 1개월 범위: ${low_1mo:.2f} - ${high_1mo:.2f}

**기술적 분석:**
• 추세: {'상승 추세' if change_1mo > 0 else '하락 추세'}
• 변동성: {'높음' if (high_1mo - low_1mo) / current > 0.15 else '보통'}
• 거래량: {'평균 상회' if hist['Volume'].iloc[-1] > avg_volume else '평균 하회'}

**투자 의견:** {rec_ko}
**전망:** {outlook_ko}

**핵심 포인트:**
• {'1개월 고점 근처에서 거래 중 - 일부 차익실현 고려' if current > high_1mo * 0.95 else '이전 고점까지 상승 여력 있음'}
• {'거래량 증가로 매수세 강함' if hist['Volume'].iloc[-1] > avg_volume * 1.2 else '거래량 추이 모니터링 필요'}"""
        
        return jsonify({
            'ticker': ticker,
            'summary': summary,
            'lang': lang,
            'updated': datetime.now().isoformat()
        })
    
    except Exception as e:
        print(f"Error getting AI summary for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/calendar')
def get_us_calendar():
    """Get weekly economic calendar with live fallback"""
    try:
        calendar_path = os.path.join(DATA_DIR, 'weekly_calendar.json')
        
        if not os.path.exists(calendar_path):
            calendar_path = os.path.join(os.path.dirname(DATA_DIR), 'weekly_calendar.json')
        
        if os.path.exists(calendar_path):
            with open(calendar_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return jsonify(data)
        
        # Live fallback - generate sample calendar
        from datetime import timedelta
        today = datetime.now()
        start_of_week = today - timedelta(days=today.weekday())
        
        # Common economic events
        events = [
            {'date': (start_of_week).strftime('%Y-%m-%d'), 'event': 'ISM Manufacturing PMI', 'impact': 'High', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=1)).strftime('%Y-%m-%d'), 'event': 'JOLTS Job Openings', 'impact': 'Medium', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=2)).strftime('%Y-%m-%d'), 'event': 'ADP Employment Change', 'impact': 'High', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=2)).strftime('%Y-%m-%d'), 'event': 'ISM Services PMI', 'impact': 'High', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=3)).strftime('%Y-%m-%d'), 'event': 'Initial Jobless Claims', 'impact': 'Medium', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=4)).strftime('%Y-%m-%d'), 'event': 'Non-Farm Payrolls', 'impact': 'High', 'type': 'Economic'},
            {'date': (start_of_week + timedelta(days=4)).strftime('%Y-%m-%d'), 'event': 'Unemployment Rate', 'impact': 'High', 'type': 'Economic'},
        ]
        
        # Add some earnings events
        earnings = [
            {'date': (start_of_week + timedelta(days=1)).strftime('%Y-%m-%d'), 'event': 'AAPL Earnings', 'impact': 'High', 'type': 'Earnings'},
            {'date': (start_of_week + timedelta(days=2)).strftime('%Y-%m-%d'), 'event': 'MSFT Earnings', 'impact': 'High', 'type': 'Earnings'},
            {'date': (start_of_week + timedelta(days=3)).strftime('%Y-%m-%d'), 'event': 'GOOGL Earnings', 'impact': 'High', 'type': 'Earnings'},
        ]
        
        all_events = events + earnings
        all_events.sort(key=lambda x: x['date'])
        
        return jsonify({
            'week_start': start_of_week.strftime('%Y-%m-%d'),
            'week_end': (start_of_week + timedelta(days=6)).strftime('%Y-%m-%d'),
            'events': all_events,
            'generated': True
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/history-dates')
def get_us_history_dates():
    """Get list of available historical analysis dates"""
    try:
        history_dir = os.path.join(DATA_DIR, 'history')
        
        if not os.path.exists(history_dir):
            return jsonify({'dates': []})
        
        dates = []
        for f in os.listdir(history_dir):
            if f.startswith('picks_') and f.endswith('.json'):
                date_str = f[6:-5]
                dates.append(date_str)
        
        dates.sort(reverse=True)
        
        return jsonify({
            'dates': dates,
            'count': len(dates)
        })
    
    except Exception as e:
        print(f"Error getting history dates: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/history/<date>')
def get_us_history_by_date(date):
    """Get picks from a specific historical date"""
    try:
        import math
        
        history_file = os.path.join(DATA_DIR, 'history', f'picks_{date}.json')
        
        if not os.path.exists(history_file):
            return jsonify({'error': f'No analysis found for {date}'}), 404
        
        with open(history_file, 'r', encoding='utf-8') as f:
            snapshot = json.load(f)
        
        # Get current prices
        tickers = [p['ticker'] for p in snapshot['picks']]
        current_prices = {}
        
        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                if not hist.empty:
                    current_prices[ticker] = round(float(hist['Close'].dropna().iloc[-1]), 2)
            except:
                pass
        
        # Add performance
        picks_with_perf = []
        for pick in snapshot['picks']:
            ticker = pick['ticker']
            price_at_rec = pick.get('price_at_analysis', 0) or 0
            current_price = current_prices.get(ticker, price_at_rec) or price_at_rec
            
            if isinstance(price_at_rec, float) and math.isnan(price_at_rec):
                price_at_rec = 0
            if isinstance(current_price, float) and math.isnan(current_price):
                current_price = price_at_rec
            
            if price_at_rec > 0:
                change_pct = ((current_price / price_at_rec) - 1) * 100
            else:
                change_pct = 0
            
            picks_with_perf.append({
                **pick,
                'sector': get_sector(ticker),
                'current_price': round(current_price, 2),
                'price_at_rec': round(price_at_rec, 2),
                'change_since_rec': round(change_pct, 2)
            })
        
        changes = [p['change_since_rec'] for p in picks_with_perf if p['price_at_rec'] > 0]
        avg_perf = round(sum(changes) / len(changes), 2) if changes else 0
        
        return jsonify({
            'analysis_date': snapshot.get('analysis_date', date),
            'top_picks': picks_with_perf,
            'summary': {
                'total': len(picks_with_perf),
                'avg_performance': avg_perf
            }
        })
    
    except Exception as e:
        print(f"Error getting history for {date}: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/us/technical-indicators/<ticker>')
def get_technical_indicators(ticker):
    """Get technical indicators (RSI, MACD, Bollinger Bands)"""
    try:
        period = request.args.get('period', '1y')
        
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        
        if hist.empty:
            return jsonify({'error': f'No data found for {ticker}'}), 404
        
        df = hist.reset_index()
        close = df['Close']
        high = df['High']
        low = df['Low']
        
        # RSI (14-period)
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # MACD (12, 26, 9)
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        df['macd_line'] = ema12 - ema26
        df['signal_line'] = df['macd_line'].ewm(span=9, adjust=False).mean()
        df['macd_histogram'] = df['macd_line'] - df['signal_line']
        
        # Bollinger Bands (20-period, 2 std)
        df['bb_middle'] = close.rolling(window=20).mean()
        bb_std = close.rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
        
        # Support & Resistance (simple pivot-based)
        supports = []
        resistances = []
        window = 20
        
        for i in range(window, len(df) - window):
            low_window = low.iloc[i-window:i+window+1]
            high_window = high.iloc[i-window:i+window+1]
            
            if low.iloc[i] == low_window.min():
                supports.append(float(low.iloc[i]))
            if high.iloc[i] == high_window.max():
                resistances.append(float(high.iloc[i]))
        
        # Cluster levels
        def cluster_levels(levels, threshold=0.02):
            if not levels:
                return []
            levels = sorted(levels)
            clusters = []
            current = [levels[0]]
            
            for level in levels[1:]:
                if (level - current[0]) / current[0] < threshold:
                    current.append(level)
                else:
                    clusters.append(sum(current) / len(current))
                    current = [level]
            clusters.append(sum(current) / len(current))
            return [round(c, 2) for c in clusters[-5:]]
        
        supports = cluster_levels(supports)
        resistances = cluster_levels(resistances)
        
        # Make series
        def make_series(dates, values):
            result = []
            for date, val in zip(dates, values):
                if pd.notna(val):
                    result.append({
                        'time': int(date.timestamp()),
                        'value': round(float(val), 2)
                    })
            return result
        
        return jsonify({
            'ticker': ticker,
            'rsi': make_series(df['Date'], df['rsi']),
            'macd': {
                'macd_line': make_series(df['Date'], df['macd_line']),
                'signal_line': make_series(df['Date'], df['signal_line']),
                'histogram': make_series(df['Date'], df['macd_histogram'])
            },
            'bollinger': {
                'upper': make_series(df['Date'], df['bb_upper']),
                'middle': make_series(df['Date'], df['bb_middle']),
                'lower': make_series(df['Date'], df['bb_lower'])
            },
            'support_resistance': {
                'support': supports,
                'resistance': resistances
            }
        })
    
    except Exception as e:
        print(f"Error getting technical indicators for {ticker}: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print('🚀 US Stock Analysis Dashboard')
    print(f'📁 Data directory: {DATA_DIR}')
    print('💻 Starting Flask server on http://localhost:5001')
    app.run(port=5001, debug=True, use_reloader=False)
