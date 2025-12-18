#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Stock Summary Generator
Generates investment summaries using Gemini AI
"""

import os
import json
import logging
import time
import requests
import pandas as pd
from datetime import datetime
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class NewsCollector:
    """Collect recent news for stocks"""
    
    def get_news(self, ticker: str) -> list:
        """Get recent news for a ticker from Google News RSS"""
        news = []
        try:
            import xml.etree.ElementTree as ET
            
            url = f"https://news.google.com/rss/search?q={ticker}+stock&hl=en-US&gl=US&ceid=US:en"
            resp = requests.get(url, timeout=5)
            
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall('.//item')[:5]:
                    title = item.find('title')
                    pub_date = item.find('pubDate')
                    
                    news.append({
                        'title': title.text if title is not None else 'N/A',
                        'published': pub_date.text if pub_date is not None else 'N/A'
                    })
                    
        except Exception as e:
            logger.debug(f"Error fetching news for {ticker}: {e}")
        
        return news


class GeminiGenerator:
    """Generate AI summaries using Gemini"""
    
    def __init__(self):
        self.key = os.getenv('GOOGLE_API_KEY')
        self.url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        
    def generate(self, ticker: str, data: dict, news: list, lang: str = 'ko') -> str:
        """Generate investment summary for a stock"""
        if not self.key:
            return "⚠️ API Key not configured"
        
        # Build context
        news_txt = "\n".join([f"- {n['title']}" for n in news[:3]]) if news else "No recent news"
        
        # Score information
        score_info = f"""
- Composite Score: {data.get('composite_score', 'N/A')}/100
- Grade: {data.get('grade', 'N/A')}
- Supply/Demand Score: {data.get('sd_score', 'N/A')}
- Institutional Score: {data.get('inst_score', 'N/A')}
- Technical Score: {data.get('tech_score', 'N/A')}
- Fundamental Score: {data.get('fund_score', 'N/A')}
- Current Price: ${data.get('current_price', 'N/A')}
- Target Upside: {data.get('target_upside', 'N/A')}%
- Sector: {data.get('sector', 'N/A')}
"""
        
        if lang == 'ko':
            prompt = f"""당신은 주식 분석가입니다. 다음 정보를 바탕으로 {ticker}에 대한 간결한 투자 의견을 작성하세요.

**종목 정보:**
{score_info}

**최근 뉴스:**
{news_txt}

**작성 지침:**
- 3-4문장으로 간결하게 작성
- 수급 동향, 펀더멘털, 기술적 측면을 종합
- 구체적인 매수/관망/매도 의견 제시
- 이모지 사용 금지
- 한국어로 작성"""
        else:
            prompt = f"""You are a stock analyst. Write a concise investment opinion for {ticker} based on the following information.

**Stock Information:**
{score_info}

**Recent News:**
{news_txt}

**Instructions:**
- Write 3-4 sentences
- Synthesize supply/demand, fundamentals, and technical aspects
- Provide specific buy/hold/sell recommendation
- No emojis
- Write in English"""

        try:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 500
                }
            }
            
            resp = requests.post(f"{self.url}?key={self.key}", json=payload, timeout=20)
            
            if resp.status_code == 200:
                return resp.json()['candidates'][0]['content']['parts'][0]['text']
            else:
                return f"API Error: {resp.status_code}"
                
        except Exception as e:
            return f"Error: {str(e)}"


class AIStockAnalyzer:
    """Main AI stock analysis pipeline"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'ai_summaries.json')
        self.generator = GeminiGenerator()
        self.news_collector = NewsCollector()
        
    def run(self, top_n: int = 20, force_refresh: bool = False):
        """Generate AI summaries for top stocks"""
        logger.info("🚀 Starting AI Stock Summary Generation...")
        
        # Load quant results
        csv_path = os.path.join(self.data_dir, 'smart_money_picks_v2.csv')
        if not os.path.exists(csv_path):
            logger.error(f"❌ Smart money picks not found: {csv_path}")
            return
        
        df = pd.read_csv(csv_path).head(top_n)
        logger.info(f"📊 Processing {len(df)} stocks")
        
        # Load existing summaries
        existing = {}
        if os.path.exists(self.output_file) and not force_refresh:
            with open(self.output_file, 'r', encoding='utf-8') as f:
                existing = json.load(f)
            logger.info(f"📂 Loaded {len(existing)} existing summaries")
        
        results = existing.copy()
        new_count = 0
        
        for _, row in tqdm(df.iterrows(), total=len(df), desc="Generating summaries"):
            ticker = row['ticker']
            
            # Skip if already exists (unless force refresh)
            if ticker in results and not force_refresh:
                continue
            
            # Collect news
            news = self.news_collector.get_news(ticker)
            
            # Generate summaries
            summary_ko = self.generator.generate(ticker, row.to_dict(), news, 'ko')
            summary_en = self.generator.generate(ticker, row.to_dict(), news, 'en')
            
            results[ticker] = {
                'summary': summary_ko,
                'summary_ko': summary_ko,
                'summary_en': summary_en,
                'composite_score': row.get('composite_score', 0),
                'grade': row.get('grade', ''),
                'current_price': row.get('current_price', 0),
                'sector': row.get('sector', 'Unknown'),
                'news': news[:3],
                'updated': datetime.now().isoformat()
            }
            
            new_count += 1
            time.sleep(1)  # Rate limiting
            
            # Save periodically
            if new_count % 5 == 0:
                with open(self.output_file, 'w', encoding='utf-8') as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
        
        # Final save
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✅ Saved {len(results)} summaries to {self.output_file}")
        logger.info(f"   New summaries generated: {new_count}")
        
        # Print sample
        print("\n📋 Sample AI Summaries:")
        for ticker in list(results.keys())[:3]:
            print(f"\n🔹 {ticker}:")
            summary = results[ticker].get('summary', '')[:200]
            print(f"   {summary}...")
        
        return results


def main():
    import argparse
    parser = argparse.ArgumentParser(description='AI Stock Summary Generator')
    parser.add_argument('--dir', default='.', help='Data directory')
    parser.add_argument('--top', type=int, default=20, help='Number of stocks to analyze')
    parser.add_argument('--refresh', action='store_true', help='Force refresh all summaries')
    args = parser.parse_args()
    
    analyzer = AIStockAnalyzer(data_dir=args.dir)
    analyzer.run(top_n=args.top, force_refresh=args.refresh)


if __name__ == "__main__":
    main()
