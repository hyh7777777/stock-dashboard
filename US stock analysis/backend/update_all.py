#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Update All - Master Pipeline Script
Runs all data collection, analysis, and reporting scripts in sequence
"""

import os
import sys
import subprocess
import time
import argparse
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Script execution order with descriptions and timeouts
PIPELINE_SCRIPTS = [
    # Part 1: Data Collection
    {
        'name': 'create_us_daily_prices.py',
        'description': 'S&P 500 Price Data Collection',
        'timeout': 900,  # 15 minutes
        'category': 'Data Collection',
        'quick_skip': False
    },
    {
        'name': 'analyze_volume.py',
        'description': 'Volume/Supply-Demand Analysis',
        'timeout': 300,
        'category': 'Data Collection',
        'quick_skip': False
    },
    {
        'name': 'analyze_13f.py',
        'description': 'Institutional Holdings Analysis',
        'timeout': 600,
        'category': 'Data Collection',
        'quick_skip': False
    },
    {
        'name': 'analyze_etf_flows.py',
        'description': 'ETF Fund Flow Analysis',
        'timeout': 300,
        'category': 'Data Collection',
        'quick_skip': False
    },
    
    # Part 2: Analysis & Screening
    {
        'name': 'smart_money_screener_v2.py',
        'description': '6-Factor Smart Money Screening',
        'timeout': 900,
        'category': 'Analysis',
        'quick_skip': False
    },
    {
        'name': 'sector_heatmap.py',
        'description': 'Sector Performance Heatmap',
        'timeout': 180,
        'category': 'Analysis',
        'quick_skip': False
    },
    {
        'name': 'options_flow.py',
        'description': 'Options Flow Analysis',
        'timeout': 180,
        'category': 'Analysis',
        'quick_skip': False
    },
    {
        'name': 'insider_tracker.py',
        'description': 'Insider Trading Tracker',
        'timeout': 300,
        'category': 'Analysis',
        'quick_skip': False
    },
    {
        'name': 'portfolio_risk.py',
        'description': 'Portfolio Risk Analysis',
        'timeout': 180,
        'category': 'Analysis',
        'quick_skip': False
    },
    
    # Part 3: AI Analysis
    {
        'name': 'ai_summary_generator.py',
        'description': 'AI Stock Summaries',
        'timeout': 1200,  # 20 minutes (API calls)
        'category': 'AI Analysis',
        'quick_skip': True  # Skip in quick mode
    },
    {
        'name': 'macro_analyzer.py',
        'description': 'Macro Market AI Analysis',
        'timeout': 300,
        'category': 'AI Analysis',
        'quick_skip': True
    },
    {
        'name': 'economic_calendar.py',
        'description': 'Economic Calendar',
        'timeout': 180,
        'category': 'AI Analysis',
        'quick_skip': True
    },
    {
        'name': 'final_report_generator.py',
        'description': 'Final Report Generation',
        'timeout': 60,
        'category': 'Reporting',
        'quick_skip': False
    },
]


def run_script(script_info: dict, script_dir: str) -> dict:
    """Run a single script and return result"""
    name = script_info['name']
    description = script_info['description']
    timeout = script_info['timeout']
    
    script_path = os.path.join(script_dir, name)
    
    if not os.path.exists(script_path):
        return {
            'name': name,
            'status': 'skipped',
            'reason': 'File not found',
            'duration': 0
        }
    
    logger.info(f"▶️  Running: {description} ({name})")
    start_time = time.time()
    
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            cwd=script_dir,
            timeout=timeout,
            capture_output=True,
            text=True
        )
        
        duration = time.time() - start_time
        
        if result.returncode == 0:
            logger.info(f"✅ Completed: {name} ({duration:.1f}s)")
            return {
                'name': name,
                'status': 'success',
                'duration': round(duration, 1),
                'output': result.stdout[-500:] if result.stdout else ''
            }
        else:
            logger.error(f"❌ Failed: {name}")
            return {
                'name': name,
                'status': 'failed',
                'duration': round(duration, 1),
                'error': result.stderr[-500:] if result.stderr else 'Unknown error'
            }
            
    except subprocess.TimeoutExpired:
        duration = time.time() - start_time
        logger.error(f"⏰ Timeout: {name} (>{timeout}s)")
        return {
            'name': name,
            'status': 'timeout',
            'duration': round(duration, 1),
            'error': f'Exceeded {timeout}s timeout'
        }
        
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"❌ Error: {name} - {e}")
        return {
            'name': name,
            'status': 'error',
            'duration': round(duration, 1),
            'error': str(e)
        }


def main():
    parser = argparse.ArgumentParser(description='US Market Update Pipeline')
    parser.add_argument('--quick', action='store_true', 
                        help='Quick mode: skip AI analysis scripts')
    parser.add_argument('--category', type=str, 
                        help='Run only specific category (Data Collection, Analysis, AI Analysis, Reporting)')
    parser.add_argument('--script', type=str,
                        help='Run only a specific script by name')
    parser.add_argument('--dir', type=str, default='.',
                        help='Working directory')
    
    args = parser.parse_args()
    
    # Determine script directory
    script_dir = os.path.abspath(args.dir)
    
    print("\n" + "=" * 60)
    print("🚀 US MARKET UPDATE PIPELINE")
    print("=" * 60)
    print(f"📁 Working directory: {script_dir}")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔧 Mode: {'Quick' if args.quick else 'Full'}")
    print("=" * 60 + "\n")
    
    # Filter scripts based on arguments
    scripts_to_run = PIPELINE_SCRIPTS.copy()
    
    if args.script:
        scripts_to_run = [s for s in scripts_to_run if s['name'] == args.script]
        if not scripts_to_run:
            logger.error(f"Script not found: {args.script}")
            return
    
    if args.category:
        scripts_to_run = [s for s in scripts_to_run if s['category'] == args.category]
        if not scripts_to_run:
            logger.error(f"Category not found: {args.category}")
            return
    
    if args.quick:
        scripts_to_run = [s for s in scripts_to_run if not s.get('quick_skip', False)]
    
    # Run scripts
    start_time = time.time()
    results = []
    
    for i, script_info in enumerate(scripts_to_run, 1):
        print(f"\n[{i}/{len(scripts_to_run)}] {script_info['category']}")
        print("-" * 40)
        
        result = run_script(script_info, script_dir)
        results.append(result)
        
        # Small delay between scripts
        if i < len(scripts_to_run):
            time.sleep(1)
    
    # Summary
    total_time = time.time() - start_time
    success_count = len([r for r in results if r['status'] == 'success'])
    failed_count = len([r for r in results if r['status'] in ['failed', 'error', 'timeout']])
    skipped_count = len([r for r in results if r['status'] == 'skipped'])
    
    print("\n" + "=" * 60)
    print("📊 PIPELINE SUMMARY")
    print("=" * 60)
    print(f"⏱️  Total time: {total_time/60:.1f} minutes")
    print(f"✅ Success: {success_count}")
    print(f"❌ Failed: {failed_count}")
    print(f"⏭️  Skipped: {skipped_count}")
    print("=" * 60)
    
    # Detailed results
    if failed_count > 0:
        print("\n❌ Failed Scripts:")
        for r in results:
            if r['status'] in ['failed', 'error', 'timeout']:
                print(f"   - {r['name']}: {r.get('error', 'Unknown')[:100]}")
    
    print("\n📋 Execution Details:")
    for r in results:
        status_emoji = {
            'success': '✅',
            'failed': '❌',
            'error': '❌',
            'timeout': '⏰',
            'skipped': '⏭️'
        }.get(r['status'], '❓')
        
        print(f"   {status_emoji} {r['name']}: {r['status']} ({r['duration']}s)")
    
    print(f"\n🏁 Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Return exit code
    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()
