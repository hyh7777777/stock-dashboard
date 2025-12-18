#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Economic Calendar
Collects economic events and provides AI impact analysis
"""

import os
import json
import requests
import logging
from datetime import datetime, timedelta
import pandas as pd
from io import StringIO
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class EconomicCalendar:
    """Economic events calendar with AI analysis"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'weekly_calendar.json')
        self.api_key = os.getenv('GOOGLE_API_KEY')
        self.gemini_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        
        # Major economic events (manually maintained for reliability)
        self.major_events = [
            {
                'name': 'FOMC Meeting',
                'frequency': 'Every 6 weeks',
                'impact': 'High',
                'affects': ['Interest rates', 'USD', 'Bonds', 'Growth stocks']
            },
            {
                'name': 'Non-Farm Payrolls',
                'frequency': 'First Friday monthly',
                'impact': 'High',
                'affects': ['USD', 'Fed policy', 'Market sentiment']
            },
            {
                'name': 'CPI (Inflation)',
                'frequency': 'Monthly',
                'impact': 'High',
                'affects': ['Fed policy', 'Bonds', 'Value vs Growth']
            },
            {
                'name': 'GDP Release',
                'frequency': 'Quarterly',
                'impact': 'High',
                'affects': ['Overall market', 'Recession fears']
            },
            {
                'name': 'Retail Sales',
                'frequency': 'Monthly',
                'impact': 'Medium',
                'affects': ['Consumer stocks', 'Economic health']
            },
            {
                'name': 'PMI (Manufacturing/Services)',
                'frequency': 'Monthly',
                'impact': 'Medium',
                'affects': ['Industrial stocks', 'Economic outlook']
            }
        ]
        
    def get_upcoming_events(self) -> list:
        """Get upcoming economic events"""
        events = []
        
        # Try to scrape Yahoo Finance calendar
        try:
            url = "https://finance.yahoo.com/calendar/economic"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            resp = requests.get(url, headers=headers, timeout=10)
            
            if resp.status_code == 200:
                dfs = pd.read_html(StringIO(resp.text))
                if dfs:
                    df = dfs[0]
                    
                    # Filter US events
                    if 'Country' in df.columns:
                        us_events = df[df['Country'] == 'US']
                    else:
                        us_events = df.head(10)
                    
                    for _, row in us_events.iterrows():
                        event_name = row.get('Event', row.get(df.columns[0], 'Unknown'))
                        
                        # Determine impact
                        impact = 'Medium'
                        if any(word in str(event_name).lower() for word in ['fomc', 'fed', 'cpi', 'gdp', 'payroll', 'employment']):
                            impact = 'High'
                        elif any(word in str(event_name).lower() for word in ['housing', 'claims', 'inventory']):
                            impact = 'Low'
                        
                        events.append({
                            'date': datetime.now().strftime('%Y-%m-%d'),
                            'time': row.get('Time', 'TBD'),
                            'event': str(event_name),
                            'impact': impact,
                            'actual': str(row.get('Actual', '-')),
                            'forecast': str(row.get('Market Expectation', row.get('Forecast', '-'))),
                            'previous': str(row.get('Previous', '-'))
                        })
                        
        except Exception as e:
            logger.debug(f"Error scraping calendar: {e}")
        
        # Add known major upcoming events
        today = datetime.now()
        
        # FOMC meetings (approximate schedule)
        fomc_dates = [
            datetime(2025, 1, 29),
            datetime(2025, 3, 19),
            datetime(2025, 5, 7),
            datetime(2025, 6, 18),
            datetime(2025, 7, 30),
            datetime(2025, 9, 17),
            datetime(2025, 11, 5),
            datetime(2025, 12, 17)
        ]
        
        for fomc_date in fomc_dates:
            if fomc_date >= today and fomc_date <= today + timedelta(days=60):
                events.append({
                    'date': fomc_date.strftime('%Y-%m-%d'),
                    'time': '14:00 ET',
                    'event': 'FOMC Interest Rate Decision',
                    'impact': 'High',
                    'actual': '-',
                    'forecast': '-',
                    'previous': '-',
                    'description': 'Federal Reserve interest rate decision and policy statement'
                })
        
        # NFP (First Friday of each month)
        for month_offset in range(3):
            first_day = (today.replace(day=1) + timedelta(days=32 * month_offset)).replace(day=1)
            days_until_friday = (4 - first_day.weekday()) % 7
            nfp_date = first_day + timedelta(days=days_until_friday)
            
            if nfp_date >= today and nfp_date <= today + timedelta(days=60):
                events.append({
                    'date': nfp_date.strftime('%Y-%m-%d'),
                    'time': '08:30 ET',
                    'event': 'Non-Farm Payrolls',
                    'impact': 'High',
                    'actual': '-',
                    'forecast': '-',
                    'previous': '-',
                    'description': 'Monthly employment report from Bureau of Labor Statistics'
                })
        
        # Sort by date
        events.sort(key=lambda x: x['date'])
        
        # Remove duplicates
        seen = set()
        unique_events = []
        for event in events:
            key = (event['date'], event['event'][:20])
            if key not in seen:
                seen.add(key)
                unique_events.append(event)
        
        return unique_events
    
    def enrich_with_ai(self, events: list) -> list:
        """Add AI analysis to high-impact events"""
        if not self.api_key:
            logger.warning("⚠️ GOOGLE_API_KEY not set. Skipping AI enrichment.")
            return events
        
        for event in events:
            if event.get('impact') == 'High' and 'ai_analysis' not in event:
                try:
                    prompt = f"""Explain the market impact of the following economic event in 2-3 sentences.
Event: {event['event']}
Focus on: Which sectors/assets are most affected and in which direction.
Be concise and practical for investors."""

                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.5, "maxOutputTokens": 200}
                    }
                    
                    resp = requests.post(
                        f"{self.gemini_url}?key={self.api_key}",
                        json=payload,
                        timeout=15
                    )
                    
                    if resp.status_code == 200:
                        analysis = resp.json()['candidates'][0]['content']['parts'][0]['text']
                        event['ai_analysis'] = analysis
                    
                except Exception as e:
                    logger.debug(f"Error getting AI analysis: {e}")
        
        return events
    
    def run(self):
        """Run economic calendar collection"""
        logger.info("🚀 Starting Economic Calendar Collection...")
        
        # Get events
        events = self.get_upcoming_events()
        logger.info(f"📅 Found {len(events)} upcoming events")
        
        # Add AI analysis for high-impact events
        events = self.enrich_with_ai(events)
        
        # Separate by timeframe
        today = datetime.now().date()
        this_week = []
        next_week = []
        later = []
        
        for event in events:
            try:
                event_date = datetime.strptime(event['date'], '%Y-%m-%d').date()
                days_away = (event_date - today).days
                
                if days_away < 0:
                    continue
                elif days_away <= 7:
                    this_week.append(event)
                elif days_away <= 14:
                    next_week.append(event)
                else:
                    later.append(event)
            except:
                continue
        
        # Create output
        output = {
            'timestamp': datetime.now().isoformat(),
            'week_start': today.strftime('%Y-%m-%d'),
            'week_end': (today + timedelta(days=7)).strftime('%Y-%m-%d'),
            'summary': {
                'high_impact_count': len([e for e in events if e.get('impact') == 'High']),
                'this_week_count': len(this_week),
                'total_events': len(events)
            },
            'this_week': this_week,
            'next_week': next_week,
            'later': later[:10],  # Limit to next 10
            'major_event_types': self.major_events
        }
        
        # Save
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✅ Saved to {self.output_file}")
        
        # Print summary
        print("\n📅 Economic Calendar Summary:")
        print(f"   This Week: {len(this_week)} events")
        print(f"   High Impact: {output['summary']['high_impact_count']}")
        
        if this_week:
            print("\n📌 This Week's Key Events:")
            for event in this_week[:5]:
                impact_emoji = "🔴" if event['impact'] == 'High' else "🟡" if event['impact'] == 'Medium' else "🟢"
                print(f"   {impact_emoji} {event['date']}: {event['event'][:50]}")
        
        return output


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Economic Calendar')
    parser.add_argument('--dir', default='.', help='Data directory')
    args = parser.parse_args()
    
    calendar = EconomicCalendar(data_dir=args.dir)
    calendar.run()


if __name__ == "__main__":
    main()
