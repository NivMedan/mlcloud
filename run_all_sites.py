#!/usr/bin/env python3
# =============================================================================
# MentorLearn Analytics — Daily Orchestrator
# =============================================================================
# Runs mentorlearn_export.py for every active site in sites_config.py,
# then builds the global_data.json consumed by the global dashboard.
#
# Designed to be called by:
#   - Windows Task Scheduler  (daily at 02:00)
#   - Linux cron              (0 2 * * *)
#   - GitHub Actions          (.github/workflows/daily_export.yml)
#
# Usage:
#   python run_all_sites.py                        # all active sites
#   python run_all_sites.py --site hiae            # single site only
#   python run_all_sites.py --workers 10           # parallel workers (default: 5)
#   python run_all_sites.py --output-dir /srv/data # custom output dir
#
# Output layout:
#   <output_dir>/
#     hiae.json              ← per-site file, consumed by site dashboard
#     site_emea_001.json
#     ...
#     global_data.json       ← aggregated, consumed by global dashboard
#     last_run.json          ← run manifest: timestamps, success/fail per site
# =============================================================================

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.dirname(__file__))
from sites_config import SITES

# =============================================================================
# CLI
# =============================================================================

parser = argparse.ArgumentParser(description='Run MentorLearn export for all active sites')
parser.add_argument('--site',       default=None, help='Export a single site ID only')
parser.add_argument('--workers',    type=int, default=5, help='Max parallel export workers')
parser.add_argument('--output-dir', default=os.path.join(os.path.dirname(__file__), '..', 'data'),
                    help='Directory to write JSON files into')
parser.add_argument('--date-from',  default='2020-01-01', help='Start date YYYY-MM-DD')
args = parser.parse_args()

OUTPUT_DIR = os.path.abspath(args.output_dir)
os.makedirs(OUTPUT_DIR, exist_ok=True)

EXPORT_SCRIPT = os.path.join(os.path.dirname(__file__), 'mentorlearn_export.py')

# =============================================================================
# SITE SELECTION
# =============================================================================

active_sites = [s for s in SITES if s['active']]

if args.site:
    active_sites = [s for s in active_sites if s['id'] == args.site]
    if not active_sites:
        print(f"❌ Site '{args.site}' not found or not active.")
        sys.exit(1)

print(f"{'='*60}")
print(f"MentorLearn Daily Export — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"Sites to process: {len(active_sites)}")
print(f"Output directory: {OUTPUT_DIR}")
print(f"{'='*60}\n")

# =============================================================================
# EXPORT RUNNER (called in thread per site)
# =============================================================================

def export_site(site):
    output_path = os.path.join(OUTPUT_DIR, f"{site['id']}.json")
    start = datetime.now(timezone.utc)

    result = subprocess.run(
        [
            sys.executable, EXPORT_SCRIPT,
            '--site',   site['id'],
            '--output', output_path,
            '--from',   args.date_from,
        ],
        capture_output=True,
        text=True,
        env={**os.environ}   # pass through all env vars including .env loaded above
    )

    elapsed = (datetime.now(timezone.utc) - start).total_seconds()

    return {
        'site_id':    site['id'],
        'site_name':  site['name'],
        'output':     output_path,
        'success':    result.returncode == 0,
        'duration_s': round(elapsed, 1),
        'stdout':     result.stdout.strip(),
        'stderr':     result.stderr.strip(),
        'exported_at': start.strftime('%Y-%m-%dT%H:%M:%SZ'),
    }

# =============================================================================
# PARALLEL EXECUTION
# =============================================================================

results = []
failed  = []

with ThreadPoolExecutor(max_workers=args.workers) as pool:
    futures = {pool.submit(export_site, site): site for site in active_sites}
    for future in as_completed(futures):
        r = future.result()
        results.append(r)
        if r['success']:
            print(f"  ✅ {r['site_name']} — {r['duration_s']}s")
            if r['stdout']:
                for line in r['stdout'].splitlines():
                    print(f"     {line}")
        else:
            failed.append(r['site_id'])
            print(f"  ❌ {r['site_name']} — FAILED after {r['duration_s']}s")
            if r['stderr']:
                print(f"     ERROR: {r['stderr'][:300]}")

# =============================================================================
# BUILD global_data.json
# Aggregates all successful per-site exports into one file for the global dashboard
# =============================================================================

print(f"\nBuilding global_data.json...")

global_sites = []
for r in results:
    if not r['success']:
        continue
    try:
        with open(r['output'], 'r', encoding='utf-8') as f:
            site_data = json.load(f)
        # For the global dashboard we include metadata + summary stats only
        # (not raw rows — those stay in per-site files)
        meta = site_data.get('meta', {})
        rows = site_data.get('rows', [])
        total_sessions    = len(rows)
        total_trainees    = len(set(r[2] for r in rows if r[2]))
        total_hours       = round(sum(r[8] for r in rows if r[8]) / 60, 1)
        proficient        = sum(1 for r in rows if r[11] == 1)
        scored            = [r[10] for r in rows if r[10] is not None]
        avg_score         = round(sum(scored) / len(scored), 1) if scored else None
        proficiency_rate  = round(proficient / total_sessions * 100, 1) if total_sessions else 0

        global_sites.append({
            'site_id':           meta.get('site_id'),
            'site_name':         meta.get('site_name'),
            'region':            meta.get('region'),
            'country':           meta.get('country'),
            'city':              meta.get('city'),
            'lat':               meta.get('lat'),
            'lon':               meta.get('lon'),
            'exported_at':       meta.get('exported_at'),
            'total_sessions':    total_sessions,
            'total_trainees':    total_trainees,
            'total_hours':       total_hours,
            'avg_score':         avg_score,
            'proficiency_rate':  proficiency_rate,
            'simulators':        meta.get('simulators', []),
            'courses':           meta.get('courses', []),
        })
    except Exception as e:
        print(f"  ⚠️  Could not aggregate {r['site_id']}: {e}")

global_data = {
    'generated_at': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
    'total_sites':  len(global_sites),
    'sites':        global_sites,
}

global_path = os.path.join(OUTPUT_DIR, 'global_data.json')
with open(global_path, 'w', encoding='utf-8') as f:
    json.dump(global_data, f, ensure_ascii=True, separators=(',', ':'))
print(f"  ✅ global_data.json — {len(global_sites)} sites aggregated")

# =============================================================================
# RUN MANIFEST — last_run.json
# =============================================================================

manifest = {
    'run_at':       datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
    'total_sites':  len(active_sites),
    'succeeded':    len(results) - len(failed),
    'failed':       len(failed),
    'failed_sites': failed,
    'results':      results,
}

with open(os.path.join(OUTPUT_DIR, 'last_run.json'), 'w') as f:
    json.dump(manifest, f, indent=2)

# =============================================================================
# SUMMARY
# =============================================================================

print(f"\n{'='*60}")
print(f"Run complete: {manifest['succeeded']}/{len(active_sites)} sites succeeded")
if failed:
    print(f"⚠️  Failed: {', '.join(failed)}")
print(f"{'='*60}")

sys.exit(1 if failed else 0)
