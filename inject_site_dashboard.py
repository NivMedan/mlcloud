#!/usr/bin/env python3
# =============================================================================
# MentorLearn Analytics — Site Dashboard Injector
# =============================================================================
# Takes the site dashboard HTML template and a site's JSON export,
# produces a self-contained HTML file with data embedded.
#
# Usage:
#   python inject_site_dashboard.py --site hiae
#   python inject_site_dashboard.py --site hiae --data-dir /srv/data --out /srv/www
#
# Called automatically by run_all_sites.py after a successful export.
# Can also be run manually for testing.
# =============================================================================

import argparse
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from pipeline.sites_config import SITES

parser = argparse.ArgumentParser(description='Inject site JSON into dashboard template')
parser.add_argument('--site',      required=True, help='Site ID (e.g. hiae)')
parser.add_argument('--data-dir',  default=os.path.join(os.path.dirname(__file__), '..', 'data'),
                    help='Directory containing <site_id>.json')
parser.add_argument('--out',       default=os.path.join(os.path.dirname(__file__), '..', 'dist'),
                    help='Output directory for the final HTML file')
parser.add_argument('--template',  default=os.path.join(os.path.dirname(__file__), '..', 'site', 'site_dashboard_template.html'),
                    help='Path to the HTML template')
args = parser.parse_args()

# Resolve site
site = next((s for s in SITES if s['id'] == args.site), None)
if not site:
    print(f"❌ Unknown site '{args.site}'")
    sys.exit(1)

data_path    = os.path.abspath(os.path.join(args.data_dir, f"{args.site}.json"))
template_path = os.path.abspath(args.template)
out_dir      = os.path.abspath(args.out)
out_path     = os.path.join(out_dir, f"{args.site}_dashboard.html")

os.makedirs(out_dir, exist_ok=True)

# Load JSON
print(f"Loading {data_path}...")
with open(data_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Serialize for injection
raw_json = json.dumps(data, ensure_ascii=True, separators=(',', ':'))
raw_json = raw_json.replace('</script>', '<\\/script>')

# Load template
print(f"Loading template...")
with open(template_path, 'r', encoding='utf-8') as f:
    template = f.read()

if '<!-- DB_DATA_PLACEHOLDER -->' not in template:
    print("❌ Template is missing <!-- DB_DATA_PLACEHOLDER -->")
    sys.exit(1)

# Inject
institution_name = site['name']
injected = template.replace(
    '<!-- DB_DATA_PLACEHOLDER -->',
    f'<script>'
    f'const DB_INSTITUTION="{institution_name}";'
    f'const DB_DATA={raw_json};'
    f'</script>'
)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(injected)

size_mb = os.path.getsize(out_path) / 1024 / 1024
print(f"✅ {institution_name} dashboard → {size_mb:.1f} MB → {out_path}")
