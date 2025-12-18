#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Final Report Generator
Generates top 10 investment recommendation report
Combines quant scores with AI analysis
"""

import os
import json
import logging
import pandas as pd
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class FinalReportGenerator:
    """Generate final investment recommendation report"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_file = os.path.join(data_dir, 'final_top10_report.json')
        self.dashboard_file = os.path.join(data_dir, 'smart_money_current.json')
        
    def run(self, top_n: int = 10):
        """Generate final report combining quant and AI analysis"""
        logger.info("🚀 Starting Final Report Generation...")
        
        # Load Quant Data
        quant_path = os.path.join(self.data_dir, 'smart_money_picks_v2.csv')
        if not os.path.exists(quant_path):
            logger.error(f"❌ Quant data not found: {quant_path}")
            return None
        
        df = pd.read_csv(quant_path)
        logger.info(f"📊 Loaded {len(df)} stocks from quant analysis")
        
        # Load AI Summaries
        ai_path = os.path.join(self.data_dir, 'ai_summaries.json')
        ai_data = {}
        if os.path.exists(ai_path):
            with open(ai_path, 'r', encoding='utf-8') as f:
                ai_data = json.load(f)
            logger.info(f"🤖 Loaded {len(ai_data)} AI summaries")
        else:
            logger.warning("⚠️ AI summaries not found, proceeding with quant only")
        
        # Load Macro Analysis
        macro_path = os.path.join(self.data_dir, 'macro_analysis.json')
        macro_analysis = ""
        if os.path.exists(macro_path):
            with open(macro_path, 'r', encoding='utf-8') as f:
                macro_data = json.load(f)
                macro_analysis = macro_data.get('ai_analysis', '')
        
        # Process each stock
        results = []
        for _, row in df.iterrows():
            ticker = row['ticker']
            
            # Get AI summary
            ai_info = ai_data.get(ticker, {})
            summary = ai_info.get('summary', '')
            summary_en = ai_info.get('summary_en', '')
            
            # Calculate AI bonus score based on sentiment
            ai_score = 0
            recommendation = "Hold"
            
            if summary:
                summary_lower = summary.lower()
                
                # Check for strong buy signals
                if any(word in summary_lower for word in ['적극 매수', 'strong buy', '즉시 매수']):
                    ai_score = 20
                    recommendation = "Strong Buy"
                elif any(word in summary_lower for word in ['매수', 'buy', '긍정적']):
                    ai_score = 10
                    recommendation = "Buy"
                elif any(word in summary_lower for word in ['매도', 'sell', '회피']):
                    ai_score = -10
                    recommendation = "Sell"
                elif any(word in summary_lower for word in ['관망', 'hold', '중립']):
                    ai_score = 0
                    recommendation = "Hold"
            
            # Calculate final score (80% quant + 20% AI adjustment)
            quant_score = row.get('composite_score', 50)
            final_score = quant_score * 0.8 + (50 + ai_score)  * 0.2
            
            # Determine final grade
            if final_score >= 80:
                final_grade = "🔥 S급 (Strong Buy)"
            elif final_score >= 70:
                final_grade = "🌟 A급 (Buy)"
            elif final_score >= 60:
                final_grade = "📈 B급 (Accumulate)"
            elif final_score >= 50:
                final_grade = "📊 C급 (Hold)"
            elif final_score >= 40:
                final_grade = "⚠️ D급 (Reduce)"
            else:
                final_grade = "🚫 F급 (Sell)"
            
            results.append({
                'ticker': ticker,
                'name': row.get('name', ticker),
                'sector': row.get('sector', 'Unknown'),
                'final_score': round(final_score, 1),
                'quant_score': round(quant_score, 1),
                'ai_adjustment': ai_score,
                'final_grade': final_grade,
                'ai_recommendation': recommendation,
                
                # Price info
                'current_price': row.get('current_price', 0),
                'target_price': row.get('target_price', 'N/A'),
                'target_upside': row.get('target_upside', 0),
                
                # Component scores
                'sd_score': row.get('sd_score', 50),
                'inst_score': row.get('inst_score', 50),
                'tech_score': row.get('tech_score', 50),
                'fund_score': row.get('fund_score', 50),
                'analyst_score': row.get('analyst_score', 50),
                'rs_score': row.get('rs_score', 50),
                
                # Technical info
                'rsi': row.get('rsi', 50),
                'ma_signal': row.get('ma_signal', 'Unknown'),
                
                # Stages
                'sd_stage': row.get('sd_stage', 'Unknown'),
                'inst_stage': row.get('inst_stage', 'Unknown'),
                
                # AI summaries
                'ai_summary': summary,
                'ai_summary_en': summary_en
            })
        
        # Sort by final score
        results.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Add rank
        for i, item in enumerate(results, 1):
            item['rank'] = i
        
        # Top picks
        top_picks = results[:top_n]
        
        # Create report
        report = {
            'timestamp': datetime.now().isoformat(),
            'report_date': datetime.now().strftime('%Y-%m-%d'),
            'total_analyzed': len(results),
            'top_n': top_n,
            
            'summary': {
                'strong_buy_count': len([r for r in results if 'S급' in r['final_grade']]),
                'buy_count': len([r for r in results if 'A급' in r['final_grade']]),
                'hold_count': len([r for r in results if 'C급' in r['final_grade']]),
                'sell_count': len([r for r in results if 'F급' in r['final_grade']]),
            },
            
            'sector_breakdown': self._get_sector_breakdown(top_picks),
            'top_picks': top_picks,
            'all_ranked': results,
            'macro_context': macro_analysis[:500] if macro_analysis else ''
        }
        
        # Save full report
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Saved full report to {self.output_file}")
        
        # Save dashboard version (simplified)
        dashboard_data = {
            'timestamp': datetime.now().isoformat(),
            'picks': top_picks,
            'summary': report['summary'],
            'sector_breakdown': report['sector_breakdown']
        }
        
        with open(self.dashboard_file, 'w', encoding='utf-8') as f:
            json.dump(dashboard_data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Saved dashboard data to {self.dashboard_file}")
        
        # Print summary
        print(f"\n🏆 TOP {top_n} INVESTMENT PICKS")
        print("=" * 80)
        
        for pick in top_picks:
            print(f"#{pick['rank']:2d} | {pick['ticker']:5s} | {pick['name'][:25]:25s} | "
                  f"Score: {pick['final_score']:5.1f} | {pick['final_grade']}")
        
        print("\n📊 Sector Breakdown:")
        for sector, count in report['sector_breakdown'].items():
            print(f"   {sector}: {count}")
        
        return report
    
    def _get_sector_breakdown(self, picks: list) -> dict:
        """Get sector distribution of top picks"""
        sectors = {}
        for pick in picks:
            sector = pick.get('sector', 'Unknown')
            sectors[sector] = sectors.get(sector, 0) + 1
        
        # Sort by count
        return dict(sorted(sectors.items(), key=lambda x: x[1], reverse=True))


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Final Report Generator')
    parser.add_argument('--dir', default='.', help='Data directory')
    parser.add_argument('--top', type=int, default=10, help='Number of top picks')
    args = parser.parse_args()
    
    generator = FinalReportGenerator(data_dir=args.dir)
    generator.run(top_n=args.top)


if __name__ == "__main__":
    main()
