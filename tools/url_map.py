#!/usr/bin/env python3
"""Write docs/URL-MAP.md: every address found on the old WordPress site (audit/inventory.json, the crawl plus the
sitemap) and where it goes on the new site, checked against the built site in _site/.

Run after `python3 build.py`:  python3 tools/url_map.py
Exits with an error if any old address would lead nowhere."""
import json, os, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, os.environ.get('OUT', '_site'))
inv = json.load(open(os.path.join(ROOT, 'audit', 'inventory.json')))
redirects = {r['from']: r['to'] for r in json.load(open(os.path.join(ROOT, 'content', 'redirects.json')))['redirects']}
pages = inv['pages']
old = sorted(set(pages) | set(inv.get('sitemap') or []))

def exists(path):
    p = urllib.parse.unquote(path).strip('/')
    return os.path.isfile(os.path.join(SITE, p, 'index.html')) or os.path.isfile(os.path.join(SITE, p))

def page_dir_is_real(path):
    """A real page (not just the redirect stub build.py writes for an old address)."""
    f = os.path.join(SITE, urllib.parse.unquote(path).strip('/'), 'index.html')
    return os.path.isfile(f) and 'http-equiv="refresh"' not in open(f, encoding='utf-8').read(3000)

rows, bad = [], []
for u in old:
    path = urllib.parse.urlsplit(u).path or '/'
    info = pages.get(u) or {}
    status = info.get('status')
    if path == '/imunify-bot-check':
        rows.append((path, '—', 'not a page: the old host\'s bot check', '')); continue
    if path in redirects or urllib.parse.unquote(path) in redirects:
        to = redirects.get(path) or redirects[urllib.parse.unquote(path)]
        ok = exists(to)
        rows.append((path, to, 'moved (permanent redirect)', '' if ok else 'TARGET MISSING'))
        if not ok: bad.append(path)
    elif page_dir_is_real(path):
        rows.append((path, path, 'same address', ''))
    else:
        rows.append((path, '?', 'NOT FOUND on the new site', 'MISSING')); bad.append(path)

extra = [(f, t) for f, t in redirects.items() if f not in {urllib.parse.urlsplit(u).path for u in old}
         and urllib.parse.quote(f) not in {urllib.parse.urlsplit(u).path for u in old}]

out = ['# Old address → new address', '',
       'Every address found on the old WordPress site (crawl and sitemap, `audit/inventory.json`) and where it leads now.',
       'Made by `tools/url_map.py` (run after `python3 build.py`; the Test workflow runs it, so a missing page fails the build).',
       'Moved addresses are listed in `content/redirects.json` (a developer edits it; see docs/MAINTENANCE.md). On GitHub Pages each one is',
       'a small page that forwards instantly and tells Google the new address (canonical link); after the move to Cloudflare',
       'they also become real 301 redirects (docs/CLOUDFLARE.md step 10, `docs/redirects.csv` for Bulk Redirects).', '',
       '| Old address | New address | What happens | Check |', '|---|---|---|---|']
for r in rows:
    out.append('| `%s` | %s | %s | %s |' % (r[0], '`%s`' % r[1] if r[1] not in ('—', '?') else r[1], r[2], r[3] or 'ok'))
if extra:
    out += ['', '## Other old addresses that are redirected', '',
            'Not pages in the crawl, but linked from somewhere (files, feeds, a mistyped address).', '',
            '| Old address | New address | Check |', '|---|---|---|']
    for f, t in extra:
        ok = exists(t)
        out.append('| `%s` | `%s` | %s |' % (f, t, 'ok' if ok else 'TARGET MISSING'))
        if not ok: bad.append(f)
out += ['', '## WordPress system addresses', '',
        '`/wp-admin/`, `/wp-login.php`, `/xmlrpc.php`, `/wp-json/…` and `/?p=123` style links no longer exist: they show the',
        'friendly 404 page (which links to the main pages). There is nothing to log in to, so',
        'nothing to attack. Old photo addresses under `/wp-content/uploads/…` are not redirected one by one: search engines',
        're-find the photos on the new pages, and the three PDFs that were linked from forms are redirected above.', '',
        '%d old addresses checked, %d problems.' % (len(rows) + len(extra), len(bad))]
open(os.path.join(ROOT, 'docs', 'URL-MAP.md'), 'w').write('\n'.join(out) + '\n')
print('docs/URL-MAP.md: %d addresses, %d problems' % (len(rows) + len(extra), len(bad)))
if bad:
    print('problems:', ', '.join(bad), file=sys.stderr); sys.exit(1)
