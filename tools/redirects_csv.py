"""Writes docs/redirects.csv from content/redirects.json for Cloudflare Bulk Redirects (true 301s, see docs/CLOUDFLARE.md).

    python3 tools/redirects_csv.py [https://ywamsantacruz.com]

Columns follow Cloudflare's import format: source URL, target URL, status, preserve query string, include subdomains,
subpath matching, preserve path suffix. Each old address is listed with and without its trailing slash.
"""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = (sys.argv[1] if len(sys.argv) > 1 else 'https://ywamsantacruz.com').rstrip('/')
host = site.split('://', 1)[1]
rows = json.load(open(os.path.join(ROOT, 'content', 'redirects.json'))).get('redirects', [])
with open(os.path.join(ROOT, 'docs', 'redirects.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    n = 0
    for r in rows:
        src, dst = r['from'], r['to']
        target = dst if dst.startswith('http') else site + dst
        for s in {src, src.rstrip('/') or '/'}:
            w.writerow([host + s, target, 301, 'FALSE', 'TRUE', 'FALSE', 'FALSE']); n += 1
print('wrote docs/redirects.csv with %d rows' % n)
