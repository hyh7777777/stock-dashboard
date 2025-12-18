#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US ETF Flow Analysis
Analyzes ETF fund flows using volume and price data
Generates AI analysis using Gemini
"""

import os
import json
import pandas as pd
import numpy as np
import yfinance as yf
import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from tqdm import tqdm
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Logging Configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ETFFlowAnalyzer:
    """
    Analyze ETF fund flows using volume and price patterns
    Generates AI-powered analysis using Gemini
    """
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_csv = os.path.join(data_dir, 'us_etf_flows.csv')
        self.output_json = os.path.join(data_dir, 'etf_flow_analysis.json')
        
        # Major ETFs to track (24 ETFs)
        self.etfs = {
            # Market Index ETFs
            'SPY': {'name': 'S&P 500', 'category': 'Market Index', 'weight': 1.0},
            'QQQ': {'name': 'NASDAQ 100', 'category': 'Market Index', 'weight': 0.9},
            'IWM': {'name': 'Russell 2000', 'category': 'Market Index', 'weight': 0.7},
            'DIA': {'name': 'Dow Jones', 'category': 'Market Index', 'weight': 0.6},
            
            # Sector ETFs
            'XLK': {'name': 'Technology', 'category': 'Sector', 'weight': 0.8},
            'XLF': {'name': 'Financials', 'category': 'Sector', 'weight': 0.7},
            'XLE': {'name': 'Energy', 'category': 'Sector', 'weight': 0.7},
            'XLV': {'name': 'Healthcare', 'category': 'Sector', 'weight': 0.7},
            'XLI': {'name': 'Industrials', 'category': 'Sector', 'weight': 0.6},
            'XLY': {'name': 'Consumer Disc.', 'category': 'Sector', 'weight': 0.6},
            'XLP': {'name': 'Consumer Staples', 'category': 'Sector', 'weight': 0.5},
            'XLU': {'name': 'Utilities', 'category': 'Sector', 'weight': 0.5},
            
            # Thematic ETFs
            'ARKK': {'name': 'Innovation', 'category': 'Thematic', 'weight': 0.6},
            'SOXX': {'name': 'Semiconductors', 'category': 'Thematic', 'weight': 0.7},
            'IBB': {'name': 'Biotech', 'category': 'Thematic', 'weight': 0.6},
            
            # International
            'EEM': {'name': 'Emerging Markets', 'category': 'International', 'weight': 0.6},
            'EFA': {'name': 'Developed Markets', 'category': 'International', 'weight': 0.5},
            'FXI': {'name': 'China', 'category': 'International', 'weight': 0.5},
            
            # Fixed Income
            'TLT': {'name': '20+ Year Treasury', 'category': 'Fixed Income', 'weight': 0.6},
            'HYG': {'name': 'High Yield Bond', 'category': 'Fixed Income', 'weight': 0.5},
            
            # Commodities
            'GLD': {'name': 'Gold', 'category': 'Commodity', 'weight': 0.6},
            'USO': {'name': 'Oil', 'category': 'Commodity', 'weight': 0.5},
            'SLV': {'name': 'Silver', 'category': 'Commodity', 'weight': 0.4},
            
            # Volatility
            'VXX': {'name': 'VIX Short-Term', 'category': 'Volatility', 'weight': 0.4},
        }
        
        # Gemini API
        self.gemini_api_key = os.getenv('GOOGLE_API_KEY')
        self.gemini_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    
    def calculate_flow_proxy(self, df: pd.DataFrame) -> Dict:
        """
        Calculate ETF flow proxy based on volume and price patterns
        Returns flow score and analysis
        """
        if len(df) < 20:
            return None
        
        df = df.sort_values('Date').reset_index(drop=True)
        
        # Calculate OBV
        obv = [0]
        for i in range(1, len(df)):
            if df['Close'].iloc[i] > df['Close'].iloc[i-1]:
                obv.append(obv[-1] + df['Volume'].iloc[i])
            elif df['Close'].iloc[i] < df['Close'].iloc[i-1]:
                obv.append(obv[-1] - df['Volume'].iloc[i])
            else:
                obv.append(obv[-1])
        
        # OBV trend (20-day)
        obv_change = (obv[-1] - obv[-20]) / abs(obv[-20]) * 100 if obv[-20] != 0 else 0
        
        # Volume trend
        vol_5d = df['Volume'].tail(5).mean()
        vol_20d = df['Volume'].tail(20).mean()
        vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1
        
        # Price momentum
        price_5d = (df['Close'].iloc[-1] / df['Close'].iloc[-6] - 1) * 100 if len(df) >= 6 else 0
        price_20d = (df['Close'].iloc[-1] / df['Close'].iloc[-21] - 1) * 100 if len(df) >= 21 else 0
        
        # Flow Score calculation (0-100)
        score = 50
        
        # OBV contribution (max ±20)
        if obv_change > 15:
            score += 20
        elif obv_change > 8:
            score += 15
        elif obv_change > 3:
            score += 10
        elif obv_change < -15:
            score -= 20
        elif obv_change < -8:
            score -= 15
        elif obv_change < -3:
            score -= 10
        
        # Volume surge with price up = strong inflow (max ±15)
        if vol_ratio > 1.5 and price_5d > 0:
            score += 15
        elif vol_ratio > 1.2 and price_5d > 0:
            score += 10
        elif vol_ratio > 1.5 and price_5d < 0:
            score -= 10  # High volume selloff
        elif vol_ratio < 0.7:
            score -= 5  # Low interest
        
        # Price momentum (max ±15)
        if price_20d > 5:
            score += 15
        elif price_20d > 2:
            score += 10
        elif price_20d < -5:
            score -= 15
        elif price_20d < -2:
            score -= 10
        
        score = max(0, min(100, score))
        
        # Determine flow stage
        if score >= 75:
            stage = "Strong Inflow"
        elif score >= 60:
            stage = "Inflow"
        elif score >= 45:
            stage = "Neutral"
        elif score >= 30:
            stage = "Outflow"
        else:
            stage = "Strong Outflow"
        
        return {
            'current_price': round(df['Close'].iloc[-1], 2),
            'price_change_5d': round(price_5d, 2),
            'price_change_20d': round(price_20d, 2),
            'vol_ratio': round(vol_ratio, 2),
            'obv_change_20d': round(obv_change, 2),
            'flow_score': round(score, 1),
            'flow_stage': stage,
            'latest_date': df['Date'].iloc[-1].strftime('%Y-%m-%d')
        }
    
    def analyze_etf_flows(self) -> pd.DataFrame:
        """Analyze all tracked ETFs"""
        logger.info("📊 Analyzing ETF flows...")
        
        results = []
        tickers = list(self.etfs.keys())
        
        for ticker in tqdm(tickers, desc="Fetching ETF data"):
            try:
                etf = yf.Ticker(ticker)
                hist = etf.history(period='3mo')
                
                if hist.empty:
                    continue
                
                hist = hist.reset_index()
                flow_data = self.calculate_flow_proxy(hist)
                
                if flow_data:
                    info = self.etfs[ticker]
                    result = {
                        'ticker': ticker,
                        'name': info['name'],
                        'category': info['category'],
                        **flow_data
                    }
                    results.append(result)
                    
            except Exception as e:
                logger.debug(f"Error analyzing {ticker}: {e}")
                continue
        
        return pd.DataFrame(results)
    
    def generate_ai_analysis(self, results_df: pd.DataFrame) -> Dict:
        """Generate AI-powered analysis using Gemini"""
        if not self.gemini_api_key:
            logger.warning("⚠️ GOOGLE_API_KEY not set. Skipping AI analysis.")
            return {'analysis': 'API key not configured'}
        
        # Prepare summary for AI
        inflows = results_df[results_df['flow_stage'].str.contains('Inflow')]
        outflows = results_df[results_df['flow_stage'].str.contains('Outflow')]
        
        inflow_summary = ", ".join([
            f"{row['ticker']}({row['name']}): {row['flow_score']}" 
            for _, row in inflows.nlargest(5, 'flow_score').iterrows()
        ])
        
        outflow_summary = ", ".join([
            f"{row['ticker']}({row['name']}): {row['flow_score']}" 
            for _, row in outflows.nsmallest(5, 'flow_score').iterrows()
        ])
        
        # Category summary
        category_avg = results_df.groupby('category')['flow_score'].mean().round(1).to_dict()
        category_summary = ", ".join([f"{k}: {v}" for k, v in category_avg.items()])
        
        prompt = f"""ETF 자금 흐름 분석 요약을 제공합니다.

**자금 유입 상위 5개 ETF:**
{inflow_summary}

**자금 유출 상위 5개 ETF:**
{outflow_summary}

**카테고리별 평균 점수 (0~100, 50=중립):**
{category_summary}

위 데이터를 바탕으로 다음을 분석해주세요:
1. 현재 시장 자금 흐름의 핵심 트렌드 (2-3문장)
2. 주목해야 할 섹터/자산군 (2-3문장)
3. 투자 전략적 시사점 (2-3문장)

한국어로 작성하고, 이모지를 적절히 사용해주세요."""

        try:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1000}
            }
            
            response = requests.post(
                f"{self.gemini_url}?key={self.gemini_api_key}",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                analysis = response.json()['candidates'][0]['content']['parts'][0]['text']
                return {'analysis': analysis, 'success': True}
            else:
                return {'analysis': f'API Error: {response.status_code}', 'success': False}
                
        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            return {'analysis': str(e), 'success': False}
    
    def run(self) -> pd.DataFrame:
        """Run complete ETF flow analysis"""
        logger.info("🚀 Starting ETF Flow Analysis...")
        
        # 1. Analyze all ETFs
        results_df = self.analyze_etf_flows()
        
        if results_df.empty:
            logger.error("❌ No ETF data retrieved")
            return pd.DataFrame()
        
        # 2. Save CSV results
        results_df.to_csv(self.output_csv, index=False)
        logger.info(f"✅ Saved ETF flows to {self.output_csv}")
        
        # 3. Generate AI analysis
        ai_analysis = self.generate_ai_analysis(results_df)
        
        # 4. Create comprehensive JSON output
        output = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_etfs': len(results_df),
                'avg_flow_score': round(results_df['flow_score'].mean(), 1),
                'strong_inflows': len(results_df[results_df['flow_stage'] == 'Strong Inflow']),
                'strong_outflows': len(results_df[results_df['flow_stage'] == 'Strong Outflow']),
            },
            'by_category': {},
            'top_inflows': results_df.nlargest(5, 'flow_score')[['ticker', 'name', 'flow_score', 'flow_stage']].to_dict('records'),
            'top_outflows': results_df.nsmallest(5, 'flow_score')[['ticker', 'name', 'flow_score', 'flow_stage']].to_dict('records'),
            'ai_analysis': ai_analysis.get('analysis', ''),
            'all_etfs': results_df.to_dict('records')
        }
        
        # Category breakdown
        for category in results_df['category'].unique():
            cat_data = results_df[results_df['category'] == category]
            output['by_category'][category] = {
                'avg_score': round(cat_data['flow_score'].mean(), 1),
                'etfs': cat_data[['ticker', 'name', 'flow_score']].to_dict('records')
            }
        
        # 5. Save JSON
        with open(self.output_json, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Saved analysis to {self.output_json}")
        
        # 6. Print summary
        logger.info("\n📊 ETF Flow Summary:")
        logger.info(f"   Average Flow Score: {output['summary']['avg_flow_score']}")
        logger.info(f"   Strong Inflows: {output['summary']['strong_inflows']}")
        logger.info(f"   Strong Outflows: {output['summary']['strong_outflows']}")
        
        return results_df


def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ETF Flow Analysis')
    parser.add_argument('--dir', default='.', help='Data directory')
    args = parser.parse_args()
    
    analyzer = ETFFlowAnalyzer(data_dir=args.dir)
    results = analyzer.run()
    
    if not results.empty:
        print("\n🔥 Top 5 Inflows:")
        for _, row in results.nlargest(5, 'flow_score').iterrows():
            print(f"   {row['ticker']} ({row['name']}): {row['flow_score']} - {row['flow_stage']}")
        
        print("\n❄️ Top 5 Outflows:")
        for _, row in results.nsmallest(5, 'flow_score').iterrows():
            print(f"   {row['ticker']} ({row['name']}): {row['flow_score']} - {row['flow_stage']}")


if __name__ == "__main__":
    main()
