#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Macro Market Analyzer
- Collects macro indicators (VIX, Yields, Commodities, etc.)
- Uses Gemini AI to generate investment strategy
"""

import os
import json
import requests
import yfinance as yf
import logging
from datetime import datetime
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load .env
load_dotenv()
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MacroDataCollector:
    """Collect macro market data from various sources"""
    
    def __init__(self):
        self.macro_tickers = {
            'VIX': '^VIX',
            'DXY': 'DX-Y.NYB',
            '2Y_Yield': '^IRX',
            '10Y_Yield': '^TNX',
            'GOLD': 'GC=F',
            'OIL': 'CL=F',
            'BTC': 'BTC-USD',
            'SPY': 'SPY',
            'QQQ': 'QQQ',
            'IWM': 'IWM',
            'TLT': 'TLT'
        }
    
    def get_current_macro_data(self) -> Dict:
        """Get current macro indicator values"""
        logger.info("📊 Fetching macro data...")
        macro_data = {}
        
        try:
            tickers = list(self.macro_tickers.values())
            data = yf.download(tickers, period='5d', progress=False)
            
            for name, ticker in self.macro_tickers.items():
                try:
                    if ticker not in data['Close'].columns:
                        continue
                        
                    hist = data['Close'][ticker].dropna()
                    if len(hist) < 2:
                        continue
                    
                    val = hist.iloc[-1]
                    prev = hist.iloc[-2]
                    change = ((val / prev) - 1) * 100
                    
                    # 52w High/Low
                    try:
                        full_hist = yf.Ticker(ticker).history(period='1y')
                        high = full_hist['High'].max() if not full_hist.empty else val
                        low = full_hist['Low'].min() if not full_hist.empty else val
                        pct_high = ((val / high) - 1) * 100 if high > 0 else 0
                        pct_low = ((val / low) - 1) * 100 if low > 0 else 0
                    except:
                        high = val
                        low = val
                        pct_high = 0
                        pct_low = 0
                    
                    macro_data[name] = {
                        'value': round(val, 2),
                        'change_1d': round(change, 2),
                        'high_52w': round(high, 2),
                        'low_52w': round(low, 2),
                        'pct_from_high': round(pct_high, 1),
                        'pct_from_low': round(pct_low, 1)
                    }
                except Exception as e:
                    logger.debug(f"Error processing {name}: {e}")
                    continue
            
            # Yield Spread (2Y-10Y)
            if '2Y_Yield' in macro_data and '10Y_Yield' in macro_data:
                spread = macro_data['10Y_Yield']['value'] - macro_data['2Y_Yield']['value']
                macro_data['YieldSpread'] = {
                    'value': round(spread, 2),
                    'change_1d': 0,
                    'interpretation': 'Inverted' if spread < 0 else 'Normal'
                }
            
            # Fear & Greed Index (approximation based on VIX)
            if 'VIX' in macro_data:
                vix_val = macro_data['VIX']['value']
                if vix_val < 12:
                    fear_greed = 90
                    sentiment = "Extreme Greed"
                elif vix_val < 15:
                    fear_greed = 70
                    sentiment = "Greed"
                elif vix_val < 20:
                    fear_greed = 50
                    sentiment = "Neutral"
                elif vix_val < 30:
                    fear_greed = 30
                    sentiment = "Fear"
                else:
                    fear_greed = 10
                    sentiment = "Extreme Fear"
                
                macro_data['FearGreed'] = {
                    'value': fear_greed,
                    'sentiment': sentiment,
                    'based_on': 'VIX approximation'
                }
            
        except Exception as e:
            logger.error(f"Error fetching macro data: {e}")
        
        return macro_data

    def get_macro_news(self) -> List[Dict]:
        """Fetch macro news from Google RSS"""
        news = []
        try:
            import xml.etree.ElementTree as ET
            
            url = "https://news.google.com/rss/search?q=Federal+Reserve+Economy+Market&hl=en-US&gl=US&ceid=US:en"
            resp = requests.get(url, timeout=10)
            
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall('.//item')[:10]:
                    title = item.find('title')
                    pub_date = item.find('pubDate')
                    source = item.find('source')
                    
                    news.append({
                        'title': title.text if title is not None else 'N/A',
                        'published': pub_date.text if pub_date is not None else 'N/A',
                        'source': source.text if source is not None else 'Google News'
                    })
                    
        except Exception as e:
            logger.debug(f"Error fetching news: {e}")
        
        return news
        
    def get_historical_patterns(self) -> List[Dict]:
        """Get historical market patterns for context"""
        return [
            {
                'event': 'Fed Pivot Signal (2023)',
                'conditions': 'VIX declining from highs, Yields peaking, Dollar weakening',
                'outcome': {'SPY_3m': '+15%', 'best_sectors': ['Tech', 'Comm Services']}
            },
            {
                'event': 'Rate Hike Pause (2023)',
                'conditions': 'Inflation cooling, Employment strong, VIX < 15',
                'outcome': {'SPY_3m': '+12%', 'best_sectors': ['Technology', 'Consumer Discretionary']}
            },
            {
                'event': 'Recession Fears (2022)',
                'conditions': 'Inverted yield curve, VIX > 25, Dollar strengthening',
                'outcome': {'SPY_3m': '-10%', 'defensive_sectors': ['Utilities', 'Healthcare', 'Consumer Staples']}
            }
        ]


class MacroAIAnalyzer:
    """Gemini AI Analysis for Macro Data"""
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        self.url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    
    def analyze(self, data: Dict, news: List, patterns: List, lang: str = 'ko') -> str:
        """Generate AI analysis of macro conditions"""
        if not self.api_key:
            return "⚠️ GOOGLE_API_KEY not configured. Please set it in .env file."
        
        prompt = self._build_prompt(data, news, patterns, lang)
        
        try:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 2000
                }
            }
            
            resp = requests.post(
                f"{self.url}?key={self.api_key}",
                json=payload,
                timeout=30
            )
            
            if resp.status_code == 200:
                return resp.json()['candidates'][0]['content']['parts'][0]['text']
            else:
                return f"API Error: {resp.status_code} - {resp.text[:200]}"
                
        except Exception as e:
            return f"Error generating analysis: {e}"
    
    def _build_prompt(self, data: Dict, news: List, patterns: List, lang: str) -> str:
        """Build analysis prompt"""
        # Format metrics
        metrics_lines = []
        for name, values in data.items():
            if isinstance(values, dict) and 'value' in values:
                change = values.get('change_1d', 0)
                change_str = f"+{change}%" if change > 0 else f"{change}%"
                metrics_lines.append(f"- {name}: {values['value']} ({change_str})")
        
        metrics = "\n".join(metrics_lines)
        
        # Format news
        headlines = "\n".join([f"- {n['title']}" for n in news[:5]])
        
        # Format patterns
        pattern_str = "\n".join([f"- {p['event']}: {p['conditions']}" for p in patterns[:2]])
        
        if lang == 'en':
            return f"""You are a macro market analyst. Analyze the current market conditions and provide investment strategy.

**Current Macro Indicators:**
{metrics}

**Recent Market News:**
{headlines}

**Historical Patterns for Reference:**
{pattern_str}

Please provide:
1. **Market Summary** (2-3 sentences): Current macro environment assessment
2. **Opportunity Sectors** (2-3 sentences): Which sectors benefit from current conditions
3. **Key Risks** (2-3 sentences): What could go wrong
4. **Strategy Recommendation** (3-4 sentences): Specific actionable advice

Be concise and data-driven. Use emojis sparingly for emphasis."""

        else:
            return f"""당신은 거시경제 시장 분석가입니다. 현재 시장 상황을 분석하고 투자 전략을 제안하세요.

**현재 매크로 지표:**
{metrics}

**최근 시장 뉴스:**
{headlines}

**참고할 과거 패턴:**
{pattern_str}

다음 형식으로 분석을 제공해주세요:
1. **시장 요약** (2-3문장): 현재 거시경제 환경 평가
2. **기회 섹터** (2-3문장): 현재 환경에서 수혜를 받을 섹터
3. **주요 리스크** (2-3문장): 주의해야 할 위험 요소
4. **전략 제안** (3-4문장): 구체적인 실행 가능한 조언

데이터에 기반한 간결한 분석을 제공하세요. 이모지는 적절히 사용해주세요."""


class MultiModelAnalyzer:
    """Complete macro analysis pipeline"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.collector = MacroDataCollector()
        self.gemini = MacroAIAnalyzer()
        self.output_file = os.path.join(data_dir, 'macro_analysis.json')
        self.output_file_en = os.path.join(data_dir, 'macro_analysis_en.json')
    
    def run(self):
        """Run complete macro analysis"""
        logger.info("🚀 Starting Macro Market Analysis...")
        
        # Collect data
        data = self.collector.get_current_macro_data()
        news = self.collector.get_macro_news()
        patterns = self.collector.get_historical_patterns()
        
        logger.info(f"📊 Collected {len(data)} macro indicators")
        logger.info(f"📰 Collected {len(news)} news items")
        
        # Generate AI analysis (Korean)
        logger.info("🤖 Generating AI analysis (Korean)...")
        analysis_ko = self.gemini.analyze(data, news, patterns, 'ko')
        
        # Generate AI analysis (English)
        logger.info("🤖 Generating AI analysis (English)...")
        analysis_en = self.gemini.analyze(data, news, patterns, 'en')
        
        # Create Korean output
        output_ko = {
            'timestamp': datetime.now().isoformat(),
            'macro_indicators': data,
            'recent_news': news[:5],
            'historical_patterns': patterns,
            'ai_analysis': analysis_ko
        }
        
        # Save Korean version
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output_ko, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Saved Korean analysis to {self.output_file}")
        
        # Create English output
        output_en = {
            'timestamp': datetime.now().isoformat(),
            'macro_indicators': data,
            'recent_news': news[:5],
            'historical_patterns': patterns,
            'ai_analysis': analysis_en
        }
        
        # Save English version
        with open(self.output_file_en, 'w', encoding='utf-8') as f:
            json.dump(output_en, f, indent=2)
        logger.info(f"✅ Saved English analysis to {self.output_file_en}")
        
        # Print summary
        print("\n📊 Macro Indicators Summary:")
        for name, values in list(data.items())[:8]:
            if isinstance(values, dict) and 'value' in values:
                change = values.get('change_1d', 0)
                emoji = "🟢" if change > 0 else "🔴" if change < 0 else "⚪"
                print(f"   {emoji} {name}: {values['value']} ({change:+.2f}%)")
        
        print("\n🤖 AI Analysis Preview:")
        print(analysis_ko[:500] + "..." if len(analysis_ko) > 500 else analysis_ko)
        
        return output_ko


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Macro Market Analyzer')
    parser.add_argument('--dir', default='.', help='Data directory')
    args = parser.parse_args()
    
    analyzer = MultiModelAnalyzer(data_dir=args.dir)
    analyzer.run()


if __name__ == "__main__":
    main()
